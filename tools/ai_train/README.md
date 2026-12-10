# Training the playground's AI

A small model that writes Tonic code, fine-tuned from Qwen3.5-0.8B with LoRA on examples made by code, then put
back into the browser's 4-bit ONNX file. Every training answer was run by Tonic and passed the request's own check.
Nothing was scraped, and no other AI wrote any of it.

## 1. Make the data

    python make_data.py --n 3000 -o data/train.jsonl --seed 1
    python make_data.py --n 200  -o data/val.jsonl   --seed 2

Each example is a request, a starting song and the answer, written in the page's chat format (`tonicmusic.ai`):

- **Changes** to a starter song: swap, remove or add an instrument, a melody in one section, tempo, groove, drum
  kit, volume / pan / reverb, repeat or remove a section, add a bridge, title / master / swing, raga and taal, and
  15% with two changes at once.
- **New songs** from plain words and scenes ("music for a car chase"): the answer is the keyword reader's starter
  song with what it missed put right.

Requests from the test set (`../ai_eval/cases.py`) are never used, and the generator's scenes avoid its themes.
About 1% of the generated examples fail their check and are thrown away.

## 2. Fine-tune (one 6 GB GPU)

    python train_lora.py --data data/train.jsonl --val data/val.jsonl --out runs/q35-a --limit 2400

LoRA r16 / alpha 32 on every attention, linear-attention and MLP projection (10.2M parameters), lr 2e-4,
batch 8 (by accumulation), one epoch. The loss is on the answer only, computed in chunks so the 248k-word output
layer fits in 6 GB. It saves `adapter/` and `merged/` (the full model with LoRA merged in).

On an RTX 3060 Laptop held at about 44 W, 300 steps took about 6.5 hours (Windows has no fast kernels for
Qwen3.5's linear attention). Validation loss fell from 0.080 to 0.0056.

## 3. Put it in the browser file

    python export_onnx.py SRC_DIR runs/q35-a/merged OUT_DIR/onnx

`SRC_DIR` holds `model_q4f16.onnx` and its data from `onnx-community/Qwen3.5-0.8B-Text-ONNX`. LoRA changes only
the linear layers, so the script re-quantizes them in the graph's own 4-bit layout (blocks of 32, fp16 scales) and
replaces the bytes; the graph and everything else stay as published. Put the repository's `config.json`,
tokenizer and chat template next to `onnx/`.

Check: re-quantizing the original weights reproduces the published file (99.7% of 4-bit values identical, the same
top-1 word at every position). On held-back answers the trained ONNX file predicts 99.4% of tokens right, the
trained PyTorch model 99.8%, the original 95.9%.

To try a local build in the playground, put it in `docs/playground/models/NAME/` (ignored by git) and open the page
with `?ai=local:NAME`.

## Results

See `../ai_eval/README.md`.
