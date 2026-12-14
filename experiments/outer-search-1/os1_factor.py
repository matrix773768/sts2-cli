"""Paired factorial with a prospectively specified, prefix-only first fork."""
from os1_run import *
from os1_follow import rows,wait_for,report
from os1_audit import load
from os1_policy import act
from os1_router import Router
from concurrent.futures import ThreadPoolExecutor


def gate_for(world,policy):
    route=Router(policy) if policy["method"]=="router" else None
    for m in world.get("menus",[]):
        choice,explanation=route.decide(m) if route else act(m,policy)
        if choice!=m["decision"]["base"]:
            t=m["step"]
            assert m["decision"]["kind"]=="card" and world["tape"][t]==m["decision"]["base"]
            return dict(first=t,root=sig(m),alt=choice,base=m["decision"]["base"],
                        prefix=sig(world["tape"][:t]),rule=explanation.get('continuation'))
    return None


def gates(tag,raw,first,n,candidate):
    policy=read(open_pin(read(home(candidate)/"plan.json")["spec"]["model"]))
    cutoff={}
    reused=[]
    missing=[]
    for seed in range(first,first+n):
        if seed%128==0:
            active()
        w,_,_=load(raw,seed)
        if not w["full"]:
            missing.append(seed)
            continue
        g=gate_for(w,policy)
        if g:
            cutoff[str(seed)]=g
        elif w["resolved"]:
            reused.append(seed)
        else:
            missing.append(seed)
    fixed(JOB/"forks"/(tag+".json.gz"),dict(first=first,n=n,gates=cutoff,same=reused,missing=missing,raw=raw,candidate=candidate))
    print(tag,"first differences",len(cutoff),"unchanged",len(reused),"unavailable",len(missing),flush=True)
    for arm in ["first","later"]:
        assignments={s:dict(g,arm=arm) for s,g in cutoff.items()}
        plan(tag+"-"+arm,first,n,policy,arm=arm,gates=assignments,workers=3 if n<=48 else 14)


def register(tag,first,n,policy,role,raw=None):
    active()
    assert role in ("confirm","pilot","explore")
    path=JOB/"locksheets"/(tag+".json")
    raw=raw or tag+"-raw"
    full=tag+"-all"
    if not path.exists():
        if role=="confirm":
            for p in (JOB/"panels").glob("*/plan.json"):
                if p.parent.name in [raw,full] and not (p.parent/"result.json").exists():
                    continue
                a,m=read(p)["assigned"]
                assert first+n<=a or first>=a+m,(p,first,n)
        if not (home(raw)/"plan.json").exists():
            plan(raw,first,n)
        plan(full,first,n,policy,workers=3 if n<=48 else 14)
        fixed(path,dict(tag=tag,role=role,time=now().isoformat(),seeds=[first,n],raw=raw,full=full,
            policy=pin(JOB/"models"/(full+".json")),raw_plan=pin(home(raw)/"plan.json"),candidate_plan=pin(home(full)/"plan.json"),
            primary="clear2(all)-clear2(raw)",interval="paired ancestor, percentile 95%, B=20000",
            binary="two-sided exact McNemar, alpha .05",secondary=["first-raw","later-raw","all-later","all-first-later+raw"],
            no_fork="use raw if resolved and no public difference; otherwise unresolved",
            fork="first eligible menu at which the policy and Legacy disagree, computed from observed Legacy prefix only",
            implementation={k:sha256((HERE/k).read_bytes()).hexdigest() for k in ("os1_factor.py","os1_run.py","os1_audit.py")}))
    return read(path)


def launch(tag):
    spec=read(JOB/"locksheets"/(tag+".json"))
    raw=spec["raw"]
    full=spec["full"]
    assert pin(home(raw)/"plan.json")==spec["raw_plan"] and pin(home(full)/"plan.json")==spec["candidate_plan"]
    verify=lambda *args:subprocess.run([sys.executable,"-u",str(HERE/"os1_env.py"),"os1_audit",*args],check=True)
    with ThreadPoolExecutor(2) as service:
        jobs=[]
        def enact(label):
            if not (home(label)/"result.json").exists():
                run(label)
            if not (JOB/"audits"/(label+".json.gz")).exists():
                jobs.append(service.submit(verify,label))
        enact(raw)
        if not (home(tag+'-later')/"plan.json").exists():
            # Generate from the baseline before looking at any candidate outcome.
            future=service.submit(subprocess.run,[sys.executable,"-u",str(HERE/"os1_env.py"),
                "os1_factor","gates",tag],check=True)
        else:
            future=None
        enact(full)
        if future:
            future.result()
        for arm in ("first","later"):
            enact(tag+"-"+arm)
        for task in jobs:
            task.result()
    print("factorial complete",tag,now().isoformat(),flush=True)


if __name__=="__main__":
    tag=sys.argv[2]
    if sys.argv[1]=="gates":
        spec=read(JOB/"locksheets"/(tag+".json"))
        gates(tag,spec["raw"],*spec["seeds"],spec["full"])
    elif sys.argv[1]=="run":
        launch(tag)
    else:
        policy=read(JOB/"models"/(sys.argv[3]+".json"))
        register(tag,int(sys.argv[4]),int(sys.argv[5]),policy,sys.argv[1],*sys.argv[6:])
        launch(tag)
