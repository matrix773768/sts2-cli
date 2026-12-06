"""Profile public menus and compare locked checkpoints on opened historical roots."""
from collections import defaultdict
from itertools import combinations,product
from statistics import median
from time import perf_counter,perf_counter_ns

import numpy as np
import torch

from general_paths import OUT,PREVIOUS,open_pin,read,save,sha
from general_runtime import Runtime,p
from general_battle import restore_model
from general_cache import immediate_match,load,verified_labels
from general_gate import conditions
from general_metrics import measure,summary
from general_model import R0,ResourceEncoder,inputs
from general_paths import room
from shared_model import Encoder


def load_heads():
    offline=read(OUT/"offline.json")
    trace=read(OUT/"features-main.json")
    old=R0().eval()
    old.base.load_state_dict(torch.load(open_pin(offline["R0_old"]["weight"]),map_location="cpu",weights_only=False)["model"])
    return {"R0-old":old,**{k:restore_model(meta,trace["frozen"]) for k,meta in offline["compare"].items()}}


@torch.inference_mode()
def profiles(backbone,heads,examples):
    legacy=Encoder(backbone)
    encoder=ResourceEncoder(backbone)
    rows=[]
    for i,x in enumerate(examples):
        ctx=x["s1_context"]
        board=ctx["board"]
        for scope,actions in (
             ("actor",[ctx["actor"]]),
             ("legal",[a["native"] for a in ctx["actions"]])):
            if not actions:continue
            for arm,enc in (("R0",legacy),("R1",encoder)) if i%2==0 else (("R1",encoder),("R0",legacy)):
                def encode():
                    if arm=="R0":return (enc.features(ctx,x["deck"],actions),)
                    return inputs(enc.material(ctx,x["deck"],actions))
                head=heads[arm]
                head(*encode())
                vals=[]
                for _ in range(20):
                    start=perf_counter_ns()
                    payload=encode()
                    mid=perf_counter_ns()
                    head(*payload)
                    after=perf_counter_ns()
                    vals.append((mid-start,after-mid))
                rows.append(dict(root=x["root"],arm=arm,scope=scope,n=len(actions),hand=len(board["hand"]),
                                 encode_ns=median(a for a,_ in vals),score_ns=median(s for _,s in vals)))
    result={}
    for key in ("R0","R1"):
        result[key]={}
        for scope in ("actor","legal"):
            selection=[r for r in rows if r["arm"]==key and r["scope"]==scope]
            result[key][scope]=dict(menu=[min(r["n"] for r in selection),median(r["n"] for r in selection),
                                         max(r["n"] for r in selection)],
                encode_median_ns=median(r["encode_ns"] for r in selection),score_median_ns=median(r["score_ns"] for r in selection))
    return dict(rows=rows,summary=result)


def from_legacy(pair):
    v=load(pair["record"])
    source=load(pair["recipe"])
    paths=source["routes"]
    m=source["menu"]
    assert v["passed"] and v["split"]=="dev"
    facts=dict(multiple_immediate=sum(not q["prefix"] for q in m["prefixes"] if q.get("event"))>=2,
        any_later=any(q["prefix"] for q in m["prefixes"] if q.get("event")),same_action_after_prefix=False)
    root=dict(id=pair["id"],seed=pair["seed"],room=room(pair["room"]),category="B",enc=v["enc"],
              full_candidates=m["count"],native_reference=False)
    return dict(root=root,routes=paths,folds=verified_labels(dict(kind="paired",folds=v["labels"])),
                coverage=facts,deck=source["entry"]["deck"])


