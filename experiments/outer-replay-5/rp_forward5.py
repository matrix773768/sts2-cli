"""One paid H archive per direction. Locked first action even on the cold continuation."""
from domain5 import *
from rp_points5 import POINTS,BRANCH
from rp_batch5 import collect,laboratory,put5,old_record,accounted
from rp_grow4 import Constrained,Population,Variation,derive,safe,FIX,advise
from rp_select3 import blind
from rp_cold3 import certify
from rp_check4 import tests
import rp_cycle3
import traceback

def configure():
    book=read(POINTS)
    assert book["params"]["cap"]==168
    alljobs=[]
    for j,p in enumerate(book["points"]):
        s=p["seed"]
        name=p["name"]
        h=JOB/"study"/name
        order="YX" if j%2 else "XY"
        jobs=[dict(seed=s,arm=a) for a in order]
        alljobs.extend((name,a,s) for a in order)
        spec=dict(tag=name,assign=jobs,cap=168,points=[42,84,168],stream="rp5-forward-"+name,identity=FIX,
            origin=pin(POINTS),details=dict(anchors={str(s):p}),cutoff=CUTOFF.timestamp(),
            backend=pin(JOB/VERSION/"backend.json"),protocol=book["params"],engine=sha(FOUR/"rp_grow4.py"))
        plan=h/"plan.json"
        if not plan.exists():
            put5(plan,spec)
        assert spec==read(plan)
    return alljobs


def run_one(task):
    tag,arm,seed=task
    gate(700000000)
    rp_cycle3.accounted=accounted
    h=JOB/"study"/tag
    cfg=read(h/"plan.json")
    home=h/arm/str(seed)
    out=home/"complete.json"
    if out.exists():
        return pin(out)
    lab=laboratory("chain")
    assert lab.who==FIX and not lab.draw
    try:
        return replay(lab,tag,home,cfg,arm,seed,out)
    except Exception:
        put5(home/"faults"/f"{time.time_ns()}.json",dict(task=task,error=traceback.format_exc()))
        raise


def replay(lab,tag,home,cfg,arm,seed,out):
    start=lab.cpu()
    clock=time.time()
    anchor=cfg["details"].get("anchors",{}).get(str(seed))
    model=None
    if not anchor and arm=="M":
        from rp_net5 import Joint
        model=Joint(read(open_pin(cfg["weights"]))["weights"]["joint"])
    archive=(Constrained if anchor else Population)(seed,arm,VERSION,cfg["stream"])
    if anchor:
        archive.anchor=anchor
    cap=cfg["cap"]
    files=sorted(home.glob("*.receipt.json"))
    previous=read(files[-1]) if files else {}
    spent=previous.get("end",0.)
    history=previous.get("wall",0.)
    refs=[]
    charged=0.
    last=0.
    notes={}
    prior=0
    advice_cpu=lab.cpu()-start if model else 0
    reason="budget"
    def cpu():
        return spent+charged+lab.cpu()-start
    while len(refs)<len(files) or cpu()<cap:
        gate(500000000)
        assert time.time()<cfg["cutoff"]
        i=len(refs)
        sel=archive.choose() if i else None
        if i and not sel:
            reason="exhausted"
            break
        suggestion=None
        if model:
            t=time.process_time()
            sel,suggestion,prior=advise(archive,sel,i,notes,prior,cfg)
            advice_cpu+=time.process_time()-t
        pol=Variation(archive,sel,i)
        if anchor and not i:
            pol.cut=anchor["step"]+1
            pol.prefix=anchor["prefix"]+[anchor["actions"][arm]]
        if i<len(files):
            oldrow=read(files[i])
            assert sig(oldrow["selected"])==sig(sel) and sig(oldrow["advice"])==sig(suggestion)
            raw=oldrow["file"]
            r=old_record(raw)
        else:
            orphan=list(home.glob(f"{i:05}.*.json.gz"))
            if orphan:
                recovered,=orphan
                raw=pin(recovered)
                r=old_record(raw)
                charged+=r["cpu_run"]+r["cpu_proof"]+1.
            else:
                r=safe(lab,seed,arm,pol)
                raw=put5(home/f"{i:05}.{time.time_ns()}.json.gz",r)
        d=derive(archive,r,pol,sel,i,lab,raw)
        if r["verified"]:
            assert r["identity"]==FIX
            if anchor:
                s=anchor["step"]
                assert r["world"]["tape"][:s+1]==anchor["prefix"]+[anchor["actions"][arm]]
                assert not i or pol.cut>s
        if model and d.get("marks") and d["status"] in ("Death","Victory"):
            t=time.process_time()
            notes[i]=model.score(d)
            advice_cpu+=time.process_time()-t
        if i<len(files):
            assert d.get("trace")==oldrow.get("trace") and d.get("state")==oldrow.get("state")
            assert oldrow["score"]==notes.get(i)
            last=oldrow["end"]
            archive.time[d["source"]]+=oldrow["tree"]
            refs.append(pin(files[i]))
            continue
        cost=cpu()
        d.update(cpu=cost,end=cost,increment=cost-last,tree=cost-last,inside=cost<=cap,
            timestamp=now().isoformat(),wall=history+time.time()-clock,advice=suggestion,score=notes.get(i),assay=None)
        archive.time[d["source"]]+=d["tree"]
        last=cost
        refs.append(put5(home/f"{i:05}.receipt.json",d))
        if i%120==0 or d["status"]=="Victory":
            print(tag,arm,seed,i,round(cost,2),d["status"],flush=True)
        if d["status"]=="Truncated":
            reason="truncated"
            break
    assert len(refs)>=len(files)
    return put5(out,dict(method=arm,seed=seed,cap=cap,reason=reason,receipts=refs,
        stats=dict(archive.stats(),proposal_cpu=advice_cpu,opportunities=prior),start=clock,end=time.time(),
        spent=cpu(),policy=lab.who,prior=len(files),recovered_charge=charged))


def close_tag(tag):
    root=JOB/"study"/tag
    dest=root/"done.json"
    cfg=read(root/"plan.json")
    if not dest.exists():
        files=[pin(root/d["arm"]/str(d["seed"])/"complete.json") for d in cfg["assign"]]
        put5(dest,dict(plan=pin(root/"plan.json"),files=files))
    if not (JOB/"witness"/tag/"closed.json").exists():
        certify(tag)
    return dict(study=pin(dest),cold=pin(JOB/"witness"/tag/"closed.json"))


def run(count,mode):
    gate(1800000000)
    verify_backend()
    tests()
    jobs=configure()
    assert len(jobs)==96 and mode in ("trial","all")
    tasks=jobs[:2] if mode=="trial" else jobs
    collect(run_one,tasks,count,"forward-"+mode,new_search=True)
    refs={tag:close_tag(tag) for tag in sorted({j[0] for j in tasks})}
    print(put5(BRANCH/(mode+".json.gz"),dict(anchors=pin(POINTS),studies=refs,code=sha(HERE/"rp_forward5.py"))))


if __name__=="__main__":
    run(int(sys.argv[1]),sys.argv[2])
