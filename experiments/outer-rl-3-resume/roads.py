"""Describe first changed routes and net transitions, with the original game as comparator."""
from resume_job import *
from collections import Counter,defaultdict
import orjson,gzip
from concurrent.futures import ThreadPoolExecutor
from audit3 import compare
from time import sleep


def first(ref):
    data=(ASSET/ref["path"]).read_bytes()
    assert sha256(data).hexdigest()==ref["sha256"]
    w,=orjson.loads(gzip.decompress(data))["worlds"]
    if not w["resolved"]:
        return []
    events=[]
    for m,d in zip(w["menus"],w["decisions"],strict=True):
        if d["choice"]==d["base"]:
            continue
        assert d["choice"]==w["tape"][m["step"]]
        k=d["kind"]
        if k!="route":
            events.append([m["step"],d["act"],k,k,None])
            continue
        room={o["id"]:m["nodes"][o["node"]][1] for o in m["decision"]["candidates"]}
        s=m["public"]
        events.append([m["step"],d["act"],room[d["base"]],room[d["choice"]],round(s["hp"]/s["max"],4)])
    return events


def analysis(name):
    base=name.split("-")[0]+"-legacy"
    for tag in (base,name):
        while not (JOB/f"analysis/{tag}.json.gz").exists():
            active()
            sleep(15)
    a,b=[read(JOB/f"analysis/{tag}.json.gz") for tag in (base,name)]
    comp=compare(a,b)
    all_changes=Counter()
    first_changes=defaultdict(Counter)
    folder=JOB/"panels"/name
    refs=[read(folder/f"{s}.receipt.json")["file"] for s,_ in b["rows"]]
    with ThreadPoolExecutor(3) as pool:
        for (s,x),(t,y),events in zip(a["rows"],b["rows"],pool.map(first,refs),strict=True):
            assert s==t
            if x is None or y is None:
                continue
            if not events:
                assert x[:3]==y[:3]
                continue
            for step,act,old,new,h in events:
                all_changes[f"{act}/{old}->{new}"]+=1
            step,act,old,new,h=events[0]
            for label in ("all",f"act{act}",old+"->"+new,f"{act}/{old}->{new}"):
                r=first_changes[label]
                r["n"]+=1
                r["gained"]+=int(y[2]>x[2])
                r["lost"]+=int(x[2]>y[2])
                for i,k in enumerate(("act1","reach2","win")):
                    r[k]+=y[i]-x[i]
    report=dict(all=dict(all_changes),first={k:dict(v) for k,v in first_changes.items()},comparison=comp)
    fixed(JOB/f"roads/{name}.json",report)
    print(name,round(comp["exact"],5),dict(first_changes["all"]),flush=True)
    print([(k,v["n"],v["win"]) for k,v in sorted(first_changes.items(),key=lambda t:-t[1]["n"]) if "/" not in k][:10],flush=True)


if __name__=="__main__":
    for n in sys.argv[1:]:
        analysis(n)
