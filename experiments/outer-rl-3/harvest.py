"""Extract logged experiments, preserving probabilities and seed clusters across policies."""
from night import *
import gzip,orjson,math
from collections import Counter
from signals import encode
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from itertools import accumulate
from bisect import bisect_right

def history_names():
    return [key for key in sorted(read(TWO/"panels.json")) if key.startswith(("train-","sample-","rep0-","rep1-"))
        and not key.endswith("legacy")]

def examples(r):
    ms=r["metrics"]
    steps=[]
    assert r["full"] and r["resolved"] and r["reward"]["replayed"]
    for m,d in zip(r["menus"],r["decisions"],strict=True):
        if d["reason"]!="sample":
            continue
        k=d["kind"]
        ids=[o["id"] for o in m["decision"]["candidates"]]
        assert ids==[j for j in range(len(m["legal"])) if j!=m["mask"]]
        assert len(ids)==len(d["probs"]) and d["choice"]==ids[d["index"]]==r["tape"][m["step"]]
        assert abs(sum(d["probs"])-1)<1e-9 and min(d["probs"])>0
        assert abs(d["logp"]-math.log(d["probs"][d["index"]]))<1e-8
        assert min(len(ids)-1,bisect_right(list(accumulate(d["probs"])),d["uniform"]))==d["index"]
        assert m["step"]==d["step"] and m["decision"]["base"]==d["base"]
        if (pair:=encode(m)) is not None:
            steps.append([k,*pair,d["index"],ids.index(d["base"]),d["probs"],d["step"]])
    bosses={str(a):hp/state["max"] for a,hp,state in r["boss"]}
    return [r["seed"],[ms["clear1"],ms.get("reach2",0),ms["clear2"],r["ledger"]["R"][0],
            bosses.get("1",0.),bosses.get("2",0.),r["ending"][2]],steps]

def unpack(ref):
    path=ASSET/ref["path"]
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==ref["sha256"] and len(raw)==ref["bytes"]
    x=orjson.loads(gzip.decompress(raw))
    r,=x["worlds"]
    assert r["seed"]==x["seed"]==int(path.name.split(".")[0])
    return examples(r) if r["resolved"] else None

def harvest(name,external=None):
    active()
    src=(HISTORY if external else JOB)/"panels"/name
    target=JOB/"samples"/(name+".json.gz")
    report=target.with_suffix(".meta")
    if report.exists():
        open_pin(read(report)["pin"])
        return
    t=perf_counter()
    result=read(src/"result.json")
    plan=read(open_pin(result["plan"]))
    assert plan["spec"]["name"]==name
    refs=[external[(src/f"{seed}.json.gz").relative_to(ASSET).as_posix()] if external else
        read(src/f"{seed}.receipt.json")["file"] for seed in plan["seeds"]]
    with ThreadPoolExecutor(max_workers=2) as pool:
        data=[r for r in pool.map(unpack,refs) if r]
    assert len(data)==result["effective"]
    counts=Counter(s[0] for r in data for s in r[2])
    save(target,data)
    sec=perf_counter()-t
    save(report,dict(pin=pin(target),seconds=sec,source=pin(src/"result.json"),
         sha=sha256(orjson.dumps([r["sha256"] for r in refs])).hexdigest(),valid=len(data),events=counts))
    print(name,len(data),dict(counts),round(sec,2),flush=True)

if __name__=="__main__":
    if len(sys.argv)==1:
        index=TWO/"external-index.json.gz"
        assert sha256(index.read_bytes()).hexdigest()==read(TWO/"archive.json")["index_sha256"]
        refs={r["path"]:r for r in read(index)}
        for name in sorted(history_names(),key=lambda k:0 if k.startswith("train") else 1):
            harvest(name,refs)
    else:
        for name in sys.argv[1:]:
            harvest(name)
