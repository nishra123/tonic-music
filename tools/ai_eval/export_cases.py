"""Write cases.json for the in-browser measurement page (ai-eval.html)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from cases import cases  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else "cases.json"
json.dump(cases(), open(out, "w", encoding="utf-8"), indent=1)
print(f"{len(cases())} cases -> {out}")
