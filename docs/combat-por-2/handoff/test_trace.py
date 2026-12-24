import copy
import json
from pathlib import Path
from check_trace import check_pair, run

src = Path(__file__).with_name("example.jsonl").read_text(encoding="utf-8").splitlines()
assert run(src) == 2
cases = [json.loads(x) for x in src]
def reject(pair):
    try:
        check_pair(pair)
    except ValueError:
        return
    raise AssertionError("invalid input accepted")

for field, val in (("first", "z"), ("private_id", "a"), ("keys", ["x"]), ("quotes", []),
                   ("budget", 96), ("actor_calls", 1)):
    pair = copy.deepcopy(cases[0])
    pair["right"][field] = val
    reject(pair)
for mode in range(5):
    pair = copy.deepcopy(cases[mode == 4])
    for r in pair.values():
        p = r["proposals"][0]
        if mode == 0:
            r["commit"].append("z")
        elif mode == 1:
            p["after"] = ["z"]
        elif mode == 2:
            p["sent_to_C"] = True
        elif mode == 3:
            r["random_override"] = True
            r["commit"].append("z")
            r["first_reveal_at"] = None
        else:
            p["instant"] = True
    reject(pair)
print("2 positive, 11 negative checks passed")
