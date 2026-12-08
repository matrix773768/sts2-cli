"""Reproduce archived menus and roll matched conditional continuations."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from time import time
import sys

import numpy as np
import torch

from review_paths import BASE,HISTORY,OUT,RAW,REPO,PRIMARY,EXT,SEEDS,read,receipt,save,seal,sha,verify_asset
from native_eval import frozen_assets,lane_for
from capacity_study import ARMS
from model import architecture
from study_paths import OUT as TEMP, RAW as TEMP_RAW
from checkpoints_v2 import deploy as t0_deploy
from night_paths import RAW as NIGHT_RAW,arm_directory
from value_train import deploy as night_deploy
from night_menu_score import TemporalScorer
from deploy import menu_rank
from conditional import OldCRuntimes,setup
from estimate import get,sample,verify
from battle import force_replay
from pipeline import Native,digest,p
import pipeline

OLD="old_C"
JB="J_B_2048"
ROUTE="B40@98304"
ARCHIVED={OLD:"O96",JB:"J-B-2048-O96"}


def local_clock():
    return datetime.now().astimezone().isoformat()


def configure():
    RAW.mkdir(parents=True,exist_ok=True)
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    torch.set_num_threads(1)


def models():
    spec=frozen_assets()
    cases={}
    nets={}
    for name in (OLD,JB):
        pin=spec[name]
        net=architecture("W40")
        net.load_state_dict(torch.load(verify_asset(pin),map_location="cpu",weights_only=name==OLD)["model"])
        nets[name]=(net.eval(),"base")
        cases[name]=pin
    t0=read(TEMP/"mechanism-review.json")["step"]
    t1=read(arm_directory("T1")/"selection.json")["step"]
    for tag,note,prefix,load in (
        (f"T0@{t0}",read(TEMP/"points"/f"{t0:05}.json"),TEMP_RAW,t0_deploy),
        (f"T1@{t1}",read(arm_directory("T1")/"points"/f"{t1:05}.json"),NIGHT_RAW,lambda r:night_deploy("T1",r)[0])):
        pin=note["deployment"]
        cases[tag]=receipt(prefix/pin["path"])
        assert cases[tag]["sha256"]==pin["sha256"]
        nets[tag]=(load(note),"temporal")
    targets=[(PRIMARY,a,s,a) for s in (65536,131072) for a in ARMS]
    targets += [(EXT,a,65536,"W"+a[1:]) for a in ("A40","A256","B40","B256")]
    targets += [(EXT.parent/"large",a,65536,"W"+a[1:]) for a in ("L40","L256")]
    targets.append((EXT,"B40",98304,"W40"))
    for folder,arm,step,width in targets:
        tag=f"{arm}@{step}"
        pin=read(folder/"points"/arm/f"{step:06}.json")["deployment"]
        obj=torch.load(verify_asset(pin),map_location="cpu",weights_only=True)
        ident=obj["identity"]
        assert ident["updates"]==step and ident["arm"]==arm and ident["role"]=="CPU-FP32-score"
        assert ident["contract"]==sha(folder/"training-freeze.json")
        net=architecture(width)
        assert all(t.dtype==torch.float32 and torch.isfinite(t).all() for t in obj["weights"].values())
        net.load_state_dict(obj["weights"],strict=True)
        nets[tag]=(net.eval(),"base")
        cases[tag]=pin
    lock=read(EXT/"act1-route-policy.json")
    assert lock["hard"]==cases[ROUTE] and lock["jb"]==cases[JB]
    return nets,cases


def entries():
    archive=read(HISTORY/"archive.json")
    pins={q["file"]:q["sha256"] for q in archive["workspace"]}
    rows=[]
    for f in sorted(HISTORY.glob("case-*/witness.json.gz")):
        assert sha(f)==pins[f.relative_to(REPO).as_posix()]
        rows.append(read(f))
    assert [c["entry"]["job"]["seed"] for c in rows]==list(SEEDS)
    assert sum(len(c["scenes"]) for c in rows)==16
    return rows


def scorer(model,family):
    if family=="base":
        lane=lane_for(model)
        return lane,lane.score
    bridge=TemporalScorer(model)
    return None,lambda q:bridge.score(q,Counter())


def score_menus(cases,nets):
    bridges={name:scorer(*obj) for name,obj in nets.items()}
    rows=[]
    try:
        for case in cases:
            for s in case["scenes"]:
                m=s["search"]
                opts=m["options"]
                deck=case["entry"]["deck"]
                traces={tuple(t["path"]):t["steps"] for t in s["traces"] if not t["blocked"]}
                ev=dict(case=case["case"]["case"],scene=s["scene"],round=s["board"]["round"],step=s["step"],
                        reference=m["has_reference"],deployable=m["has_reference"] and "chosen" in m,
                        reasons=s["reasons"],actual=s["actual"],public=s["board"],deck=deck,
                        candidates=[dict(o,bindings=[r["action"] for r in traces[tuple(o["actions"])]]) for o in opts],
                        barriers=m["prefixes"],legal=s["menu"],actor=s["actor"],models={},stats=m["stats"])
                if opts:
                    for name,(lane,run) in bridges.items():
                        if lane:
                            lane.clock=Counter()
                        chosen,values=run(dict(c_menu=opts,deck=deck))
                        ranked=menu_rank(values,[o["end"] for o in opts])
                        assert len(values)==len(opts) and chosen==ranked[0] and np.isfinite(values).all()
                        historic=m.get("scoring",{}).get("values",m.get("offline_small_menu",{}))
                        if name in ARCHIVED and ARCHIVED[name] in historic:
                            np.testing.assert_allclose(values,historic[ARCHIVED[name]],atol=2e-5,rtol=0)
                        ev["models"][name]=dict(scores=values,eligible_ranking=ranked,
                            full_ranking=sorted(range(len(opts)),key=values.__getitem__,reverse=True),preferred=chosen,
                            deploy=chosen if ev["deployable"] else None)
                rows.append(ev)
    finally:
        for lane,_ in bridges.values():
            if lane:
                lane.close()
    return rows


def verdict(row):
    f,=row["settled"]
    return dict(hp=f["hp"],win=f["win"],potions=f["potions"],status=row["status"],steps=row["steps"])


def strategy_difference(case,arm,w):
    base=case["full"][arm]["run"]
    # Compare native bindings first and collapse equal-named instances only
    # when their resulting public board is equal as well.
    for i,(a,b) in enumerate(zip(base["rows"],w["rows"])):
        if a["native"]==b["native"] and a["action"]==b["action"]:
            continue
        next_a=base["rows"][i+1]["board"] if i+1<len(base["rows"]) else None
        next_b=w["rows"][i+1]["board"] if i+1<len(w["rows"]) else None
        if a["action"]==b["action"] and next_a==next_b:
            continue
        return dict(step=i,round=a["board"]["round"],prior=a["action"],actual=b["action"],
                    same_public_root=a["board"]==b["board"])
    return None


def play(case,name,model,family,assets):
    lane,score=scorer(model,family)
    outer=p.native.scorer()
    with_worker=Native(verify_asset(assets["O96"]),True)
    try:
        q=dict(case["entry"]["job"],open=True,search=True,transition_limit=96,witness=True,detail=False)
        clock=Counter()
        if lane:
            lane.clock=clock
        w,menus,_=with_worker.run(q,score,outer,clock)
        proof,=force_replay(p,verify_asset(assets["independent"]),[q],[w])
        assert proof["hash"]==w["hash"] and proof["settled"]==w["settled"]
        assert all(m["stats"]["steps"]<=96 and not m["stats"]["invalid"] for m in w["search_log"])
        act=[r["action"] for r in w["rows"]]
        dest=RAW/"battles"/case["case"]["case"]/f"{name}.json.gz"
        if name in ARCHIVED:
            history=case["full"][ARCHIVED[name]]["verified"]
            f,=w["settled"]
            assert w["hash"]==history["native_hash"] and f==history["fight"]
            assert [a[1] for a in f["actions"]]==history["actions"]
            historical=read(verify_asset(history["raw"]["pin"]))["records"][history["raw"]["row"]]
            assert historical["verified"] and historical["scores"]==history["scores"]
            assert digest([(i,v) for _,i,v in menus])==history["scores"]
        result=dict(case=case["case"]["case"],model=name,**verdict(w),hash=w["hash"],verified=True,
                    differences={base:strategy_difference(case,tag,w) for base,tag in ARCHIVED.items()},
                    historical_roots={s["scene"]:(
                        act[s["step"]] if s["step"]<len(act) and
                        [q["native"] for q in w["rows"][:s["step"]]]==s["prefix"] else None)
                        for s in case["scenes"]})
        save(dest,dict(result=result,world=w,menus=menus,replay_hash=proof["hash"]))
        return dict(result,raw=receipt(dest))
    finally:
        with_worker.close()
        if lane:
            lane.close()


def full_replay(cases,nets,assets):
    specs=[(c,name,*model) for c in cases for name,model in nets.items()]
    from copy import deepcopy
    def one(item):
        c,a,model,family=item
        try:
            return play(c,a,deepcopy(model),family,assets)
        except Exception as exc:
            return dict(case=c["case"]["case"],model=a,error=repr(exc),verified=False)
    with ThreadPoolExecutor(8) as pool:
        results=list(pool.map(one,specs))
    save(OUT/"battles.json",results)
    print("Battles",sum(r["verified"] for r in results),len(results),flush=True)


def root_job(case,scene):
    q=dict(case["entry"]["job"])
    q["prefix"]=q["prefix"]+scene["prefix"]
    return dict(id=f'review-{case["case"]["case"]}-{scene["scene"]}',job=q)


def candidates_for(ev):
    opts=ev["candidates"]
    if not opts:
        return []
    unique={}
    def keep(i,why):
        o=opts[i]
        if o["end"].get("terminal") and o["end"]["hp"]<=0:
            # Known deaths can be retained only if no live menu exists.
            if any(not z["end"].get("terminal") or z["end"]["hp"]>0 for z in opts):
                return
        key=digest(o["end"])
        if key not in unique:
            unique[key]=dict(id=str(i),family="D96",path=o["actions"],endpoint=o["end"],
                             bindings=o["bindings"],aliases=[i],reasons=[why])
        else:
            row=unique[key]
            if i not in row["aliases"]:
                row["aliases"].append(i)
            if why not in row["reasons"]:
                row["reasons"].append(why)
    priority=[OLD,JB,ROUTE,"W160-DEPTH@65536","W256@65536","B256@65536","L256@65536"]
    for name in priority:
        keep(ev["models"][name]["preferred"],name)
    def seek(pred,key,reason):
        matches=[i for i,o in enumerate(opts) if not o["end"].get("terminal") and pred(o["end"])]
        if matches:
            keep(max(matches,key=lambda i:key(opts[i]["end"])),reason)
    hp=lambda b:sum(max(0,e["hp"]) for e in b["enemies"])
    hc=lambda b:b["hp"]
    living=lambda b:True
    group=(ev["case"],ev["scene"])
    if group==("04","S03"):
        seek(lambda b:hp(b)<=40,lambda b:(hc(b),-hp(b)),"coral <=40")
        seek(lambda b:hp(b)>40,lambda b:(hc(b),-hp(b)),"coral >40")
    if group==("02","S01"):
        for label,test in (("red skull",lambda b:2*hc(b)<=b["max_hp"]),("above half",lambda b:2*hc(b)>b["max_hp"])):
            seek(test,lambda b:(-hp(b),hc(b)),label)
    if group==("01","S04"):
        seek(living,lambda b:(hc(b),-hp(b)),"maximum HP")
        seek(living,lambda b:(-hp(b),hc(b)),"lowest enemy HP")
    if group==("03","S01"):
        for label,test in (("trigger",lambda b:hp(b)<=75),("hold",lambda b:hp(b)>75)):
            seek(test,lambda b:(-hp(b),hc(b)),label)
    # Include all distinct model first choices. The roots are deliberately small.
    for name,row in ev["models"].items():
        keep(row["preferred"],name)
    return list(unique.values())


def plan(cases,rows):
    keyed={(r["case"],r["scene"]):r for r in rows}
    runtime=OldCRuntimes(frozen_assets())
    tasks=[]
    parity_rows=[]
    try:
        for c in cases:
            for s in c["scenes"]:
                ev=keyed[(c["case"]["case"],s["scene"])]
                r=root_job(c,s)
                public,m,_=setup(runtime,r)
                assert public["board"]==s["board"] and public["deck"]==c["entry"]["deck"],r["id"]
                old=s["search"]
                assert (m["options"],m["has_reference"],m["stats"]["steps"])==(
                    old["options"],old["has_reference"],old["stats"]["steps"]),r["id"]
                parity_rows.append(dict(id=r["id"],public=digest(public),candidate_count=m["count"],
                                        reference=m["has_reference"],physical_parity=True))
                options=candidates_for(ev)
                # Root-relative reveal tapes come from the historical native witness.
                if (ev["case"],ev["scene"])==("05","S03"):
                    for t in s["traces"]:
                        if t["blocked"] and len(t["path"])==1:
                            name=t["steps"][0]["action"]
                            if "Strike" in name or "Bloodletting" in name or "Blood" in name:
                                options.append(dict(id=f"R:{t['path'][0]}",family="R",path=t["path"],
                                                    endpoint=None,bindings=[name],reasons=["pre-reveal action"]))
                if len(options)>=2:
                    tasks.append(dict(root=r,public=public,options=options,
                                      deployable=ev["deployable"],case=ev["case"],scene=s["scene"]))
    finally:
        runtime.close()
    target=RAW/"conditional-plan.json.gz"
    save(target,tasks)
    seal(OUT/"conditional-plan.json",dict(plan=receipt(target),roots=parity_rows,
         selected_roots=len(tasks),options=sum(len(x["options"]) for x in tasks),at=local_clock(),
         criteria="historical strategic contrasts and every distinct archived-model top; frozen before conditional outcomes"))
    return tasks


def condition(runtime,task,dose,name):
    r=task["root"]
    public=task["public"]
    options=task["options"]
    restored,_,_=setup(runtime,r)
    assert restored==public,r["id"]
    rows,checks=[],[]
    for split in ("first","second"):
        for i in range(dose):
            key=sample(r,"capacity-review-"+split,i)
            for t in options:
                out,check=get(runtime,r,t,key,public,witness=t["family"]=="R")
                rows.append(dict(out,split=split,draw=i))
                if check:
                    checks.append(check)
        verify(runtime,rows[-dose*len(options):],checks)
        checks=[]
    path=RAW/"conditions"/name/f'{r["id"]}.json.gz'
    save(path,dict(rows=rows,options=options,deployable=task["deployable"],root=r["id"]))
    return dict(root=r["id"],policy=name,slots=len(rows),verified=sum(x["verified"] for x in rows),raw=receipt(path))


def conditions(tasks,dose,name,model=None):
    runtime=OldCRuntimes(frozen_assets())
    if model:
        runtime.model=model.state_dict()
    def one(task):
        try:
            return condition(runtime,task,dose,name)
        except Exception as exc:
            runtime.reset()
            return dict(root=task["root"]["id"],policy=name,error=repr(exc),slots=0,verified=0)
    try:
        with ThreadPoolExecutor(8) as pool:
            result=list(pool.map(one,tasks))
    finally:
        runtime.close()
    save(OUT/f"conditions-{name}.json",dict(dose_per_batch=dose,roots=result))
    print(name,"conditions",sum(x["verified"] for x in result),sum(x["slots"] for x in result),flush=True)


def main():
    configure()
    cases=entries()
    nets,weights=models()
    seal(OUT/"models.json",dict(weights=weights,assets=frozen_assets(),base=BASE,training=False))
    if not (OUT/"fixed-menus.json").exists():
        rows=score_menus(cases,nets)
        raw=RAW/"fixed-menus.json.gz"
        save(raw,rows)
        save(OUT/"fixed-menus.json",dict(raw=receipt(raw),roots=len(rows),
             total_options=sum(len(x["candidates"]) for x in rows),models=len(nets),
             no_reference=sum(not x["reference"] for x in rows)))
    else:
        rows=read(verify_asset(read(OUT/"fixed-menus.json")["raw"]))
    if len(sys.argv)>1 and sys.argv[1]=="battles":
        full_replay(cases,nets,frozen_assets())
        return
    planned=OUT/"conditional-plan.json"
    tasks=read(verify_asset(read(planned)["plan"])) if planned.exists() else plan(cases,rows)
    if len(sys.argv)>1 and sys.argv[1]=="plan":
        return
    budget=read(OUT/"protocol.json")
    time_left=datetime.fromisoformat(budget["allocation_stop"]).timestamp()-time()
    slots=64*sum(len(t["options"]) for t in tasks)
    allocation=OUT/"conditional-allocation.json"
    if allocation.exists():
        dose=read(allocation)["dose_per_batch"]
    else:
        dose=32 if slots/12+300<time_left else 16
        seal(allocation,dict(dose_per_batch=dose,slots_at_32=slots,time_s=time_left,
             basis="12 independently verified slots/s, then five-minute reporting reserve"))
    conditions(tasks,dose,"old-C")
    b40=[t for t in tasks if (t["case"],t["scene"]) in {
        ("01","S04"),("02","S01"),("03","S01"),("04","S03"),("05","S01"),("05","S03")}]
    time_left=datetime.fromisoformat(budget["allocation_stop"]).timestamp()-time()
    if 2*dose*sum(len(t["options"]) for t in b40)/12+120<time_left:
        conditions(b40,dose,"B40",nets[ROUTE][0])


if __name__=="__main__":
    main()
