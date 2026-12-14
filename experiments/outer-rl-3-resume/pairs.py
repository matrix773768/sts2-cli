"""Single-action counterfactuals with verified, identical prefixes. No outcome imputation."""
from resume_job import *
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import gzip,orjson
from signals import encode

PAST=[f"wave{g}-{b}" for g in (1,2) for b in range(4)]
LABELS=["win","reach2","act1","progress","reach1"]


def outcomes(w):
    m=w["metrics"]
    assert w["resolved"] and w["full"] and int(w["status"]=="Boss2Clear")==m["clear2"]
    assert w["status"] in ("Death","Boss2Clear")
    return [m["clear2"],m.get("reach2",0),m["clear1"],w["ledger"]["F"]*.5,m.get("reach1",0)]


def extract(ref):
    path=ASSET/ref["path"]
    data=path.read_bytes()
    assert len(data)==ref["bytes"] and sha256(data).hexdigest()==ref["sha256"]
    r=orjson.loads(gzip.decompress(data))
    original,*others=r["worlds"]
    seed=r["seed"]
    assert path.name==f"{seed}.json.gz" and original["intervention"] is None
    counts=Counter()
    status=Counter()
    rows=[]
    for w in r["worlds"]:
        assert w["seed"]==seed
        status[w["status"]]+=1
        if w["full"]:
            counts["full"]+=1
            p=w["verified"]
            for k in ("b","c"):
                n=sum(len(t[2]) for t in p["tapes"][k+"_receipts"])
                assert n==p["counts"].get(k+"_passed",0)
                counts[k]+=n
            if "rejected" not in p:
                assert r["spec"]["name"] in PAST
                counts["legacy_proof_schema"]+=1
            else:
                counts["rejected"]+=len(p["rejected"])
        else:
            assert not w["resolved"] and open_pin(w["quarantine"])
        counts["effective"]+=w["resolved"]
    for w in others:
        if not original["resolved"] or not w["resolved"]:
            counts["unresolved_pairs"]+=1
            continue
        f=w["intervention"]
        t=f["step"]
        assert w["tape"][:t]==original["tape"][:t] and w["tape"][t]==f["action"]!=f["original"]==original["tape"][t]
        m=r["inputs"][str(t)]
        assert sha256(orjson.dumps(m,option=orjson.OPT_SORT_KEYS)).hexdigest()==f["root"]
        d=m["decision"]
        ids=[o["id"] for o in d["candidates"]]
        assert ids==[i for i in range(len(m["legal"])) if i!=m["mask"]]
        assert all(o["action"]==m["legal"][o["id"]] for o in d["candidates"])
        assert f["kind"]==d["kind"] and m["public"]["act"]==f["act"]
        pair=encode(m)
        if pair is None:
            counts["unsupported"]+=1
            continue
        ctx,items=pair
        rows.append([seed,t,d["kind"],ctx,items,ids.index(f["original"]),ids.index(f["action"]),
                     outcomes(original),outcomes(w),ids.index(d["base"])])
    return seed,r["spec"],status,counts,rows


def harvest(name,old=None):
    src=base.PREV if old else JOB
    folder=src/"panels"/name
    result=read(folder/"result.json")
    plan=read(open_pin(result["plan"]))
    assert len(plan["seeds"])==result["families"] and plan["spec"]["name"]==name
    target=JOB/f"pairs/{name}.json.gz"
    report=JOB/f"pairs/{name}.meta.json"
    if report.exists():
        data=read(report)
        assert data["plan"]==result["plan"] and open_pin(data["file"])==target
        return data
    active()
    refs=[]
    for s in plan["seeds"]:
        if old:
            ref=old[(folder/f"{s}.json.gz").relative_to(ASSET).as_posix()]
        else:
            rec=read(folder/f"{s}.receipt.json")
            assert rec["spec"]==plan["spec"] and rec["seed"]==s
            ref=rec["file"]
        refs.append(ref)
    status,counts,rows=Counter(),Counter(),[]
    with ThreadPoolExecutor(2) as pool:
        for s,(seed,spec,st,c,x) in zip(plan["seeds"],pool.map(extract,refs),strict=True):
            assert seed==s and spec==plan["spec"]
            counts.update(c)
            status.update(st)
            rows.extend(x)
    assert status==result["status"] and all(counts[k]==result[k] for k in ("full","effective"))
    save(target,rows)
    meta=dict(name=name,file=pin(target),plan=result["plan"],status=status,counts=counts,
              rows=Counter(x[2] for x in rows),sha256=sha256(orjson.dumps([r["sha256"] for r in refs])).hexdigest())
    save(report,meta)
    print(name,dict(meta["rows"]),flush=True)
    return meta


if __name__=="__main__":
    if len(sys.argv)>1:
        for name in sys.argv[1:]:
            harvest(name)
    else:
        path=ONE/"external-index.json.gz"
        assert sha256(path.read_bytes()).hexdigest()==read(ONE/"archive.json")["index_sha256"]
        old={r["path"]:r for r in read(path)}
        for n in PAST:
            harvest(n,old)
