"""CO1. Python 3.10+. Arithmetic and menu tests only, no game access.

All inputs to pick() are already eligible nonterminal C candidates. Passing
edges means that the caller verified H eligibility on public state. Only
call after the original policy has selected a deterministic complete route.
Never call on a B override, terminal, hidden draw or fallback.
"""
import argparse
import json
import math
import sys

# N, K, max steps per module per seed, h per room, extra positive budgets, greedy, j
PLANS = {
    "L": (4096, 2, 768, 128, (64, 32, 16), True, 32),
    "M": (2048, 1, 512, 96, (64, 32, 16), True, 16),
    "S": (1024, 1, 256, 64, (64, 32), False, 8),
    "minimum": (256, 1, 64, 16, (32,), False, 0),
}

def costs(plan):
    n, k, steps, h, extra, greedy, j = plan
    counts = {"fixed": 1, "training_entry": n, "update_with_recheck": 2*k*steps,
              "donor_start": 4*h, "fight96": 2*h*(2+4*k)}
    for b in (64, 32, 16):
        counts["fight"+str(b)] = 2*h*(1+2*k) if b in extra else 0
    counts["greedy"] = 2*h*(1+k) if greedy else 0
    counts["two_act_run"] = j*3
    return counts

def cases(counts):
    return sum(v for key, v in counts.items() if key.startswith("fight") or key == "greedy")

def margin(damage, saved_hp):
    if not all(math.isfinite(x) and x >= 0 for x in (damage, saved_hp)) or damage+saved_hp <= 0:
        raise ValueError("require a strict gain and no regression on any compared axis")
    return min(3., math.log1p(damage/6 + saved_hp/5))

def local_loss(f_pos, f_neg, damage, saved_hp, weight=1.):
    return weight * max(0., margin(damage, saved_hp) - (f_pos-f_neg))**2

def preference_loss(r_pos, r_neg, beta=1.):
    # r is the sum of legal log probability changes after the common prefix
    z = beta*(r_neg-r_pos)
    return max(z, 0.) + math.log1p(math.exp(-abs(z)))

def pick(w, f, h_edges, original, arm, eps=0.5):
    """Stable original menu order. R may switch only along a direct H edge."""
    if arm not in ("W", "R", "L", "RL", "A", "ALL"):
        raise ValueError("unknown arm")
    if not 0 <= original < len(w) or not math.isfinite(eps) or eps < 0:
        raise ValueError("invalid menu")
    if arm in ("W", "A") or len(w) < 2:
        return original
    if not all(map(math.isfinite, w)) or w[original] != max(w):
        return original
    near = [j for j, y in enumerate(w) if w[original]-y <= eps]
    if len(near) < 2:
        return original
    if arm != "L":
        h_edges = tuple(h_edges)
        if any(i == j or not (0 <= i < len(w) and 0 <= j < len(w)) for i, j in h_edges):
            return original
        edges = {(i, j) for i, j in h_edges if i in near and j in near}
        # Detect even a disconnected cycle. Do not infer additional preferences.
        live = set(near)
        while live:
            top = live - {j for i, j in edges if i in live and j in live}
            if not top:
                return original
            live -= top
        keep = [i for i in near if i not in {j for _, j in edges}]
        if arm == "R":
            options = [i for i in keep if (i, original) in edges]
            return max(options, key=lambda i: w[i], default=original)
        near = keep
    if len(f) != len(w) or not near or not all(math.isfinite(f[i]) for i in near):
        return original
    return max(near, key=lambda i: (f[i], w[i], -i))

def template():
    blank = dict.fromkeys(costs(PLANS["L"]))
    return {"elapsed_seconds": None, "closing_seconds": 1200,
            "seconds_per_unit": blank, "volumes": [
                {"name": "replace_with_volume", "free_bytes": None,
                 "stop_bytes": 105_000_000_000, "peak_bytes_per_unit": blank}]}

