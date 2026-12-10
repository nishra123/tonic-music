"""Fine-tune a small model on make_data.py's examples with LoRA, then save the merged weights.

The model sees exactly what the playground sends (tonicmusic.ai.messages) and learns to answer with the changed
song in one ```python block; the loss is on the answer only.

    python train_lora.py --model Qwen/Qwen3.5-0.8B --data data/train.jsonl --val data/val.jsonl --out runs/q35-a
Needs the training venv (torch with CUDA, transformers, peft). Saves runs/<name>/adapter and runs/<name>/merged.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time

import torch
import torch.utils.checkpoint
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from tonicmusic import ai  # noqa: E402

TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj", "in_proj_qkv", "in_proj_z",
           "out_proj"]


def encode(tok, ex, max_len):
    msgs = ai.messages(ex["request"], ex["start"])
    prompt = tok.apply_chat_template(msgs, add_generation_prompt=True, enable_thinking=False, tokenize=False)
    answer = "```python\n" + ex["target"].strip() + "\n```<|im_end|>\n"
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    a = tok(answer, add_special_tokens=False)["input_ids"]
    if len(p) + len(a) > max_len:
        return None
    return {"input_ids": p + a, "labels": [-100] * len(p) + a}


def _chunk_ce(head, h, t):
    return torch.nn.functional.cross_entropy(head(h).float(), t, reduction="sum")


def answer_loss(model, e, dev):
    """Mean cross-entropy over the answer only. The output layer is 248k words wide, so it runs on the answer's
    positions alone, 128 at a time, and is recomputed in the backward pass (keeps training inside 6 GB)."""
    ids = torch.tensor([e["input_ids"]], device=dev)
    n = sum(1 for x in e["labels"] if x != -100)
    base = model.get_base_model() if hasattr(model, "get_base_model") else model
    hidden = base.model(input_ids=ids, use_cache=False).last_hidden_state[0, -n - 1:-1]
    target = ids[0, -n:]
    tot = 0.0
    for i in range(0, n, 128):
        tot = tot + torch.utils.checkpoint.checkpoint(_chunk_ce, base.lm_head, hidden[i:i + 128], target[i:i + 128],
                                                      use_reentrant=False)
    return tot / n, n


def load(path, tok, max_len):
    out = []
    for line in open(path, encoding="utf-8"):
        e = encode(tok, json.loads(line), max_len)
        if e:
            out.append(e)
    return out


@torch.no_grad()
def val_loss(model, data, dev):
    model.eval()
    tot = n = 0
    for e in data:
        loss, k = answer_loss(model, e, dev)
        tot += loss.item() * k
        n += k
    model.train()
    return tot / n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3.5-0.8B")
    ap.add_argument("--data", default="data/train.jsonl")
    ap.add_argument("--val", default="data/val.jsonl")
    ap.add_argument("--out", default="runs/q35")
    ap.add_argument("--epochs", type=float, default=1.0)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--accum", type=int, default=8)
    ap.add_argument("--max-len", type=int, default=4096)
    ap.add_argument("--limit", type=int, default=0, help="use only this many examples (a quick trial)")
    a = ap.parse_args()
    torch.manual_seed(0)
    random.seed(0)
    dev = "cuda"
    tok = AutoTokenizer.from_pretrained(a.model)
    train = load(a.data, tok, a.max_len)
    val = load(a.val, tok, a.max_len)[:60]
    if a.limit:
        train = train[:a.limit]
    print(f"{len(train)} training examples, {len(val)} for validation; longest "
          f"{max(len(e['input_ids']) for e in train)} tokens", flush=True)
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, use_kernels=False).to(dev)
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    cfg = LoraConfig(r=a.rank, lora_alpha=2 * a.rank, lora_dropout=0.05, target_modules=TARGETS,
                     task_type="CAUSAL_LM")
    model = get_peft_model(model, cfg)
    model.print_trainable_parameters()
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.0)
    steps = math.ceil(len(train) * a.epochs / a.accum)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / 10) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / steps))))
    os.makedirs(a.out, exist_ok=True)
    log = open(os.path.join(a.out, "log.txt"), "a", encoding="utf-8")
    print(f"validation loss before: {val_loss(model, val, dev):.4f}", file=log, flush=True)
    order = []
    while len(order) < steps * a.accum:
        idx = list(range(len(train)))
        random.shuffle(idx)
        order += idx
    order = order[:steps * a.accum]
    t0, run = time.time(), 0.0
    model.train()
    for step in range(steps):
        for k in range(a.accum):
            e = train[order[step * a.accum + k]]
            loss = answer_loss(model, e, dev)[0] / a.accum
            loss.backward()
            run += loss.item()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        opt.zero_grad(set_to_none=True)
        if (step + 1) % 10 == 0 or step == 0:
            el = time.time() - t0
            msg = (f"step {step + 1}/{steps}  loss {run / (1 if step == 0 else 10):.4f}  "
                   f"{el / 60:.1f} min, about {el / (step + 1) * (steps - step - 1) / 60:.0f} min left")
            print(msg, flush=True)
            print(msg, file=log, flush=True)
            run = 0.0
        if (step + 1) % 100 == 0 or step + 1 == steps:
            model.save_pretrained(os.path.join(a.out, f"adapter-{step + 1}"))
            v = val_loss(model, val, dev)
            print(f"  validation loss {v:.4f}", flush=True)
            print(f"  validation loss {v:.4f}", file=log, flush=True)
    model.save_pretrained(os.path.join(a.out, "adapter"))
    merged = model.merge_and_unload()
    merged.save_pretrained(os.path.join(a.out, "merged"), safe_serialization=True)
    tok.save_pretrained(os.path.join(a.out, "merged"))
    print("saved", a.out, flush=True)


if __name__ == "__main__":
    main()
