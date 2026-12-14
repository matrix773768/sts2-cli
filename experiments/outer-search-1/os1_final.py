"""Seal the first experiment before learning. Freeze a fresh, fully physical three-arm replication."""
from concurrent.futures import ThreadPoolExecutor
from os1_run import *

ARM_NAMES=("raw","all","select")
FIRST=3253000000
PRE=JOB/"main-sealed.json"
LAST=JOB/"locksheets/end.json"
PROTOCOL=REPO/"docs/outer-search-1-relearn.md"
FILES=("os1_run","os1_worker","os1_selected","os1_audit","os1_final","os1_env","os1_policy",
       "os1_extensions","os1_adapter","os1_feedback","os1_branch","os1_relearn","os1_score",
       "os1_follow","os1_effects","os1_factor")


def lock_first():
    active()
    if not PRE.exists():
        spec=read(JOB/"locksheets/main.json")
        protocol=read(JOB/"relearn.json")
        assert protocol['primary']==pin(JOB/"locksheets/main.json")
        assert protocol['note']==sha256(PROTOCOL.read_bytes()).hexdigest()
        for name,value in spec["implementation"].items():
            assert sha256((HERE/name).read_bytes()).hexdigest()==value
        score=read(JOB/"comparisons/main.json")
        assert score["exposed"]["n"]==read(JOB/"comparisons/main-slices.json")["cohort"]
        files=[JOB/f'comparisons/main{s}' for s in ('.json','-pairs.json.gz','-slices.json','-events.json.gz')]
        files+=[JOB/f'audits/main-{k}.json.gz' for k in ('raw','all','first','later')]
        files+=[JOB/"locksheets/main.json",JOB/"forks/main.json.gz",JOB/'slices.json',JOB/'relearn.json']
        # Preserve the exact pre-extension version of the replay checker.
        prior=JOB/"versions/main-audit.json"
        fixed(prior,dict(content=(HERE/"os1_audit.py").read_bytes().decode("utf8"),
                         sha256=spec["implementation"]["os1_audit.py"]))
        fixed(PRE,dict(time=now().isoformat(),refs=[pin(p) for p in files+[prior]]))
    for ref in read(PRE)['refs']:
        open_pin(ref)
    print("first study sealed",pin(PRE),flush=True)


def code():
    return {k:sha256((HERE/(k+".py")).read_bytes()).hexdigest() for k in FILES}


def check():
    active()
    r=read(LAST)
    assert code()==r["sources"]
    assert r["protocol"]==sha256(PROTOCOL.read_bytes()).hexdigest()==read(JOB/"relearn.json")["note"]
    for ref in [*r["plans"].values(),r["first_study"],r["model"],r["fit"]]:
        open_pin(ref)
    return r


def freeze():
    active()
    if not LAST.exists():
        verify_backend()
        rank=read(JOB/"branch/ranking.json")
        model=read(open_pin(rank["policy"]))
        assert rank['training']==pin(PRE) and model['name']==rank['winner']
        a=read(open_pin(read(JOB/"locksheets/main.json")["policy"]))
        assert model['rule']==a
        left_s=left()
        rates={}
        for arm in ("raw","first","later","all"):
            m=read(home("main-"+arm)/"result.json")
            rates[arm]=m["families"]/m["wall_s"]
        # First and later run only the exposed subset. All three replications
        # start from unfiltered assignments, like the raw and all panels.
        speed=min(2.65,min(rates[k] for k in ("raw","all"))*.91)
        n=min(8192,int((left_s-1800)*speed/3/512)*512)
        assert n>=512
        for f in (JOB/"panels").glob("*/plan.json"):
            start,count=read(f)["assigned"]
            if f.parent.name.startswith("end-"):
                assert not (f.parent/"result.json").exists()
                continue
            assert FIRST+n<=start or FIRST>=start+count
        plans={}
        for arm,policy in zip(ARM_NAMES,[None,a,model],strict=True):
            name="end-"+arm
            plan(name,FIRST,n,policy)
            plans[arm]=pin(home(name)/"plan.json")
        fixed(LAST,dict(time=now().isoformat(),arms=ARM_NAMES,seeds=[FIRST,n],plans=plans,
             sources=code(),first_study=pin(PRE),fit=pin(JOB/"branch/ranking.json"),model=rank["policy"],
             rate=rates,planning_rate=speed,seconds_left=left_s,reserve=1800,
             protocol=sha256(PROTOCOL.read_bytes()).hexdigest(),primary="select-all",secondary=["select-raw","all-raw"],
             test="two-sided exact McNemar alpha .05, paired bootstrap B=20000"))
    d=check()
    print("end frozen",d["time"],d["seeds"],d["planning_rate"],d["model"]["sha256"],flush=True)


def deploy():
    sheet=check()
    with ThreadPoolExecutor(1) as pool:
        checks=[]
        for arm in ARM_NAMES:
            for c in checks:
                if c.done():
                    c.result()
            check()
            name="end-"+arm
            folder=home(name)
            assert pin(folder/"plan.json")==sheet["plans"][arm]
            if arm!="select":
                run(name)
            else:
                with exclusive("run-"+name):
                    if not (folder/"result.json").exists():
                        assert not list(folder.glob("*failure.json"))
                        verify_backend()
                        job("os1_selected",[name],name)
                    r=read(folder/"result.json")
                    assert r["plan"]==sheet["plans"][arm] and r["families"]==sheet["seeds"][1]
            checks.append(pool.submit(subprocess.run,[sys.executable,"-u",str(HERE/"os1_env.py"),
                "os1_audit",name],check=True))
        for c in checks:
            c.result()
    check()
    job("os1_score",[],"end-score")


if __name__=="__main__":
    for cmd in sys.argv[1:]:
        {"seal":lock_first,"freeze":freeze,"run":deploy}[cmd]()
