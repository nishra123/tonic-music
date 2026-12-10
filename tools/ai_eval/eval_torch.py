"""Measure a model on the playground's requests with PyTorch on a GPU (faster than the browser for comparing models).

    python eval_torch.py Qwen/Qwen2.5-Coder-0.5B-Instruct [--adapter lora_dir] [--only edit1] [--tries 3]

Same cases, checks and retry messages as the browser (ai.py, cases.py); greedy decoding like the page.
Writes results/<model>.json and prints one line per request and a summary.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

import torch  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from cases import cases  # noqa: E402
from tonicmusic import ai  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--adapter")
    ap.add_argument("--only")
    ap.add_argument("--set", default="all", choices=["all", "seen", "unseen"])
    ap.add_argument("--tries", type=int, default=3)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(a.model)
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.float16, device_map="cuda",
                                                 use_kernels=False)
    if a.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, a.adapter)
    model.eval()

    def generate(msgs, limit):
        enc = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True,
                                      enable_thinking=False)
        ids = enc["input_ids"].to("cuda")
        t = time.time()
        with torch.no_grad():
            out = model.generate(ids, max_new_tokens=limit, do_sample=False, repetition_penalty=1.05,
                                 pad_token_id=tok.eos_token_id)
        new = out[0, ids.shape[1]:]
        return tok.decode(new, skip_special_tokens=True), len(new), time.time() - t

    results = []
    for c in cases():
        if (a.only and c["id"] != a.only) or (a.set != "all" and c.get("set", "seen") != a.set):
            continue
        msgs = ai.messages(c["request"], c["start"])
        tries = []
        for _ in range(a.tries):
            reply, n, secs = generate(msgs, ai.max_tokens(c["start"]))
            j = ai.check_reply(reply, c["check"], c["start"])
            tries.append({"ok": j["ok"], "done": j["done"], "error": j["error"], "line": j["line"],
                          "tokens": n, "seconds": secs, "code": j["code"], "reply": reply})
            if j["ok"]:
                break
            msgs = msgs + j["retry"]
        last = tries[-1]
        r = {"id": c["id"], "kind": c["kind"], "request": c["request"], "ok": last["ok"], "done": bool(last["done"]),
             "attempts": len(tries), "tries": tries}
        results.append(r)
        tag = "DONE" if r["done"] else "ok  " if r["ok"] else "FAIL"
        print(f"{c['id']:<6} {tag} after {len(tries)}  {sum(t['seconds'] for t in tries):5.0f} s  {c['request']}"
              + ("" if last["ok"] else f"  | {last['error'][:100]}"), flush=True)
    n = len(results)
    cnt = lambda f: sum(1 for r in results if f(r))
    print(f"\n{a.model}{' + ' + a.adapter if a.adapter else ''}: runs {cnt(lambda r: r['ok'])}/{n}, "
          f"does what was asked {cnt(lambda r: r['done'])}/{n} "
          f"(new {cnt(lambda r: r['done'] and r['kind'] == 'new')}, edit {cnt(lambda r: r['done'] and r['kind'] == 'edit')}), "
          f"first try runs {cnt(lambda r: r['tries'][0]['ok'])}/{n}")
    os.makedirs("results", exist_ok=True)
    name = a.model.split("/")[-1] + (a.tag and "-" + a.tag)
    with open(f"results/{name}.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
