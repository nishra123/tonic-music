# Measuring the playground's AI

`cases.py` holds 20 requests (10 new songs, 10 edits), each with an automatic check that the answer did what was
asked. The AI gets the same instructions everywhere (`tonicmusic/ai.py`); Tonic checks every answer and a refused
answer goes back to the model with the error (3 tries).

- `eval_torch.py MODEL` - on an NVIDIA GPU with PyTorch (fast, for comparing models and later fine-tunes)
- `eval.mjs MODEL` - in Node with the browser's ONNX files (CPU)
- `ai-eval.html?model=...` - in a browser, next to the playground (`export_cases.py` writes `ai-cases.json`)
- `summarize.py results/*.json` - what the visitor ends up with (a refused answer keeps the starter song)

## Results, 2026-12-10 (greedy decoding, RTX 3060 Laptop, fp16)

| model | browser download | served | AI right | edits right | median time |
|---|---|---|---|---|---|
| keyword reader alone (no AI) | - | 9/20 | - | 0/10 | - |
| Qwen2.5-Coder-0.5B-Instruct | 560 MB | 10/20 | 10 | 1/10 | 48 s |
| **Qwen3.5-0.8B** (page default) | 490 MB | 13/20 | 10 | 4/10 | 73 s |
| Qwen2.5-Coder-1.5B-Instruct (page option) | 1.3 GB | 15/20 | 14 | 6/10 | 68 s |

20 requests is a small set: a difference of one or two is noise. No model made a right starter song worse.
In the browser on an Intel UHD (gen-9) laptop GPU, Qwen3.5-0.8B wrote about 6 tokens/s (a change takes
2-3 minutes) and Qwen2.5-Coder-0.5B about 2 tokens/s; a discrete graphics card is much faster.
Common mistakes: using an instrument it never created, a kit name as a groove, spaces in section names,
inventing methods (`drums.solo()`), and runaway repetition on long songs. Tonic's error messages now name
the fix for the first and last-but-one, and answers are capped in length.
