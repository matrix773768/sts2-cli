"""Recover the exact 5C physical tape and build a frozen stratified Boss engineering roster."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

from ceiling0_paths import ASSET, OUT, P5C, RAW, WORKERS, digest, pin, read, save
from pipeline import p
from special_portfolio_data import get


def scan(item):
    raw,proof=item
    a,b=get(raw),get(proof)
    assert b["source"]==raw
    counts=Counter()
    cases=[]
    for index,row in enumerate(a["rows"]):
        seed=row["seed"]
        counts[row["status"]]+=1
        if "world" not in row:
            continue
        w=row["world"]
        data=b["rows"][str(seed)]
        assert data["hash"]==w["hash"] and w["world"]==seed
        assert len(w["tape"])==w["steps"]
        for i,f in enumerate(w["settled"]):
            if f["boss"]!=1:
                continue
            offset=f["entry_step"]
            hp=f["entry"]
            end=f["actions"][-1][0]
            fight=[v[1] for v in f["actions"]]
            entry=[offset,f["floor"],f["enc"],"Boss",1,hp]
            assert data["entries"][i]==entry and data["settlements"][i]==[end,f["hp"]]
            assert w["tape"][offset:end+1]==fight
            assert row["status"]==("Boss1Clear" if f["win"] else "Death")
            source=dict(raw=raw,proof=proof,index=index,fight=i)
            prefix=w["tape"][:offset]
            identity=digest([seed,prefix,f["enc"],f["floor"]])
            job=p.full(seed,task="C",prefix=prefix,floor=f["floor"],act=1,enc=f["enc"],room="Boss",boss=1,pct=0)
            cases.append(dict(id=identity,seed=seed,source=source,job=job,enc=f["enc"],entry_hp=hp,
                              win=f["win"],hp=f["hp"],potions=f["potions"],actions=fight))
    return cases,counts


def index():
    t=perf_counter()
    manifest=read(P5C/"production.json")
    packs=[(a,b) for wave in manifest["waves"] for a,b in zip(wave["execution"]["A"]["files"],
                                                           wave["proof"]["A"]["files"],strict=True)]
    rows=[]
    statuses=Counter()
    with ThreadPoolExecutor(WORKERS) as pool:
        for a,b in pool.map(scan,packs):
            rows.extend(a)
            statuses.update(b)
    groups=defaultdict(list)
    for case in rows:
        groups[(case["enc"],case["win"])].append(case)
    assert len({r["seed"] for r in rows})==3768
    assert sum(not x["win"] for x in rows)==788 and sum(statuses.values())==4096
    assert len(groups)==12
    selection=[]
    strata={}
    for (enc,win),data in sorted(groups.items()):
        strata[f"{enc}/{int(win)}"]=len(data)
        chosen=sorted(data,key=lambda x:digest(["ceiling0-pilot-v1",enc,win,x["id"]]))[:2]
        assert len(chosen)==2
        selection.extend(chosen)
    roster=RAW/"roster.json.gz"
    index_file=RAW/"historic-boss-index.json.gz"
    save(roster,selection)
    save(index_file,rows)
    receipt=dict(roots=len(rows),failures=788,wins=2980,boss_kinds=6,assigned=4096,statuses=statuses,strata=strata,
                 roster=pin(roster),index=pin(index_file),selection=[r["id"] for r in selection],
                 rule="two known JB wins and two known JB losses per encounter, hash-ordered before external results",
                 elapsed=perf_counter()-t)
    save(OUT/"source.json",receipt)
    print("5C physical Boss index",len(rows),dict(statuses),"pilot",len(selection),flush=True)


if __name__=="__main__":
    index()