def number(x):
    if type(x) not in (int, float) or not math.isfinite(x) or x < 0:
        raise ValueError("fill non-negative measurements, including explicit zeros")
    return x

def dot(counts, rates):
    if set(counts) != set(rates):
        raise ValueError("cost key mismatch")
    return sum(n*number(rates[key]) for key, n in counts.items())

def check(plan, data):
    cs = costs(plan)
    if not data["volumes"]:
        raise ValueError("include each relevant volume")
    seconds = data["seconds_per_unit"]
    if any(number(seconds[k]) <= 0 for k,v in cs.items() if v and k != "fixed"):
        raise ValueError("positive unit time required for each active item")
    wall = number(data["elapsed_seconds"]) + 1.2*dot(cs, seconds) + max(1200, number(data["closing_seconds"]))
    spaces = []
    for v in data["volumes"]:
        floor = max(105_000_000_000, number(v["stop_bytes"]))
        spaces.append(number(v["free_bytes"]) - floor - 1.2*dot(cs, v["peak_bytes_per_unit"]))
    return dict(estimated_total_seconds=round(wall, 2), min_spare_above_stop=math.floor(min(spaces)),
                within_estimates=wall <= 7200 and min(spaces)>0)

def tests():
    assert [cases(costs(p)) for p in PLANS.values()] == [7168,3264,1536,288]
    assert margin(6,0)==margin(0,5) and margin(1000,0)==3
    assert local_loss(2,0,6,0)==0 and local_loss(0,1,6,0)>0
    assert preference_loss(1,0)<preference_loss(0,0)<preference_loss(-1,0)
    # Synthetic controlled menus only.
    for arm in ("R","L","RL","ALL"):
        assert pick([10,9.5,8],[0,1,99],[(1,0)],0,arm)==1
        assert pick([10,9.49],[0,1],[(1,0)],0,arm)==0
    assert pick([1,.99],[0,1],[],0,"R")==0
    assert pick([1,.99],[0,1],[],0,"L")==1
    assert pick([1,.99],[2,1],[(1,0)],0,"RL")==1
    assert pick([1,.99],[0,1],[(0,1),(1,0)],0,"RL")==0
    assert pick([1,.99],[0,1],[(1,0)],0,"A")==0
    assert pick([1,.99],[0,1],[(1,0)],0,"W")==0
    assert pick([1],[1],[],0,"ALL")==0
    assert pick([1,1],[2,2],[],0,"L")==0
    assert pick([1,.99],[0,float("nan")],[],0,"L")==0
    z=template()
    z["elapsed_seconds"]=10
    z["seconds_per_unit"]=dict.fromkeys(z["seconds_per_unit"], .1)
    vol=z["volumes"][0]
    vol["free_bytes"]=107_000_000_000
    vol["peak_bytes_per_unit"]=dict.fromkeys(z["seconds_per_unit"],100)
    assert check(PLANS["L"],z)["within_estimates"]
    vol["free_bytes"]=105_000_000_000
    assert not check(PLANS["minimum"],z)["within_estimates"]
    vol["free_bytes"]=107_000_000_000
    z["elapsed_seconds"]=6100
    assert not check(PLANS["minimum"],z)["within_estimates"]

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--template", action="store_true")
    group.add_argument("--pilot", help="JSON, remaining costs only, UTF-8 or UTF-8 BOM")
    args=parser.parse_args()
    if args.template:
        print(json.dumps(template(),indent=2))
        sys.exit()
    if not __debug__:
        sys.exit("enable assertions")
    tests()
    print("Reference checks passed. No game, native replay, training or scheduling performed.")
    data=None
    if args.pilot:
        with open(args.pilot,encoding="utf-8-sig") as src:
            data=json.load(src)
    for name,p in PLANS.items():
        c=costs(p)
        print(name, cases(c), "confirmation battles", c)
        if data is not None:
            print(check(p,data))
