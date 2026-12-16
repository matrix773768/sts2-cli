"""Archive census, not selection. Only budget-eligible H parents, no confirmation outcomes."""
from domain5 import *
from rp_features3 import digest,structure,public
from rp_select3 import blind
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip,traceback

POOL=JOB/"population"
CONTROL={1813772708,1813446130,2041022406,1920416960,1921423620}
CASE=1926197246
BOSS=("AEONGLASS_BOSS","QUEEN_BOSS","TEST_SUBJECT_BOSS")


def put5(path,obj):
    check()
    path.parent.mkdir(parents=True,exist_ok=True)
    assert not path.exists()
    tmp=path.with_suffix("."+str(time.time_ns())+".stage")
    blob=orjson.dumps(obj,option=orjson.OPT_SORT_KEYS)
    with tmp.open("xb") as f:
        f.write(gzip.compress(blob,compresslevel=2,mtime=0) if path.suffix==".gz" else blob)
        f.flush()
        os.fsync(f.fileno())
    tmp.rename(path)
    return pin(path)


def eligibility(seed):
    return "control" if seed in CONTROL else "known" if seed==CASE else "archive"


def make(x):
    generation,seed,source,attempts,cap=x
    home=POOL/f"{seed}.json.gz"
    assert eligibility(seed)!="control"
    if home.exists():
        return pin(home)
    missing=Counter()
    table=[]
    for v in attempts:
        if not v["inside"]:
            missing["over_budget"]+=1
            continue
        if v["status"] not in ("Death","Victory"):
            missing["technical"]+=1
            continue
        if not v.get("marks"):
            missing["no_first"]+=1
            continue
        assert v["arm"]=="H" and v["seed"]==seed and v["cpu"]<=cap
        t={k:v[k] for k in ("arm","index","file","seed","status","cpu","marks","lineage","origin","back","floor")}
        if generation==2:
            raw=read(open_pin(v["file"]))
            r=raw.get("record",raw)
            assert r["verified"] and r["identity"]=="O96-SF8" and r["seed"]==seed
            w=r["world"]
            pos=t["marks"][0]["step"]-1
            row=next(q for q in w["rows"] if q["step"]==pos)
            assert row["ov_pre"]["phase"]=="MapChoice" and row["menu"][row["action"]].startswith("Move {")
            a=public(row["ov_pre"],w["rows"],pos)
            t.update(cut=pos,public=a,state=sig(row["ov_pre"]),mechanism=structure(a),
                     entrance=sig([row["ov_pre"],row["rp_rng"]]),full_features=digest(a))
        else:
            t.update({k:v[k] for k in ("cut","public","state","mechanism","entrance","full_features")})
            assert t["full_features"]==digest(t["public"]) and t["mechanism"]==structure(t["public"])
        assert t["marks"][0]["boss"]==3 and t["marks"][0]["enemy"] in BOSS
        t.update(key=f'H-{seed}-{v["index"]:05d}',enemy=t["marks"][0]["enemy"])
        table.append(t)
    assert len(table)+sum(missing.values())==len(attempts)
    assert len({t["enemy"] for t in table})<=1
    groups=len({t["mechanism"] for t in table})
    sets=[r for r in table if len(r["marks"])>1]
    info=dict(seed=seed,rp=generation,role=eligibility(seed),cap=cap,source=source,attempts=len(attempts),
              missing=missing,entrances=len(table),mechanisms=groups,duplicates=len(table)-groups,
              bottles=sum(bool(t["public"]["potions"]) for t in table),
              first=(table[0]["enemy"] if table else None),second=(sets[0]["marks"][1]["enemy"] if sets else None),
              late=len(sets),tail=sum(t["public"]["tail"] for t in table))
    assert len({v["marks"][1]["enemy"] for v in sets})<=1
    h=blind(table,cap) if table else []
    print(generation,seed,len(table),groups,len(sets),info["bottles"],len(h),flush=True)
    return put5(home,dict(meta=info,rows=table,blind=h))


def tasks():
    for i,repo in ((4,FOUR),(3,THREE)):
        for p in sorted((repo/"results/main/owners").glob("H-*.json.gz")):
            seed=int(p.name.split(".")[0].split("-")[1])
            if seed in CONTROL:
                continue
            obj=old("main/owners/"+p.name,repo)
            yield (i,seed,sha(p),obj["rows"],obj["meta"]["cap"])
    for part in old("paired/groups.json.gz",TWO):
        if part["arm"]=="H" and part["seed"] not in CONTROL:
            yield (2,part["seed"],part["source"]["sha256"],part["rows"],1440)


def owners(valid=True):
    book=read(POOL/"index.json")
    return [read(open_pin(t)) for t,m in zip(book["parts"],book["meta"],strict=True)
           if not valid or (m["role"]=="archive" and m["mechanisms"]>0)]


if __name__=="__main__":
    gate(1500000000)
    assert not (POOL/"index.json").exists()
    with ProcessPoolExecutor(max_workers=int(sys.argv[1])) as pool:
        parts=list(pool.map(make,tasks()))
    meta=[read(open_pin(t))["meta"] for t in parts]
    assert len(set(m["seed"] for m in meta))==len(meta)
    assert Counter(m["rp"] for m in meta)=={2:10,3:12,4:7}
    print(put5(POOL/"index.json",dict(parts=parts,meta=meta,controls=sorted(CONTROL),
            populations="RP2/3/4 H only, exclude engineering and separate RP2 prior winner",created=now().isoformat())))
