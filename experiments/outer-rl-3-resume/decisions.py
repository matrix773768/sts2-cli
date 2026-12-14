"""Action-level readout, separating score ties from strict choices on natural games."""
from resume_job import *
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import gzip,orjson
from time import sleep


def count(ref):
    raw=(ASSET/ref["path"]).read_bytes()
    assert sha256(raw).hexdigest()==ref["sha256"]
    w,=orjson.loads(gzip.decompress(raw))["worlds"]
    if not w["resolved"]:
        return Counter()
    c=Counter(games=1)
    c.update({k:v for k,v in w["metrics"].items() if k in ("a1_ordinary","a2_ordinary","a1_elite","a2_elite","a1_camp","a2_camp","a1_event","a2_event","smith")})
    changed=False
    for i,m in enumerate(w["menus"]):
        d=m["decision"]
        k=d["kind"]
        a=w["tape"][m["step"]]
        b=d["base"]
        r=w["decisions"][i] if w["decisions"] else None
        if r:
            assert r["step"]==m["step"] and r["choice"]==a
        if a!=b:
            if not changed:
                c["first/"+k]+=1
                changed=True
            c["changed/"+k]+=1
            if r and r["reason"]=="greedy":
                ids=[o["id"] for o in d["candidates"]]
                if r["probs"][ids.index(a)]==r["probs"][ids.index(b)]:
                    c["tie/"+k]+=1
        if k=="rest" and len(m["legal"])==2:
            h=m["public"]["hp"]/m["public"]["max"]
            c["full" if h==1 else "injured"]+=1
            if h==1. and b==1 and a==0:
                c["lost_smith"]+=1
                if i+1<len(w["menus"]) and w["menus"][i+1]["decision"]["kind"]=="route":
                    c["lost_then_route"]+=1
            if h<1. and a==1:
                c["up_injured"]+=1
        if k=="card":
            c["all_card"]+=1
            ids=[o["id"] for o in d["candidates"]]
            full=ids==[j for j in range(len(m["legal"])) if j!=m["mask"]]
            if full and len(ids)>1 and all(o["projection"] for o in d["candidates"]):
                c["eligible_card"]+=1
                if "None" in m["legal"][a]:
                    c["eligible_skip"]+=1
                if b!=a:
                    c["switch_from_skip" if "None" in m["legal"][b] else "switch_from_take"]+=1
        if k=="smith" and m["legal"][a]=="ConfirmDeckSelection":
            c["confirm"]+=1
            if i+1<len(w["menus"]) and w["menus"][i+1]["decision"]["kind"]=="smith":
                c["confirm_then_smith"]+=1
    c["diverge"]=int(changed)
    return c


def details(name):
    p=JOB/f"panels/{name}"
    out=JOB/f"details/{name}.json"
    if out.exists():
        return read(out)
    plan=read(open_pin(read(p/"result.json")["plan"]))
    refs=[read(p/f"{seed}.receipt.json")["file"] for seed in plan["seeds"]]
    with ThreadPoolExecutor(3) as pool:
        c=Counter()
        for row in pool.map(count,refs):
            c.update(row)
    assert c["games"]==read(p/"result.json")["effective"]
    fixed(out,dict(c))
    print(name,c["games"],c["diverge"],c["lost_smith"],c["eligible_skip"],c["eligible_card"],flush=True)
    return c


if __name__=="__main__":
    for n in sys.argv[1:] or ["check-"+a[0] for a in CHECKS]:
        while not (JOB/f"panels/{n}/result.json").exists():
            active()
            sleep(45)
        details(n)
