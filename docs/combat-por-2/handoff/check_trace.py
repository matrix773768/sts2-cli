"""Check paired public decisions exported as UTF-8 JSONL. Python 3.9+, no dependencies."""
import json
import sys
from pathlib import Path

FIELDS = ("public", "arm", "budget", "keys", "proposals", "quotes", "first", "commit")

def check_pair(pair):
    left, right = pair["left"], pair["right"]
    if not left["private_id"] or not right["private_id"] or left["private_id"] == right["private_id"]:
        raise ValueError("different private fixtures required")
    for f in FIELDS:
        if left[f] != right[f]:
            raise ValueError("pre-reveal discrepancy in " + f)
    for row in (left, right):
        if not row["public"] or not row["arm"] or not row["budget"]:
            raise ValueError("missing identity")
        if row["actor_calls"] != 0:
            raise ValueError("combat actor")
        if not row["first"] or not row["commit"] or row["first"] != row["commit"][0]:
            raise ValueError("first binding")
        if row["random_override"] and len(row["commit"]) != 1:
            raise ValueError("multi-action random override")
        b = row["first_reveal_at"]
        if b is not None and (type(b) is not int or b < 0 or b >= len(row["commit"]) or b + 1 != len(row["commit"])):
            raise ValueError("invalid reveal index or continuation past barrier")
        for p in row["proposals"]:
            k = p["kind"]
            if k not in ("C", "terminal", "reveal", "fallback"):
                raise ValueError("unknown proposal type")
            if p["sent_to_C"] and (k != "C" or not p["native_verified"]):
                raise ValueError("illegal C input")
            if k == "reveal":
                if not p["action"] or p["after"] or (p["instant"] and p["prefix"]):
                    raise ValueError("unsafe reveal proposal")
    for f in ("random_override", "first_reveal_at"):
        if left[f] != right[f]:
            raise ValueError("inconsistent boundary in " + f)

def run(lines):
    n = 0
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            check_pair(json.loads(line))
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            raise ValueError(f"line {i}: {exc}") from exc
        n += 1
    if n == 0:
        raise ValueError("no data")
    return n

if __name__ == "__main__":
    with Path(sys.argv[1]).open(encoding="utf-8-sig") as f:
        print("paired trace checks passed:", run(f))
