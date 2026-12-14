"""Check roster, key fingerprints and permanent slots before summarizing outcomes."""
from collections import Counter,defaultdict
from hashlib import sha256
import sys
from os0_analysis import ROOT,HERE,write,data
import orjson


def order(*parts):
    return sha256(orjson.dumps(["OS0.v1",*parts])).hexdigest()


def pins():
    for file in ("freeze.json","frozen-time.json","key-audit.json","triggers.json"):
        raw=(ROOT/file).read_bytes()
        dst=HERE/file
        if dst.exists():
            assert dst.read_bytes()==raw
        else:
            dst.write_bytes(raw)
    record=data(ROOT/"frozen-time.json")["freeze"]
    assert sha256((HERE/"freeze.json").read_bytes()).hexdigest()==record["sha256"]
    audit=data(ROOT/"key-audit.json")
    assert audit["freeze"]==record
    assert audit["code"]==sha256((HERE/"os0_run.py").read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    return data(HERE/"freeze.json"),audit


def integrity(root,wide):
    pre=root["pre"]
    changes=[]
    assert len(root["choices"])==(root["count"]+1 if wide else 2)
    for i,c in enumerate(root["choices"]):
        after=c["state"]
        assert all(pre[key]==after[key] for key in set(pre)-{"hp","deck"})
        diffs=[j for j,(x,y) in enumerate(zip(pre["deck"],after["deck"],strict=True)) if x!=y]
        if not i:
            assert not diffs and pre["hp"]<=after["hp"]<=pre["max"]
        else:
            upgrade=c["upgrade"]
            idx=upgrade["index"]
            assert diffs==[idx] and pre["hp"]==after["hp"]
            assert pre["deck"][idx]==upgrade["before"] and after["deck"][idx]==upgrade["after"]
            assert pre["instances"][idx]==upgrade["uid"]
            assert upgrade["before"]["level"]+1==upgrade["after"]["level"]
            assert upgrade["before"]["kind"]==upgrade["card"]==upgrade["after"]["kind"]
            changes.append(idx)
    assert len(changes)==len(set(changes))


def preflight():
    lock,audit=pins()
    inv=data(ROOT/"inventory.json.gz")
    pool=data(ROOT/"qualified.json.gz")
    sources={v["seed"]:v for v in inv["records"]}
    roots={x["seed"]:x for x in pool["roots"]}
    assert sources.keys()==roots.keys()|{e[0] for e in pool["excluded"]}
    for seed,r in roots.items():
        src=sources[seed]["request"]
        assert r["root"]==order("public",src["public"],r["boss"],src["nodes"])
        integrity(r,False)
    pilot=data(ROOT/"pilot.json.gz")
    witness=data(ROOT/"accept.json.gz")
    observed=[]
    for r,x in zip(pilot,witness["articles"],strict=True):
        assert x["seed"]==r["seed"] and x["witness"]["status"]=="verified"
        for p in x["pairs"]:
            assert p["pre_to_boss"]==p["standard_to_boss"]==["floor"]
            assert not p["board_changes"]
            assert {"hand","bag"}<=set(p["other_key_changes"])
        observed.append(dict(seed=r["seed"],boss=r["boss"],pre=r["pre"]["hp"],maximum=r["pre"]["max"],
            rest=r["choices"][0]["state"]["hp"],upgrade=r["choices"][1]["upgrade"]["card"],
            family=r["choices"][1]["upgrade"]["after"]["card_type"],real_replayed=len(x["witness"]["actions"])))
    domains=dict(pilot=[r["seed"] for r in pilot],**lock["roles"])
    seeds=sum((domains[role] for role in ("pilot","dev","confirm","wide")),[])
    assert len(set(seeds))==len(seeds)==220
    assert [s for s in roots if s not in domains["pilot"]][:204]==seeds[16:]
    before=[]
    after=[]
    owners={}
    collisions=[]
    for seed in seeds:
        h=roots[seed]["root"]
        for f in (0,1):
            for k in range(64):
                world=int(order("move",h,f,k)[:16],16)
                digest=order("actor",h,f,k)
                old=actor=int(digest[:8],16)
                pos=[seed,f,k]
                if actor in owners:
                    collisions.append([owners[actor],pos])
                    actor=int(digest[8:16],16)
                owners[actor]=pos
                before.append((world,old))
                after.append((world,actor))
    assert order(before)==audit["before"]==lock["schedule_hash"] and order(after)==audit["after"]
    assert len(collisions)==lock["internal_key_duplicates"]==1
    assert all(len(set(c))==audit["n"] for c in zip(*after))
    groups={}
    for role in ("dev","confirm","wide"):
        cohort=data(ROOT/(role+".json.gz"))
        kept=cohort["roots"]
        drop={r[0] for r in cohort["exclusions"]}
        assert [r["seed"] for r in kept]==[s for s in domains[role] if s not in drop]
        for r in kept:
            integrity(r,role=="wide")
            assert r["choices"][:2]==roots[r["seed"]]["choices"]
        groups[role]=dict(assigned=len(domains[role]),analyzed=len(kept),excluded=cohort["exclusions"],
            bosses=Counter(r["boss"] for r in kept),actions=sum(len(r["choices"]) for r in kept),
            full_hp=sum(r["pre"]["hp"]==r["pre"]["max"] for r in kept),
            rest=sum(r["base"]==0 for r in kept),cards=Counter(r["choices"][1]["upgrade"]["after"]["card_type"] for r in kept))
    record=dict(inspected=inv["inspected"],menus=len(sources),ordinary=len(roots),
        empty_potions=sum(not r["request"]["public"]["potions"] for r in sources.values()),
        first_exclusions=Counter(e[1] for e in pool["excluded"]),collisions=collisions,keys=audit["n"],
        groups=groups,pilot=observed,rejections=[e[1] for e in witness["negative"]])
    write(HERE/"entry-results.json",record)
    print("checked",len(roots),"ordinary roots,",len(after),"key pairs,",len(observed),"real witnesses")


def outcomes():
    # Keep only paired binary outcomes needed for independent offline reproduction.
    panels={}
    for role in ("dev","confirm","wide"):
        cohort=data(ROOT/(role+".json.gz"))["roots"]
        width=16 if role=="wide" else 64
        entries=defaultdict(dict)
        for path in sorted((ROOT/"audits").glob(role+"*.json.gz")):
            for x in data(path)["rows"]:
                group=entries[x["seed"]]
                key=x["fold"],x["option"],x["k"]
                assert key not in group
                group[key]=x["win"]
        rows=[]
        for r in cohort:
            g=entries[r["seed"]]
            actions=[None]+[dict(card=c["upgrade"]["card"],slot=c["upgrade"]["index"]) for c in r["choices"][1:]]
            assert len(g)==2*len(actions)*width
            wins=[["".join(str(g[f,i,k]) for k in range(width)) for i in range(len(actions))] for f in (0,1)]
            rows.append(dict(seed=r["seed"],base=r["base"],choices=actions,wins=wins))
        panels[role]=rows
    write(HERE/"outcomes.json.gz",panels)


if __name__=="__main__":
    preflight()
    if sys.argv[1:]==["all"]:
        outcomes()
