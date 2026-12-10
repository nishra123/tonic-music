"""Put changed PyTorch weights into the published Qwen3.5 q4f16 ONNX graph.

The graph (onnx-community/Qwen3.5-0.8B-Text-ONNX) stores each linear layer as MatMulNBits: 4-bit, blocks of 32,
fp16 scales, packed 4-bit zero points. Fine-tuning with LoRA changes only those linear layers, so the graph and every
other tensor stay as published: re-quantize the merged weights in the same layout and replace the bytes.

    python export_onnx.py SRC_DIR(model_q4f16.onnx / model_q4.onnx + _data) WEIGHTS(.safetensors dir or HF id) OUT_DIR [--check]
"""
import glob
import os
import re
import sys

import numpy as np
import onnx
import torch
from onnx import numpy_helper
from safetensors.torch import load_file

BLOCK = 32


def quantize(w: np.ndarray, sdtype=np.float16):
    """w [N, K] float32 -> (quant [N, K/32, 16] u8, scales [N, K/32] sdtype, zp [N, ceil(K/32/2)] u8), ORT RTN asym."""
    n, k = w.shape
    b = w.reshape(n, k // BLOCK, BLOCK)
    vmin = np.minimum(b.min(-1), 0)
    vmax = np.maximum(b.max(-1), 0)
    scale = (vmax - vmin) / 15
    zp = np.where(scale == 0, 8, np.clip(np.round(-vmin / np.where(scale == 0, 1, scale)), 0, 15)).astype(np.uint8)
    scale16 = scale.astype(sdtype)                # f16 in model_q4f16, f32 in model_q4
    s = np.where(scale16 == 0, 1, scale16.astype(np.float32))[..., None]
    q = np.clip(np.round(b / s) + zp[..., None], 0, 15).astype(np.uint8)
    packed = (q[..., 0::2] | (q[..., 1::2] << 4)).astype(np.uint8)
    nb = k // BLOCK
    zpp = np.zeros((n, (nb + 1) // 2), np.uint8)
    zpad = np.concatenate([zp, np.zeros((n, nb % 2), np.uint8)], 1) if nb % 2 else zp
    zpp[:] = zpad[:, 0::2] | (zpad[:, 1::2] << 4)
    return packed, scale16, zpp


def torch_name(onnx_quant: str):
    m = re.fullmatch(r"model_layers_(\d+)_(gdn|attn|mlp)_(\w+?)_MatMul_weight_quant", onnx_quant)
    if not m:
        return None
    i, blk, proj = m.groups()
    blk = {"gdn": "linear_attn", "attn": "self_attn", "mlp": "mlp"}[blk]
    return f"model.language_model.layers.{i}.{blk}.{proj}.weight"


def load_weights(src):
    if not os.path.isdir(src):
        from huggingface_hub import snapshot_download
        src = snapshot_download(src, allow_patterns=["*.safetensors"])
    out = {}
    for f in sorted(glob.glob(os.path.join(src, "*.safetensors"))):
        for k, v in load_file(f).items():
            out[k.replace("model.layers.", "model.language_model.layers.") if k.startswith("model.layers.") else k] = v
    return out


def main(src_dir, weights, out_dir, check=False, name="model_q4f16"):
    m = onnx.load(os.path.join(src_dir, name + ".onnx"), load_external_data=False)
    inits = {t.name: t for t in m.graph.initializer}
    w = load_weights(weights)
    done = diff = 0
    for node in m.graph.node:
        if node.op_type != "MatMulNBits":
            continue
        tname = torch_name(node.input[1])
        if tname is None:
            continue
        sdtype = numpy_helper.to_array(inits[node.input[2]], src_dir).dtype
        q, s, z = quantize(w[tname].float().numpy(), sdtype)
        new = {node.input[1]: q, node.input[2]: s, node.input[3]: z}
        for key, arr in new.items():
            old = numpy_helper.to_array(inits[key], src_dir)
            assert old.shape == arr.shape and old.dtype == arr.dtype, (key, old.shape, arr.shape, old.dtype, arr.dtype)
            diff += int((old != arr).sum()) if key.endswith("quant") else 0
            if check and key.endswith("quant"):
                print(f"{key[:60]:60} differing bytes {(old != arr).mean():.4%}")
            inits[key].CopyFrom(numpy_helper.from_array(arr, key))
        done += 1
    print(f"replaced {done} linear layers; differing 4-bit bytes in total: {diff}")
    if not check:
        os.makedirs(out_dir, exist_ok=True)
        for t in m.graph.initializer:              # everything is in memory now; forget the source file
            if t.data_location == onnx.TensorProto.EXTERNAL:
                onnx.external_data_helper.load_external_data_for_tensor(t, src_dir)
                t.data_location = onnx.TensorProto.DEFAULT
                del t.external_data[:]
        here = os.getcwd()
        os.chdir(out_dir)                          # onnx refuses to overwrite a data file next to the cwd
        try:
            if os.path.exists(name + ".onnx_data"):
                os.remove(name + ".onnx_data")
            onnx.save(m, name + ".onnx", save_as_external_data=True, all_tensors_to_one_file=True,
                      location=name + ".onnx_data", size_threshold=1024)
        finally:
            os.chdir(here)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    for n in ("model_q4f16", "model_q4"):
        if os.path.exists(os.path.join(a[0], n + ".onnx")):
            main(*a, check="--check" in sys.argv, name=n)