@torch.inference_mode()
def predict_legacy(backbone,heads):
    source=read(PREVIOUS/"feature-index.json")
    encoder=ResourceEncoder(backbone)
    predictions={k:[] for k in heads}
    records=[]
    for item in source["groups"]:
        if item["split"]!="dev":continue
        d=from_legacy(item)
        retained=[p for p in d["routes"] if all(p["id"] in v for v in d["folds"].values())]
        by=defaultdict(list)
        detail={}
        values={k:{} for k in heads}
        for route in retained:
            if "context" in route:
                from pipeline import digest
                by[digest(route["context"])].append(route)
        for paths in by.values():
            c=paths[0]["context"]
            board=c["board"]
            features=encoder.material(c,d["deck"],[p["action"] for p in paths])
            for i,path in enumerate(paths):
                f=features["facts"][i]
                detail[path["id"]]=dict(kind=path["kind"],event=path["event"],card=path["card"],source_hp=board["hp"],
                  current_hand=len(board["hand"]),current_energy=board["energy"],**{k:v for k,v in f.items() if k!="draw_weights"})
            for arm,net in heads.items():
                for path,loss in zip(paths,net(*inputs(features)).tolist(),strict=True):
                    values[arm][path["id"]]=board["hp"]-loss*8
        det={r["id"]:r["score"] for r in retained if r["family"]=="D96"}
        top=next((r["id"] for r in retained if r.get("best") or r.get("category")=="best"),None)
        records.append(dict(root=d["root"],actions=detail,detail=detail,det=det,top=top,folds=d["folds"],
                            coverage=d["coverage"],same_action=immediate_match(retained,d["coverage"])))
        for arm in heads:predictions[arm].append(values[arm])
    return dict(n=len(records),worlds=len({r["root"]["seed"] for r in records}),
                ledger=sha(PREVIOUS/"feature-index.json"),
                panels={arm:{fold:measure(records,q,fold) for fold in ("primary","holdout")} for arm,q in predictions.items()})


def model_contrasts():
    f=read(OUT/"offline.json")
    comp={k:f["independent"][str(v["step"])][k] for k,v in f["compare"].items()}
    comp["R0-old"]=f["R0_old"]["holdout"]
    scores={}
    for left,right in (("R0","R0-old"),("R1","R0")):
        a,b=comp[left]["paired"],comp[right]["paired"]
        out={}
        for name in sorted(set(a)&set(b)):
            if name.startswith("gate/") and "/" in name[5:]:continue
            aa={r["id"]:r for r in a[name]}
            bb={r["id"]:r for r in b[name]}
            assert set(aa)==set(bb)
            diffs=[]
            for k,u in aa.items():
                v=bb[k]
                assert u["reference"]==v["reference"]
                diffs.append(dict(u,gain=u["gain"]-v["gain"],move=u["chosen"]!=v["chosen"],
                        rescue=u["rescue"]-v["rescue"],added=u["added"]-v["added"],potion=u["potion"]-v["potion"]))
            out[name]=summary(diffs)
        scores[left+" vs "+right]=out
    return scores


def conditional_noise(trace):
    cache=torch.load(open_pin(trace["binary"]),map_location="cpu",weights_only=False)
    bands=defaultdict(list)
    for x in cache["records"]["dev"]:
        first=x["folds"]["primary"]
        independent=x["folds"]["holdout"]
        for typ,pairs in (
             ("RR",combinations(x["actions"],2)),("RD",product(x["actions"],x["det"]))):
            for a,b in pairs:
                p=np.subtract(first[a][0],first[b][0])
                h=np.subtract(independent[a][0],independent[b][0])
                recorded=(float(p.mean()-h.mean())**2/2,float(h.var(ddof=1))/len(h),
                          float(np.sign(p.mean())==np.sign(h.mean())))
                bands[typ].append(recorded)
                if abs(p.mean())<=2:bands[typ+"/near_2HP"].append(recorded)
                if p.std(ddof=1)>=6:bands[typ+"/high_noise"].append(recorded)
    return {k:dict(pairs=len(vals),between_fold_rmse_over_sqrt2=float(np.mean(vals,axis=0)[0]**.5),
                   holdout_pooled_sem=float(np.mean(vals,axis=0)[1]**.5),
                   sign_agreement=float(np.mean(vals,axis=0)[2])) for k,vals in bands.items()}


def run():
    started=perf_counter()
    torch.set_num_threads(1)
    heads=load_heads()
    with Runtime() as rt:
        backbone=p.value().model
        backbone.load_state_dict(rt.model)
        cases=[]
        for source in conditions()[:32]:
            records,_,_=rt.run(dict(source["root"]["job"],s1_input=True,one_step=True))
            row,=records["search_log"]
            cases.append(dict(row,root=source["root"]["id"],deck=source["deck"]))
        latency=profiles(backbone,heads,cases)
        history=predict_legacy(backbone,heads)
    save(OUT/"diagnostics.json",dict(latency=latency,previous=history,contrasts=model_contrasts(),
      conditional_noise=conditional_noise(read(OUT/"features-main.json")),
      archived_search0=sha(PREVIOUS/"search0-diagnostic.json"),wall=perf_counter()-started))
    print("diagnostics",latency["summary"],history["n"],flush=True)


if __name__=="__main__":run()
