"""Check the frozen 5C roster against explicit historical seed registries."""
from hashlib import sha256

from act_portfolio_paths import NIGHT, OUT, P2B, P4A, P5A, P5B, REPO, read, save
from shared_paths import HARD


def audit():
    plan=read(OUT/"world-plan.json")
    prior=read(P5B/"source-contract.json")
    paths={
        "hard":HARD/"panel.json",
        "natural":HARD/"natural-panel.json",
        "portfolio_2b":P2B/"root-plan.json",
        "portfolio_3":NIGHT/"training-source-contract-00.json",
        "portfolio_4a":P4A/"evaluation-plan.json",
        "portfolio_5a":P5A/"frozen-predictions.json",
        "portfolio_5b":P5B/"source-contract.json",
        "portfolio_5b_roster":P5B/"entrance-plan.json",
        "rep_10a":REPO/"experiments/m1-rep-10a/contract.json",
        "rep_12b":REPO/"experiments/m1-rep-12b-night/protocol.json",
        "rep_12h":REPO/"experiments/m1-rep-12h-night/protocol.json",
        "temp_2c":REPO/"experiments/m1-rep-12-temp-2c-night/first/run/worlds.json",
    }
    registry={name:{"path":path.relative_to(REPO).as_posix(),"sha256":sha256(path.read_bytes()).hexdigest()}
              for name,path in paths.items()}
    for key in ("hard","natural","portfolio_2b","portfolio_3","portfolio_4a","portfolio_5a"):
        assert registry[key]["sha256"]==prior["isolation"]["source_registry"][paths[key].name]
    sources={name:read(path) for name,path in paths.items() if name in ("hard","natural","portfolio_2b","portfolio_4a","portfolio_5a")}
    used={r["job"]["seed"] for name in ("hard","natural") for g in sources[name]["panels"].values() for r in g}
    used.update(r["seed"] for r in sources["portfolio_2b"]["roots"])
    used.update(seed for k in ("full","screen","extra") for seed,_ in sources["portfolio_4a"][k])
    used.update(r["seed"] for r in sources["portfolio_5a"]["panel"])
    assert len(used)==prior["isolation"]["explicit_opened_worlds"]
    formal=set(plan["panel"])
    pilot=set(plan["pilot"])
    ranges={tuple(r) for r in plan["excluded_ranges"]}
    assert set(map(tuple,prior["isolation"]["ranges"]))<ranges
    assert (prior["first"],prior["max_worlds"]) in ranges
    assert len(formal)==plan["target"]==len(plan["panel"])
    assert len(pilot)==len(plan["pilot"]) and pilot.isdisjoint(formal)
    assert (formal|pilot).isdisjoint(used)
    assert not any(lo<=s<lo+n for s in formal|pilot for lo,n in ranges)
    receipt=dict(isolated=True,formal=len(formal),pilot=len(pilot),explicit=len(used),ranges=len(ranges),
                 formal_order=plan["order_sha"],registry=registry)
    save(OUT/"source-audit.json",receipt)
    return receipt


if __name__=="__main__":
    r=audit()
    print(r["formal"],"formal /",r["pilot"],"pilot, disjoint from",r["ranges"],"historical ranges and",r["explicit"],"explicit worlds")
