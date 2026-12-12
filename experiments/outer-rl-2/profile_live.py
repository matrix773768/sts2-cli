"""Exploratory deployment of the two long-horizon card scorers on untouched seeds."""
from rl2_env import JOB,PREV,read,pin,open_pin,save,active,HERE
from profile_long import profile,design,ALPHA
from rl_policy import public_request,features
from time import perf_counter
import numpy as np
import torch
import sys

OUT=JOB/"deploy"


def expand(row,catalog):
    req=row["request"]
    s=req["public"]
    region=row["region"]
    pool=catalog[region]
    bosses=[row["pool"]["boss"]] if s["act"]==1 else pool["boss"]
    assert all(b in pool["boss"] for b in bosses)
    for b in bosses:
        yield dict(request=req,region=region,pool=dict(pool,boss=b))


def inputs(rows,catalog,model,vocab):
    many=[list(expand(r,catalog)) for r in rows]
    vector=iter(design([d for sub in many for d in sub],model,vocab))
    for subset in many:
        group=[next(vector) for _ in subset]
        yield group[0][0],np.mean([aug for _,aug in group],axis=0)


def train():
    start=perf_counter()
    active()
    torch.set_num_threads(1)
    model,vocab,ref=profile()
    panels=read(JOB/"profile/cells.json.gz")
    catalog={}
    for r in panels["train"]:
        region=r["region"]
        pool=r["pool"]
        if region not in catalog:
            catalog[region]=dict(pool,boss=[])
        assert all(sorted(catalog[region][k])==sorted(pool[k]) for k in ("weak","normal","elite"))
        if pool["boss"] not in catalog[region]["boss"]:
            catalog[region]["boss"].append(pool["boss"])
    assert len(catalog["HIVE"]["boss"])==3
    data=read(JOB/"long/data.json")
    seeds=set()
    x,y=[],[]
    for tag,source in data["sources"].items():
        if not tag.startswith("wave"):
            continue
        rows=read(open_pin(source["file"]))["rows"]
        for pos in range(0,len(rows),32):
            chunk=rows[pos:pos+32]
            for r,(base,aug) in zip(chunk,inputs(chunk,catalog,model,vocab),strict=True):
                seeds.add(r["seed"])
                width=base.shape[-1]
                original=r["outcomes"][0]
                for o in r["outcomes"][1:]:
                    x.append(aug[o["action"]]-aug[original["action"]])
                    y.append(o["y"][2]-original["y"][2])
    assert not seeds&set(range(4260100000,4260101024))
    for name,w in [("public",width),("augmented",len(x[0]))]:
        matrix=np.asarray(x,float)[:,:w]
        scale=np.sqrt(np.mean(matrix**2,axis=0)).clip(.05)
        z=np.clip(matrix/scale,-8,8)
        weight=np.linalg.solve(z.T@z+ALPHA*np.eye(w),z.T@y)
        save(JOB/f"models/live-{name}.json",dict(name=name,alpha_l2=ALPHA,catalog=catalog,
            profile=ref,weight=weight.tolist(),scale=scale.tolist()))
    save(OUT/"train.json",dict(rows=len(y),seeds=len(seeds),source=pin(JOB/"long/data.json"),time=perf_counter()-start,
        policies=[pin(JOB/f"models/live-{k}.json") for k in ["public","augmented"]]))


def score(raw,policy,unused):
    req=public_request(raw)
    d=req["decision"]
    base=d["base"]
    s=req["public"]
    options=d["candidates"]
    choice=base
    reason="fallback"
    margins=None
    if (d["kind"]=="card" and len(req["legal"])==4 and req["mask"] is None
            and [o["id"] for o in options]==list(range(4)) and "None" in req["legal"][3]
            and all(o["projection"] and req["legal"][i]==o["action"] for i,o in enumerate(options))
            and options[3]["projection"]["deck"]==s["deck"]
            and all(o["projection"]["deck"][:-1]==s["deck"] for o in options[:3])
            and all(o["projection"][k]==raw["public"][k] for k in
                ("hp","max","gold","relics","potions","belt","potion_slots") for o in options)):
        if policy["name"]=="public":
            state,actions,_=features(req)
            x=np.column_stack((np.tile(state.numpy(),(4,1)),actions.numpy()))
        else:
            region="HIVE" if s["act"]==2 else raw["public"]["region"]
            row=dict(request=req,region=region,pool=dict(boss=raw["public"].get("boss")))
            _,x=next(inputs([row],policy["catalog"],encoder,roster))
        margins=(np.clip((x-x[base])/policy["scale"],-8,8)@policy["weight"]).tolist()
        choice=int(np.argmax(margins)) if max(margins)>0 else base
        reason="scored"
    return choice,dict(step=req["step"],base=base,kind=d["kind"],choice=choice,act=s["act"],
                       scores=margins,reason=reason,seconds=0.)


def initialize(spec):
    global encoder,roster
    import rl2_rollout
    rl2_rollout.initialize(spec)
    rl2_rollout.matched=score
    if spec["model"] and read(open_pin(spec["model"]))["name"]=="augmented":
        encoder,roster,source=profile()
        assert source==read(open_pin(spec["model"]))["profile"]


def run(pilot):
    import cohort
    cohort.HERE=HERE/"deployment"
    first,count,prefix=(4260090000,24,"smoke-") if pilot else (4260100000,1024,"live-")
    name="pilot" if pilot else "freeze"
    dest=OUT/(name+".json")
    if not dest.exists():
        save(dest,dict(first=first,count=count,program=pin(OUT/"train.json"),order=["legacy","public","augmented"],
             primary="exploratory: augmented minus public clear2; compare both with legacy"))
    for label in read(dest)["order"]:
        active()
        mode="legacy" if label=="legacy" else "eval"
        cohort.supervise(prefix+label,first,count,mode,None if mode=="legacy" else "live-"+label)


def evaluate(pilot):
    from rl2_audit import OUT as AUD,analyze,paired
    prefix="smoke-" if pilot else "live-"
    rows={}
    report={}
    for k in ("legacy","public","augmented"):
        name=prefix+k
        if not (AUD/(name+".json")).exists():
            analyze(name)
        rows[k]=read(AUD/(name+".json.gz"))
        report[k]=read(AUD/(name+".json"))
    for a,b in [("legacy","public"),("legacy","augmented"),("public","augmented")]:
        report[b+"~"+a]=paired(rows[a],rows[b])
    save(OUT/(prefix+"result.json"),report)


if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="train":
        train()
    elif cmd=="pilot":
        run(True)
    elif cmd=="run":
        assert (JOB/"natural.done").exists()
        run(False)
        evaluate(False)
    else:
        evaluate(cmd=="check-pilot")
