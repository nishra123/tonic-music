"""Checks AI answers for eval.mjs, one JSON object per line on stdin and stdout.

    {"op": "cases"}                       -> {"cases": [{id, kind, request, messages, start_ok}]}
    {"op": "check", "id": ..., "reply": ...} -> {ok, done, line, error, retry, code, seconds}
ok = Tonic accepts the code; done = it also passes the case's check.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.dirname(__file__))

from tonicmusic import ai  # noqa: E402
from cases import cases  # noqa: E402

CASES = {c["id"]: c for c in cases()}


def judge(case: dict, reply: str) -> dict:
    return ai.check_reply(reply, case["check"], case["start"])


def main():
    for raw in sys.stdin:
        q = json.loads(raw)
        if q["op"] == "cases":
            out = []
            for c in CASES.values():
                j = judge(c, "```python\n" + c["start"] + "```")
                out.append({"id": c["id"], "kind": c["kind"], "request": c["request"],
                            "messages": ai.messages(c["request"], c["start"]), "start_done": j["done"]})
            ans = {"cases": out}
        else:
            c = CASES[q["id"]]
            ans = judge(c, q["reply"])
        sys.stdout.write(json.dumps(ans) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
