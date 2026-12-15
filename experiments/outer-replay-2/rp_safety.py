"""SF8 regression. Originals are replayed from physical combat entry, never from a final score."""
from rp_labs import *
from rp_worlds import partitions,identity as canonical
from hashlib import sha256 as digest
from statistics import fmean


def panel(name,n):
    return [canonical(1920000000+int.from_bytes(digest(
        f"rp2/{HEAD}/{name}/{k}".encode()).digest(),"big")%9500000) for k in range(n)]


def unique(rows):
    prev=sum(partitions().values(),[])+read(OLD/"roster.json")["pool"]
    for k in ("seed","canon","master","low32"):
        assert len({t[k] for t in prev+rows})==len(prev)+len(rows)


def schedule():
    h=JOB/"regression"
    check()
    verify_backend()
    old=read(ONE/"results/diagnostics/overrun.json.gz")["data"]
    tests=[]
    for x in old:
        rec=old_record(x["source"])
        assert rec["verified"] and rec["status"]=="Truncated"
        tests.append(dict(seed=x["seed"],case="stall",ref=x["source"],start=rec["world"]["ov_fights"][-1]["step"],enemy=x["enemy"]))
    data=read(ONE/"results/search/groups.json.gz")
    table={(d["arm"],d["seed"],d["index"]):d for g in data for d in g["rows"] if d["inside"]}
    freq=read(ONE/"results/diagnostics/followup.json.gz")["frequency"]["data"]["rows"]
    seen=set()
    for d in sorted(freq,key=lambda d:-d["counts"].get("over",0)):
        if not d["counts"].get("over") or d["enemy"] in seen:
            continue
        seen.add(d["enemy"])
        ref=table[d["arm"],d["seed"],d["index"]]["file"]
        rec=old_record(ref)
        f=next(t for t in rec["world"]["settled"] if t["entry_step"]<=d["first"][0]<=t["actions"][-1][0])
        assert rec["verified"] and f["enc"]==d["enemy"]
        tests.append(dict(seed=d["seed"],case="inversion",ref=ref,start=f["entry_step"],enemy=d["enemy"]))
        if len(seen)==10:
            break
    # Choose the longest per distinct ancestral world and growth type.
    best={}
    exposure=Counter()
    for d in table.values():
        if not any(c[0] in ("Feed","HandOfGreed") for m in d.get("marks",[]) for c in m["cards"]):
            continue
        if exposure[d["seed"]]>=12:
            continue
        exposure[d["seed"]]+=1
        w=old_record(d["file"])["world"]
        for meta,f in zip(w["ov_fights"],w["settled"]):
            for i,card in enumerate(("Feed","HandOfGreed")):
                if f["after"][i]<=f["before"][i] or not f["win"]:
                    continue
                if not any(c["kind"]==card for c in meta["entry"]["deck"]):
                    continue
                key=(d["seed"],card)
                n=len(f["actions"])
                if key not in best or best[key]["n"]<n:
                    best[key]=dict(case="growth",seed=d["seed"],ref=d["file"],start=f["entry_step"],enemy=f["enc"],card=card,n=n)
    tests.extend(best.values())
    pool=panel("SF8-independent",24)
    unique(pool)
    for t in pool:
        tests.append(dict(seed=t["seed"],case="natural"))
    print(len(tests),[(k,v["n"],v["enemy"]) for k,v in best.items()],flush=True)
    print(put(h/"schedule.json",dict(cases=tests,pool=pool,time=now().isoformat(),old=pin(OLD/"closed.json"),
        rules="both identities, historical entry prefix or new natural; any truncated or changed regression to review")))


def observe(r,ref):
    w=r["world"]
    o=r["prefix"]
    fights=[]
    for f,meta in zip(w["settled"],w["ov_fights"]):
        if f["entry_step"]<o:
            continue
        calls=[q for q in w["search_log"] if f["entry_step"]<=q["step"]<=f["actions"][-1][0]]
        fights.append(dict(enc=f["enc"],tier=f["room"],boss=f["boss"],entry=f["entry"],hp=f["hp"],
              loss=f["entry"]-f["hp"],won=f["win"],before=f["before"],after=f["after"],used=f["potions"],
              rounds=max([q.get("turn",0) for q in calls] or [0]),n=len(f["actions"]),steps=sum(q["stats"]["steps"] for q in calls),
              play=sig(f["actions"]),first=f["actions"][:2],last=f["actions"][-2:],start=f["entry_step"]))
    return dict(seed=r["seed"],who=r["identity"],ref=ref,code=r["status"],recovery=r["finish_guard"],
             steps=w["steps"]-o,trace=sig(w["tape"]),cpu=r["cpu_run"]+r["cpu_proof"],wall=r["total_s"],
             moves=sum(q["stats"]["steps"] for q in w["search_log"]),end=w["ov_end"]["hp"],fights=fights,
             after=w["ov_end"]["max"],last=w["tape"][-3:])


def suite(args):
    tag,indices=args
    h=JOB/"regression"
    folder=h/tag
    tests=read(h/"schedule.json")["cases"]
    lab=Lab2(folder/"workers"/str(os.getpid()))
    rows=[]
    try:
        for i in indices:
            t=tests[i]
            check()
            if (folder/f"{i}.json").exists():
                rows.append(pin(folder/f"{i}.json"))
                continue
            ref=t.get("ref")
            w=old_record(ref)["world"] if ref else None
            start=t.get("start",0)
            prefix=w["tape"][:start] if w else []
            pair=[]
            for identity in (STOCK,FIX):
                lab.who=identity
                r=lab.play(t["seed"],prefix_choice(w,start) if ref else None,prefix)
                assert r["verified"]
                if ref and identity==STOCK:
                    end=next((f["actions"][-1][0]+1 for f in w["settled"] if f["entry_step"]==start),len(w["tape"]))
                    assert r["world"]["tape"][:end]==w["tape"][:end],(t,end)
                raw=put(folder/f"{i}-{identity}.json.gz",r)
                pair.append(observe(r,raw))
            print(i,t["case"],[(a["code"],a["steps"],len(a["recovery"])) for a in pair],flush=True)
            rows.append(put(folder/f"{i}.json",dict(i=i,case=t,pair=pair)))
        return rows
    finally:
        lab.close()


if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="plan":
        schedule()
    else:
        verify_backend()
        h=JOB/"regression"
        plan=read(h/"schedule.json")
        n=int(sys.argv[2])
        todo=[i for i,t in enumerate(plan["cases"]) if len(sys.argv)==3 or t["case"] in sys.argv[3:]]
        batches=[(mode,todo[i::n]) for i in range(n)]
        with ProcessPoolExecutor(max_workers=n) as pool:
            rows=sum(pool.map(suite,batches),[])
        print(put(h/mode/"done.json",dict(schedule=pin(h/"schedule.json"),rows=rows)))
