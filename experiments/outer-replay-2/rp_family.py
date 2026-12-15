"""An adaptive neighborhood of an actual loss with independent shuffle successes."""
from rp_follow import *
from rp_probe import fixed
from rp_next import terminal
from collections import Counter

PLACE=JOB/"family"
ID="1813446130-4"
SOURCE="family"


def freeze():
    s=next(t for t in read(JOB/"credit/selected.json")["settings"] if t["key"]==ID)
    r=old_record(s["ref"])
    w=r["world"]
    rows=[t for t in w["rows"] if t["step"]>=397 and t["ov"]["kind"]=="card"]
    assert [row["step"] for row in rows]==[397,420,432]
    options=[]
    for row in rows:
        a=row["action"]
        assert len(row["menu"])==4
        options.append([a]+[i for i in range(4) if i!=a])
    codes=sorted({(i,j,(i+j)%4) for i in range(4)for j in range(4)}|
        {v for v in product(range(4),repeat=3) if sum(x!=0 for x in v)==1})
    assert len(codes)==25
    variants=[]
    for i,code in enumerate(codes):
        picks=[options[j][c] for j,c in enumerate(code)]
        variants.append(dict(key=f"v{i:02}",code=list(code),picks=picks,
            actions=[row["menu"][pick] for row,pick in zip(rows,picks)]))
    print(put(PLACE/"plan.json",dict(created=now().isoformat(),source=s,identity=STOCK,
         options=[row["offers"]["cards"] for row in rows],variants=variants,code=sha(HERE/"rp_family.py"),
         rule="fixed physical prefix; final 3 Act3 card rewards; pairwise coverage plus all one-site changes",
         objective="every reached last gets 4 shuffle runs. Pick among new wins if any, else all other reached. "
          "Order by shuffle wins, shuffle mean progress, actual z then lower index. Independent 24 and 16+48.")),flush=True)


def choice(w,spec):
    data={}
    seen=Counter()
    for t in w["rows"]:
        if t["step"]<397:
            continue
        loc=t["ov_pre"]["floor"],t["ov"]["kind"]
        key=loc,seen[loc]
        seen[loc]+=1
        data[key]=t["menu"][t["action"]]
    counter=Counter()
    def decide(req):
        if req["step"]<397:
            return receipt(req,w["tape"][req["step"]],reason="ancestor")
        floor=req["public"]["floor"]
        d=req["decision"]
        loc=floor,d["kind"]
        key=loc,counter[loc]
        counter[loc]+=1
        goal=data.get(key)
        if d["kind"]=="card" and floor in (40,42,43):
            goal=spec["actions"][(40,42,43).index(floor)]
        actions=[c["id"] for c in d["candidates"] if c["action"]==goal]
        return receipt(req,actions[0] if len(actions)==1 else d["base"],
            reason="matched" if len(actions)==1 else "fallback",requested=goal)
    return decide


def produce(spec):
    home=PLACE/spec["key"]
    dst=home/"actual.json"
    if dst.exists():
        return pin(dst)
    source=read(PLACE/"plan.json")["source"]
    seed=source["seed"]
    original=old_record(source["ref"])
    w=original["world"]
    lab=rp_shuffle.worker()
    if spec["key"]=="v00":
        play=original
        ref=source["ref"]
    else:
        lab.who=STOCK
        play=lab.play(seed,choice(w,spec),w["tape"][:397])
        assert play["verified"] and play["status"] in ("Death","Victory")
        ref=put(home/"actual.json.gz",play)
    marks=terminal(play)
    replay=None
    if play["status"]=="Victory":
        win=fixed(lab,seed,play["world"])
        assert trace_state(win["world"])==trace_state(play["world"])
        replay=put(home/"cold.json.gz",win)
    cards=[dict(floor=q["ov_pre"]["floor"],cards=q["offers"]["cards"],chosen=q["menu"][q["action"]])
        for q in play["world"]["rows"] if q["step"]>=397 and q["ov"]["kind"]=="card"]
    if len(marks)==2:
        assert [x["chosen"] for x in cards]==spec["actions"]
    row=dict(**spec,ref=ref,seed=seed,cold=replay,marks=marks,trace=sig(play["world"]["tape"]),
             choices=cards,fallback=sum(q["reason"]=="fallback"for q in play["model_requests"]),
             status=play["status"],cost=0 if play is original else play["cpu_run"]+play["cpu_proof"])
    print(spec["key"],row["status"],len(marks),flush=True)
    return put(dst,row)


def nominate():
    cfg=read(PLACE/"plan.json")
    assert cfg["code"]==sha(HERE/"rp_family.py")
    with ProcessPoolExecutor(max_workers=2) as p:
        files=list(p.map(produce,cfg["variants"]))
        rows=[read(open_pin(ref)) for ref in files]
        targets=[t for t in rows if len(t["marks"])==2]
        links=sum(p.map(rp_shuffle.block_last,[("neighborhood",t,range(4)) for t in targets]),[])
    for t in targets:
        results=[read(JOB/"credit/neighborhood"/t["key"]/f"{i}.json") for i in range(4)]
        t.update(wins=sum(d["win"] for d in results),stable=sum(d["mark"]["z"] for d in results)/4)
    eligible=[t for t in targets if t["key"]!="v00"]
    top=max(eligible,key=lambda t:(t["status"]=="Victory",t["wins"],t["stable"],t["marks"][-1]["z"])) if eligible else None
    print(put(PLACE/"selected.json",dict(rows=rows,chosen=top["key"] if top else None,files=files,
         trials=links,plan=pin(PLACE/"plan.json"),time=now().isoformat())),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    if not (PLACE/"plan.json").exists():
        freeze()
    if not (PLACE/"selected.json").exists():
        nominate()
    d=read(PLACE/"selected.json")
    if d["chosen"]:
        name=d["chosen"]
        if not (JOB/"chain"/SOURCE/"plan.json").exists():
            create(SOURCE,[(name,next(t["ref"] for t in d["rows"] if t["key"]==name))],STOCK)
        follow(SOURCE)
