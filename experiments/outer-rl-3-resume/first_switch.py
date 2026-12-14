"""Verify that the first divergence is the intended intervention on an identical menu."""
from resume_job import *
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import orjson,gzip
from audit3 import compare
from time import sleep

PAIRS={"resolve":"bare","fill":"legacy","masked":"legacy","reorder":"legacy",
       "road10":"legacy","early10":"legacy","late10":"legacy","first":"legacy"}


def extract(params):
    seed,arm,ref1,ref2=params
    def world(ref):
        raw=(ASSET/ref["path"]).read_bytes()
        assert sha256(raw).hexdigest()==ref["sha256"]
        w,=orjson.loads(gzip.decompress(raw))["worlds"]
        assert w["seed"]==seed
        return w
    left,right=world(ref1),world(ref2)
    if not left["resolved"] or not right["resolved"]:
        return None
    diff=next((t for t,(x,y) in enumerate(zip(left["tape"],right["tape"])) if x!=y),None)
    if diff is None:
        assert left["tape"]==right["tape"] and left["status"]==right["status"]
        assert left["metrics"]==right["metrics"]
        return "identical"
    m,=[z for z in left["menus"] if z["step"]==diff]
    q,=[z for z in right["menus"] if z["step"]==diff]
    assert m==q
    x,y=left["tape"][diff],right["tape"][diff]
    k=m["decision"]["kind"]
    b=m["decision"]["base"]
    if arm=="resolve":
        assert k=="rest" and y==b
        d,=[z for z in left["decisions"] if z["step"]==diff]
        ids=[o["id"] for o in m["decision"]["candidates"]]
        assert d["probs"][ids.index(x)]==d["probs"][ids.index(y)]
    if arm in ("fill","first"):
        assert k=="card" and x==b and "None" in m["legal"][b] and "None" not in m["legal"][y]
        if arm=="first":
            assert y==next(o["id"] for o in m["decision"]["candidates"] if "None" not in o["action"])
    if arm=="reorder":
        assert k=="card" and x==b and "None" not in m["legal"][b]
    if arm=="road10":
        assert k=="route"
    if arm in ("late10","early10"):
        assert m["public"]["act"]==(1 if arm=="early10" else 2)
    return [str(m["public"]["act"])+"/"+k,diff,x,y,int(m["public"]["hp"]==m["public"]["max"]),
            left["metrics"]["clear2"],right["metrics"]["clear2"]]


def run(arm,ref):
    first,second=["check-"+label for label in (ref,arm)]
    folders=[JOB/"panels"/n for n in (first,second)]
    for n in (first,second):
        while not (JOB/f"analysis/{n}.json.gz").exists():
            active()
            sleep(45)
    a,b=[read(JOB/f"analysis/{n}.json.gz") for n in (first,second)]
    comp=compare(a,b)
    seeds=[t for t,_ in a["rows"]]
    records=[(s,arm,*[read(p/f"{s}.receipt.json")["file"] for p in folders]) for s in seeds]
    first_diff=[]
    counts=Counter()
    with ThreadPoolExecutor(3) as pool:
        for s,r in zip(seeds,pool.map(extract,records),strict=True):
            if r is None or r=="identical":
                counts[r or "unresolved"]+=1
            else:
                counts[r[0]]+=1
                first_diff.append([s,*r])
    assert comp["pairs"]==len(first_diff)+counts["identical"]
    assert comp["win"]["lost"]==sum(r[-2]>r[-1] for r in first_diff)
    assert comp["win"]["gained"]==sum(r[-2]<r[-1] for r in first_diff)
    if arm=="masked":
        assert len(first_diff)==read(JOB/"response.json")["overall"]["0.3"]
    fixed(JOB/f"switches/{arm}.json",dict(comparison=comp,counts=dict(counts),rows=first_diff))
    print(arm,counts,comp["win"],flush=True)


if __name__=="__main__":
    for arm in sys.argv[1:] or ("masked","resolve","fill"):
        run(arm,PAIRS[arm])
