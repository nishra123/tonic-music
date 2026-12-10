# Measuring the playground's AI

`cases.py` holds 40 requests: the first 20 (10 new songs, 10 edits) and 20 "unseen" ones in everyday wording,
written before any training data existed and kept out of it, each with an automatic check that the answer did what was
asked. The AI gets the same instructions everywhere (`tonicmusic/ai.py`); Tonic checks every answer and a refused
answer goes back to the model with the error (3 tries).

- `eval_torch.py MODEL` - on an NVIDIA GPU with PyTorch (fast, for comparing models and later fine-tunes)
- `eval.mjs MODEL` - in Node with the browser's ONNX files (CPU)
- `ai-eval.html?model=...` - in a browser, next to the playground (`export_cases.py` writes `ai-cases.json`)
- `summarize.py results/*.json` - what the visitor ends up with (a refused answer keeps the starter song), per set
- `eval_torch.py MODEL --set unseen` - only one set

## Results, 2026-12-10 (greedy decoding, RTX 3060 Laptop, fp16)

"Served" counts the songs the visitor ends up with that do what was asked (a refused answer keeps the starter song).

| model | browser download | served, first 20 | served, unseen 20 | answers that run (of 40) | median time |
|---|---|---|---|---|---|
| keyword reader alone (no AI) | - | 9 | 8 | - | - |
| Qwen2.5-Coder-0.5B-Instruct | 560 MB | 10 | - | - | 48 s |
| Qwen3.5-0.8B | 490 MB | 13 | 12 | 32 | 73-80 s |
| Qwen2.5-Coder-1.5B-Instruct | 1.3 GB | 15 | 13 | 30 | 59-68 s |
| **Qwen3.5-0.8B + Tonic LoRA** (`../ai_train`) | 490 MB | **17** | **17** | **40** | 68-80 s |

The fine-tuned model's misses: two new songs where it dropped an instrument the starter song already had (the
only two cases where an AI made a right song worse), and features the training data barely covered (a tempo
that speeds up, strumming, swing, a slow tempo from "to fall asleep to"). In the browser it is the same file
size and graph as the base model, so it runs at the same speed (a 52-line change took about 100 s plus 30 s
loading on this laptop).

Each set has 20 requests: a difference of one or two is noise. No base model made a right starter song worse.
In the browser on an Intel UHD (gen-9) laptop GPU, Qwen3.5-0.8B wrote about 6 tokens/s (a change takes
2-3 minutes) and Qwen2.5-Coder-0.5B about 2 tokens/s; a discrete graphics card is much faster.
Common mistakes: using an instrument it never created, a kit name as a groove, spaces in section names,
inventing methods (`drums.solo()`), and runaway repetition on long songs. Tonic's error messages now name
the fix for the first and last-but-one, and answers are capped in length.
