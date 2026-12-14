"""Offline verification of the compact OUTER-SEARCH-1 release. Python 3.10+, stdlib only."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
from math import comb,isclose
import gzip
import json
import sys

ROOT=Path(__file__).resolve().parent
DIR=ROOT/"results"
if not __debug__:
    raise RuntimeError("Do not disable assertions.")


def read(name):
    p=DIR/(name+".json")
    data=p.read_bytes() if p.exists() else gzip.decompress(p.with_suffix(".json.gz").read_bytes())
    return json.loads(data)


def exact(g,l):
    return min(1.,2*sum(comb(g+l,i) for i in range(min(g,l)+1))/(1<<(g+l)))


def verify_matrix(tag):
    x=read("comparisons/"+tag+"-pairs")
    y=read("comparisons/"+tag)
    first,n=read("locksheets/"+tag)["seeds"]
    assert x["seeds"]==list(range(first,first+n))
    mat=x['clear2']
    assert len(mat)==n
    for i,k in enumerate(x["labels"]):
        r=y["summary"][k]
        valid=[j for j,row in enumerate(mat) if row[i]!=-1]
        assert n==r["n"] and len(valid)==r["effective"]
        for metric,key in (("clear2","win"),("reach","reach"),("act1","act1")):
            assert sum(x[metric][j][i] for j in valid)==r[key]
        assert all(0<=mat[j][i]<=x["reach"][j][i]<=x["act1"][j][i]<=1 for j in valid)
        assert isclose(r["rate"],r["win"]/len(valid))
        assert isclose(r["boss_rate"],r["win"]/r["reach"])
    return x,y


def pair(label,mat,expected,left,right):
    rows=[(r[left],r[right]) for r in mat]
    good=[(x,y) for x,y in rows if min(x,y)>=0]
    g=good.count((1,0))
    l=good.count((0,1))
    n=len(good)
    assert [n,g,l,g-l,sum(x for x,y in good),sum(y for x,y in good)]==[
        expected[k] for k in ("n","gain","loss","net","left","right")]
    assert isclose((g-l)/n,expected["interval"][0],abs_tol=1e-12)
    assert isclose(exact(g,l),expected["exact_p"])
    for j in (0,1):
        bound=sum((a if a>=0 else j)-(b if b>=0 else 1-j) for a,b in rows)/len(rows)
        assert isclose(bound,expected["bounds"][j],abs_tol=1e-12)
    print(f"{label:<22} n={n:5}  +{g} -{l}  delta={100*(g-l)/n:+.3f} pp  p={exact(g,l):.6f}")


def first():
    x,y=verify_matrix("main")
    assert x["labels"]==["raw","first","later","all"]
    pair("first / 11 vs 00",x["clear2"],y["primary"],3,0)
    exposures={}
    for key in ("common","exposed"):
        subset=[(s,row) for s,row,h in zip(x["seeds"],x["clear2"],x["fork"],strict=True)
                if min(row)>=0 and (h or key=="common")]
        q=y[key]
        assert len(subset)==q["n"]
        assert list(map(sum,zip(*(r for s,r in subset))))==q["totals"]
        assert Counter("".join(map(str,r)) for _,r in subset)==q["outcomes"]
        interaction=sum(r[3]-r[1]-r[2]+r[0] for _,r in subset)/len(subset)
        assert isclose(interaction,q["intervals"]["interaction"][0],abs_tol=1e-12)
        if key=="exposed":
            exposures=dict(subset)
    events=read("comparisons/main-events")
    assert {r[0]:r[-1] for r in events}==exposures
    slices=read("comparisons/main-slices")
    for j in ("most","others","skip","swap","add","early","middle","late","act1","act2"):
        rows=[r[-1] for r in events if j in ("most" if r[3]=="PerfectedStrike" else "others",
                "skip" if r[3]=="-" else "add" if r[2]=="-" else "swap",
                "early" if r[1]<=7 else "middle" if r[1]<=15 else "late","act"+str(r[4]))]
        if rows:
            assert list(map(sum,zip(*rows)))==slices["groups"][j]["totals"]
    return x,exposures


def second(x):
    z,s=verify_matrix("end")
    assert not set(x["seeds"])&set(z["seeds"])
    assert z["labels"]==["raw","all","select"]
    for k,expected in s["contrasts"].items():
        left,right=map(z["labels"].index,k.split("-"))
        pair("second / "+k,z["clear2"],expected,left,right)
    for arm,name,(raw,all_,choice) in zip(z["choices"],z["committed"],z["clear2"],strict=True):
        if raw>=0 and choice>=0:
            assert arm==("-" if name is None else name)
            if arm in ("00","-"):
                assert raw==choice
            if arm in ("11","-") and all_>=0:
                assert all_==choice
    transport=read("comparisons/transfer")
    combined=[[a,d] for a,b,c,d in x["clear2"]]+[r[:2] for r in z["clear2"]]
    pair("pooled / 11 vs 00",combined,transport["combined"],1,0)
    focus=read("comparisons/focus-events")
    target=read("comparisons/focus")
    cross=dict(zip(x["seeds"]+z["seeds"],combined,strict=True))
    assert len(focus)==len(set(v[0] for v in focus))
    for seed,phase,region,act,f,_,_,outcomes,transition in focus:
        assert cross[seed]==outcomes[:2]
        assert region==("before" if f<16 else "boundary" if act==1 and f==16 else "after")
        if region=="boundary":
            assert transition[0][1]==16 and transition[2] is not None
    for k in ("before","boundary","after"):
        subset=[v[7] for v in focus if v[2]==k]
        y=target["groups"]["combined"][k]
        assert len(subset)==y["n"] and y["net"]==sum(r[1]-r[0] for r in subset)
    assert sum(r[7][1]-r[7][0] for r in focus)==transport['combined']['net']
    score=read("comparisons/rank")
    assert {s:v for s,_,v in score}=={s:y-x for s,(x,y,_),a in zip(z["seeds"],z["clear2"],z["choices"])
        if min(x,y)>=0 and a in ("00","10","01","11")}
    assert [v[1] for v in score]==sorted(v[1] for v in score)
    mid=len(score)//2
    for subset,key in zip((score[:mid],score[mid:]),transport["halves"]):
        assert len(subset)==key["n"] and sum(t[-1] for t in subset)==key["net"]
    if read("locksheets/control")["seeds"][1]:
        w,t=verify_matrix("control")
        assert not set(w["seeds"])&(set(x["seeds"])|set(z["seeds"]))
        assert w["labels"]==["all","table"]
        pair("control / all-table",w["clear2"],t["primary"],0,1)


def learning(exposures):
    dev=read("archive/development")
    base={s:v for s,v,_ in dev["dev-raw"]}
    chosen=read("stages/chosen")
    order=[]
    for row in chosen["order"]:
        d={s:(v,k) for s,v,k in dev[row["label"]]}
        values=[d[s] for s in chosen["seeds"]]
        net=sum(d[s][0]-base[s] for s in chosen["seeds"])
        assert net==row["net"] and sum(k for y,k in values)==row["overrides"]
        assert row["changes"]==sum(k>0 for y,k in values)
        if row["changes"]>=.2*len(values):
            order.append((-net,row["overrides"],row["label"]))
    assert min(order)[-1]==chosen["winner"]
    result=read("branch/ranking")
    raw=read("branch/oof")
    assert dict(zip(raw["seeds"],raw["outcomes"],strict=True))==exposures
    assert len(result["results"])==len(raw["votes"])==36
    rank=[]
    for r in result["results"]:
        vote=raw["votes"][r["name"]]
        d=[y[k]-y[0] for y,k in zip(raw["outcomes"],vote,strict=True)]
        assert r["net"]==sum(d) and r["gain"]==d.count(1) and r["loss"]==d.count(-1)
        if max(vote.count(0),vote.count(3))<=.85*len(vote):
            rank.append((-sum(d),len(vote)-vote.count(0),r["name"]))
    assert min(rank)[-1]==result["winner"]==read("branch/policy")["name"]
    model=gzip.decompress((DIR/"branch/policy.json.gz").read_bytes())
    assert sha256(model).hexdigest()==read("locksheets/end")["model"]["sha256"]
    m=read("control/calibration")
    a,b=m["goal"]
    assert min(m["grid"],key=lambda t:(abs(t[1]-a),abs(t[2]-b),abs(t[0]-60),t[0]))==m["best"]


def evidence():
    assert read("closed")["state"]=="closed-research-only"
    manifest=read("manifest")
    for name,digest in manifest.items():
        assert sha256((DIR/name).read_bytes()).hexdigest()==digest,name
    for k,v in read("locksheets/end")["sources"].items():
        assert sha256((ROOT/(k+".py")).read_bytes()).hexdigest()==v,k
    for name in ("storage","slices","transfer","ablation"):
        key="control" if name=="ablation" else name
        assert sha256((ROOT/(name+".md")).read_bytes()).hexdigest()==read(key)["note"]
    for name,key,field in (("contract","start","contract"),("relearn","relearn","note")):
        doc=ROOT.parents[1]/"docs"/("outer-search-1-"+name+".md")
        assert sha256(doc.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==read(key)[field]
    inv=read("archive/inventory")
    stats=Counter()
    for k,p in inv["panels"].items():
        stats.update(p["counts"])
        assert p["counts"]["physical"]==sum(p["status"].values())
        assert p["counts"]["physical"]==p["counts"]["effective"]+len(p["unresolved"])
    assert stats==inv["counts"]
    res=read("archive/resources")
    assert res["samples"]==res["ac"] and res["min_bytes"]>100_000_000_000
    assert all(r["after"]==0 and not r["forced"] and not r["timed_out"] for r in res["rows"])
    assert sum(bool(r["exit"]) for r in res["rows"])==res["failed"]
    assert isclose(sum(r["cpu"] for r in res["rows"]),res["cpu_s"])
    assert stats["full"]+stats["quarantine_attempts"]//2==stats["physical"]
    print("physical",stats["physical"],"FULL",stats["full"],"resolved",stats["effective"])


def external(root):
    # root is the external sts2-assets directory. Never import or run a worker.
    def check(ref):
        data=(root/ref["path"]).read_bytes()
        assert len(data)==ref["bytes"] and sha256(data).hexdigest()==ref["sha256"],ref["path"]
        return data
    for ref in read("archive/assets"):
        check(ref)
    for job in read("archive/resources")["rows"]:
        check(job["record"])
        check(job["log"])
    for name,r in read("archive/inventory")["panels"].items():
        audit=json.loads(gzip.decompress(check(r["audit"])))
        receipts=json.loads(gzip.decompress(check(r["receipts"])))
        folder=(root/audit["plan"]["path"]).parent
        for (seed,digest,body),row in zip(receipts,audit["rows"],strict=True):
            assert seed==row["seed"] and body==row["fingerprint"]
            blob=(folder/f"{seed}.receipt.json").read_bytes()
            assert sha256(blob).hexdigest()==digest
            ref=json.loads(blob)["file"]
            assert ref["sha256"]==body
            check(ref)
    print("External SHA-256 checks passed.")


if __name__=="__main__":
    evidence()
    x,exposures=first()
    learning(exposures)
    second(x)
    if len(sys.argv)>1:
        external(Path(sys.argv[1]))
    print("OK")
