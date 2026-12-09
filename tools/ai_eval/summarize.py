"""Compare measured models by what the visitor ends up with.

The page keeps the starter song (new requests) or the visitor's song (edits) when the AI's answer is refused, so
a request counts as served when the AI's accepted answer passes its check, or when the AI failed and the starter
song already passed it. "Worse" counts answers Tonic accepted that undid a starter song that was already right.

    python summarize.py results/*-v2.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from cases import cases  # noqa: E402
from tonicmusic import ai  # noqa: E402

START = {c["id"]: bool(ai.check_reply("```python\n" + c["start"] + "```", c["check"], c["start"])["done"])
         for c in cases()}
print(f"{'model':42} served  AI-done  worse  runs  1st-try  median s   (keyword reader alone: "
      f"{sum(START.values())}/{len(START)})")
for path in sys.argv[1:]:
    rs = json.load(open(path, encoding="utf-8"))
    served = sum(1 for r in rs if (r["done"] if r["ok"] else START[r["id"]]))
    worse = sum(1 for r in rs if r["ok"] and not r["done"] and START[r["id"]])
    secs = sorted(sum(t["seconds"] for t in r["tries"]) for r in rs)
    print(f"{os.path.basename(path)[:-5]:42} {served:3}/{len(rs)}  {sum(r['done'] for r in rs):5}  {worse:5}  "
          f"{sum(r['ok'] for r in rs):4}  {sum(r['tries'][0]['ok'] for r in rs):6}  {secs[len(secs) // 2]:8.0f}")
