"""Finish the two interrupted pairs from verified receipts. Also run a sealed learning extension."""
from rp_kernel import fit,Readout
from cradle import *
from rp_run import *
from rp_guide import Guided,Descendant
from rp_panel import derive
from rp_marks import label
from collections import Counter
from math import exp
from rp_lab import receipt

REJECT=JOB/"diagnose/edge1/record.json.gz"
INTERRUPTED=1812128435


def train(tag):
    h=JOB/"model"/tag
    check()
    src=JOB/"lessons/archive/summary.json.gz"
    before=time.process_time()
    cases=read(src)["rows"]
    assert not {a["seed"] for a in cases}&{a["seed"] for a in read(JOB/"roster.json")["pool"]}
    # Keep one example per exact terminal context and enemy.
    data={}
    for a in cases:
        k=sig([a["seed"],a["source"],a["enemy"]])
        data.setdefault(k,a)
    rows=list(data.values())
    model=fit(rows)
    ref=put(h/"weights.json.gz",model)
    print(put(h/"fit.json",dict(source=pin(src),weights=ref,code=sha(HERE/"rp_kernel.py"),
        original=len(cases),distinct=len(data),seeds=sorted({t["seed"] for t in rows}),
        n=len(model["vocab"]),cpu=time.process_time()-before)))


class Learner(Descendant):
    def __call__(self,req):
        proposal,prior=super().__call__(req)
        menu=req["decision"]
        kind=menu["kind"]
        if (not self.archive.pool or req["step"]<self.cut or kind not in ("card","smith")
                or req["public"]["act"]<2):
            return proposal,prior
        target=self.target or max(self.archive.pool,key=lambda t:(t[1],t[2]))[3]
        ids=self.selected["remaining"] if req["step"]==self.cut else [c["id"] for c in menu["candidates"]]
        live=[c for c in menu["candidates"] if c["id"] in ids and c.get("projection")]
        if len(live)<2 or any(not c["projection"] and c["action"]!="ConfirmDeckSelection"
                for c in menu["candidates"] if c["id"] in ids):
            return proposal,prior
        pred=self.archive.model.predict([c["projection"] for c in live],target.split("/")[1])
        weights=[exp(max(-6.,(x-max(pred))/.029)) for x in pred]
        pick=proposal
        reason="model-skip"
        if self.rng.random()<.67:
            reason="model"
            pick=self.rng.choices(live,weights)[0]["id"]
        return receipt(req,pick,reason=reason,masked=proposal,ranking=list(zip([c["id"] for c in live],pred)),
                       kind=kind,target=target,previous=prior)


def known_stop(lab,policy,seed,arm):
    try:
        return protected_play(lab,seed,arm,policy)
    except RuntimeError:
        proc=lab.bridge.proc
        if seed!=INTERRUPTED or not proc or proc.poll() is None:
            raise
        log=(lab.bridge.work/"stderr").read_text(errors="replace")
        seen=read(REJECT)["seen"][0]
        if "projected permanent deck" not in log or log.split("assertion")[-1]!=seen["message"].split("assertion")[-1]:
            raise
        req=list(lab.bridge.requests)
        if [a["request"] for a in req]!=[sig(x) for x in seen["calls"]] or [a["choice"] for a in req]!=[2,2]:
            raise
        lab.replace_collector()
        return dict(seed=seed,status="ProjectionRejected",verified=False,requests=req,reproduction=pin(REJECT))


