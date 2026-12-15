"""Read back each raw publication. Preserve indices, FULL counts, failures and exact hash chains."""
from domain3 import *
from rp_chain import stream,read,pin,put,point
from rp_counts import accounted
from rp_features3 import metrics,structure,digest,encode
from collections import Counter,defaultdict
import gzip
import orjson
from hashlib import sha256


def load(ref):
    path=ASSET/ref["path"]
    payload=path.read_bytes()
    assert len(payload)==ref["bytes"] and sha256(payload).hexdigest()==ref["sha256"],path
    return orjson.loads(gzip.decompress(payload) if path.suffix==".gz" else payload)


def audit(t,totals,chain=False):
    data=load(t["ref" if chain else "file"])
    assert data["identity"]=="O96-SF8" and data["seed"]==t["seed"]
    expected=("Victory" if t["win"] else "Death") if chain else t["status"]
    assert data["status"]==expected
    if not data["verified"]:
        assert not chain and expected in ("NativeCRejected","ProjectionRejected")
        assert len(data["attempts"])==2 and not t.get("marks")
        totals["unresolved"]+=1
        return
    totals["verified"]+=1
    w=data["world"]
    assert sig(w["tape"])==t["trace"]
    q=data["search"]
    accounted(q,data)
    totals["steps"]+=w["steps"]
    totals["prefix"]+=data["prefix"]
    totals["fights"]+=len(w["settled"])
    totals["proof_cpu"]+=data["cpu_proof"]
    totals["run_cpu"]+=data["cpu_run"]
    for k in "bc":
        for key in ("_samples","_verified","_transitions"):
            assert q.get(k+key,0)==t["profile" if chain else "bc"].get(k+key,0)
            totals[k+key]+=q.get(k+key,0)
    if chain:
        engine,actor=stream(t["tag"],t["seed"],t["index"])
        assert t["actor"]==actor==data["policy_seed"] and t["key"]==str(engine)
        assert data["draw"]==[t["seed"],point(w)["ov_pre"]["floor"],engine]
        assert sig(point(w)["ov_pre"])==t["before"] and w["rr_entries"][0][0]==t["cut"]+1
        assert not data["result"]["invalid"] and t["who"]==data["identity"]
        totals["contests"]+=len(t["bouts"])
    else:
        assert not data.get("draw")
        if t.get("marks"):
            row=point(w)
            pos=row["step"]
            assert sig(row["ov_pre"])==t["state"] and pos==t["cut"]
            assert sig([t["seed"],data["identity"],w["tape"][:pos],row["rp_rng"],row["ov_pre"],row["menu"]])==t["entrance"]
            x=encode(w,t["marks"])
            assert digest(x)==t["full_features"] and structure(x)==t["mechanism"] and digest(t["public"])==digest(x)


def owner(tag,arm,seed):
    h=JOB/"study"/tag/arm/str(seed)
    path=JOB/"audit"/tag/(arm+"-"+str(seed)+".json.gz")
    if path.exists():
        return pin(path)
    cap=read(h.parents[1]/"plan.json")["cap"]
    source=pin(h/"complete.json")
    meta=load(source)
    assert meta["seed"]==seed and meta["method"]==arm and meta["cap"]==cap
    raw,cond=Counter(),Counter()
    rows=[]
    old=0
    seen=defaultdict(list)
    for i,p in enumerate(meta["receipts"]):
        if i%25==0:
            check()
        d=load(p)
        assert d["index"]==i and d["arm"]==arm and d["seed"]==seed
        assert old<=d["cpu"]<=d["end"] and d["inside"]==(d["cpu"]<=cap)
        assert d["origin"] is None or 0<=d["origin"]<i
        assert d["tree"]==d["cpu"]-old
        audit(d,raw)
        old=d["end"]
        rows.append(d)
        if arm=="R" and i:
            f=d["feedback"]
            assert f["known"]==len(seen)
            if "owner" in f:
                k=f["owner"]
                assert k==d["origin"] and k<i and f["conditional_keys"]==[v["index"] for v in seen[k]]
                assert f["feedback"]==metrics(seen[k])
            assert f["changed_parent"]==(d["origin"]!=f["masked"]["origin"])
            assert f["changed"]==(f["changed_parent"] or d["selected"]["id"]!=f["masked"]["id"])
        q=d["assay"]
        if q:
            assert arm=="R" and d["inside"]
            j=q["owner"]
            assert j<=i and q["before"]==metrics(seen[j])
            for t in q["rows"]:
                assert t["origin"]==rows[j]["file"] and t["before"]==rows[j]["state"]
                assert t["tag"]=="rp3-search-"+tag and t["index"]<1024
                audit(t,cond,True)
                seen[j].append(t)
            assert q["after"]==metrics(seen[j])
    assert [d["index"] for d in rows if d["status"]=="Victory"]==meta["stats"]["witness"]
    assert meta["spent"]>=old
    if arm=="R":
        assert len(seen)==meta["stats"]["measured"]
    return put(path,dict(source=source,meta=meta,proof=dict(tree=dict(raw),feedback=dict(cond)),rows=rows))


def stage(name):
    root=JOB/"chain"/name
    path=JOB/"audit"/"chain"/(name+".json")
    if path.exists():
        return pin(path)
    src=pin(root/"complete.json")
    info=load(src)
    report={}
    for ref in info["folds"]:
        totals=Counter()
        for table in load(ref).values():
            check()
            for item in table.values():
                rows=item["rows"]
                assert metrics(rows)==item["metrics"]
                assert len(rows)==len(item["refs"])
                for t,p in zip(rows,item["refs"],strict=True):
                    assert t==load(p)
                    audit(t,totals,True)
        report[Path(ref["path"]).name]=dict(totals)
    return put(path,dict(source=src,proof=report))


def run(mode,tag,part="all"):
    if mode=="study":
        cfg=read(JOB/"study"/tag/"plan.json")
        for i,d in enumerate(cfg["pool"]):
            if (part=="first" and i>=6) or (part=="second" and i<6):
                continue
            for arm in cfg["arms"][i]:
                print(owner(tag,arm,d["seed"])["path"],flush=True)
    elif mode=="chain":
        print(stage(tag),flush=True)
    else:
        raise ValueError(mode)


if __name__=="__main__":
    check()
    verify_backend()
    run(*sys.argv[1:])