def work(args):
    tag,arm,seed=args
    home=JOB/"seek"/tag
    cfg=read(home/"plan.json")
    h=home/arm/str(seed)
    h.mkdir(exist_ok=False,parents=True)
    lab=ReplayLab(VERSION,h/"runtime")
    try:
        start=perf_counter()
        before=lab.cpu()
        cap=cfg["cap"]
        archive=(Archive if arm=="C" else Guided)(seed,arm,VERSION,cfg["family"])
        policy_type={"C":Rollout,"G":Descendant,"L":Learner}[arm]
        if arm=="L":
            archive.model=Readout(read(open_pin(cfg["weights"])))
        past=0
        elapsed=0
        refs=[]
        reason="budget"
        if arm in ("C","G"):
            original=JOB/"seek"/("base" if arm=="C" else "guide")
            assert (original/f"{arm}-{seed}-fault.json").exists()
            for path in sorted((original/arm/str(seed)).glob("*.receipt.json")):
                d=read(path)
                i=len(refs)
                assert i==d["index"] and d["inside"]
                selected=archive.choose() if i else None
                assert selected==d["selected"]
                policy=policy_type(archive,selected,i)
                r=read(open_pin(d["file"]))
                assert policy.prefix==r["world"]["tape"][:r["prefix"]]
                assert r["verified"] and r["status"] in ("Death",REFUSED)
                archive.admit(i,r["world"],policy.cut,None,selected)
                if arm=="G" and r["status"]=="Death":
                    archive.remember(r["world"],label(r),i)
                refs.append(pin(path))
            past=d["cpu"]
            elapsed=d["wall"]
            put(h/"restored.json",dict(rows=len(refs),before=past,recovery=lab.cpu()-before,fault=pin(original/f"{arm}-{seed}-fault.json")))
        spent=past+lab.cpu()-before
        while spent<cap and time.time()<cfg["until"]:
            check()
            i=len(refs)
            selected=archive.choose() if i else None
            if i and not selected:
                reason="exhausted"
                break
            policy=policy_type(archive,selected,i)
            r=known_stop(lab,policy,seed,arm)
            raw=put(h/f"{i:04d}.json.gz",r)
            if r["verified"]:
                d=derive(r,policy,selected,archive,i,lab)
            else:
                assert r["status"] in ("NativeCRejected","ProjectionRejected")
                archive.tapes.append([])
                d=dict(status=r["status"],prefix=policy.cut)
                if r["status"]=="ProjectionRejected":
                    # Block only the failed local menu edge at its exact address.
                    a=r["requests"][-1]
                    if selected and a["step"]==policy.cut:
                        archive.nodes[selected["id"]].refused.add(a["choice"])
            node=archive.nodes[selected["id"]] if selected else None
            d.update(seed=seed,arm=arm,index=i,file=raw,scale=policy.scale,
                source=selected["source"] if selected else "initial",selected=selected,
                origin=selected["origin"] if selected else None,
                back=[node.act,node.floor,node.kind] if node else None)
            spent=past+lab.cpu()-before
            d.update(cpu=spent,wall=elapsed+perf_counter()-start,inside=spent<=cap,timestamp=now().isoformat())
            refs.append(put(h/f"{i:04d}.receipt.json",d))
            print(arm,seed,i,r["status"],d.get("floor"),round(spent,2),flush=True)
            if r["status"]=="Victory":
                reason="first_win" if d["inside"] else "late_win"
                break
            if r["status"] not in ("Death",REFUSED,"NativeCRejected","ProjectionRejected"):
                reason="technical"
                break
        if time.time()>=cfg["until"] and spent<cap and reason=="budget":
            reason="time"
        return put(h/"result.json",dict(seed=seed,arm=arm,receipts=refs,stats=archive.stats(),
            finish=reason,wall=elapsed+perf_counter()-start,cpu=past+lab.cpu()-before))
    except Exception:
        print(traceback.format_exc(),flush=True)
        put(home/f"{arm}-{seed}-fault.json",dict(error=traceback.format_exc()))
        return None
    finally:
        lab.close()


def run(tag,mode,workers):
    check()
    verify_backend()
    h=JOB/"seek"/tag
    h.mkdir(exist_ok=False,parents=True)
    if mode=="resume":
        roster=read(JOB/"roster.json")
        tasks=[(tag,a,INTERRUPTED) for a in ("C","G")]
        weights=None
    else:
        roster=read(JOB/"additional.json")
        tasks=[(tag,"L",s["seed"]) for s in roster["pool"]]
        weights=read(JOB/"model"/mode/"fit.json")["weights"]
    plan=put(h/"plan.json",dict(tasks=tasks,cap=roster["cap"],family=roster["family"],workers=workers,
        time=now().isoformat(),weights=weights,until=END.timestamp()-1000,code=sha(HERE/"rp_more.py")))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        refs=list(pool.map(work,tasks))
    print(put(h/"closed.json",dict(plan=plan,results=refs)))
    assert all(refs)


if __name__=="__main__":
    if sys.argv[1]=="fit":
        train(sys.argv[2])
    else:
        run(sys.argv[1],sys.argv[2],int(sys.argv[3]))
