"""Locked training schedule and two untouched natural confirmation domains."""
from rl2_env import JOB, pin, open_pin, save, read, exclusive, active, verify_backend
from cohort import supervise
from datetime import datetime
from traceback import format_exc


def freeze():
    results={}
    for name,folder,count in (("natural",JOB/"panels/pilot-speed",144),("query",JOB/"queries/speed",480)):
        job,=list((folder/"jobs").glob("*.json"))
        a=read(job)
        assert a["active_after"]==a["exit"]==0
        if name=="natural":
            assert read(folder/"result.json")["full"]==count
        else:
            import orjson
            files=[orjson.loads(line)["file"] for f in folder.glob("lane-*.jsonl") for line in f.read_bytes().splitlines()]
            assert len(set(r["path"] for r in files))==len(files)==count
            for ref in files:
                r=read(open_pin(ref))["proof"]
                assert r["verified"] and not r["invalid"]
        results[name]=dict(job=pin(job),full=count,rate=count/(a["stop"]-a["start"]),cpu=a["cpu"])
    assert read(JOB/"history.json")["overall"]["n"]>1000
    plan=dict(when=datetime.now().astimezone().isoformat(),history=pin(JOB/"history.json"),pilot=results,
        goals=["det-camp minus det-legacy","sample-B minus sample-A","sample-C minus sample-B","sample-D minus sample-C"],
        test="two-sided exact paired McNemar on clear2, Holm family of four, percentile CI descriptive",
        generation=3,train=[4310100000,4310110000,4310120000],n=768,dev=[4310200000,128],
        det=[4310300000,1024],sample=[4310400000,256],natural_selection="last common",
        alpha=[.8,.3,.3,.3],columns=[1,1,2,3],reward_source=__import__("hashlib").sha256(
            (__import__("pathlib").Path(__file__).parent/"rl2_reward.py").read_bytes()).hexdigest())
    save(JOB/"dose.json",plan)


def run():
    active()
    verify_backend()
    if not (JOB/"dose.json").exists():
        freeze()
    plan=read(JOB/"dose.json")
    from rl2_train import fit
    for g,start in enumerate(plan["train"],1):
        for arm in ("AB" if g==1 else "ABCD"):
            active()
            name="train-"+arm+str(g)
            supervise(name,start,plan["n"],"sample",arm+str(g-1))
            for target in ("BCD" if g==1 and arm=="B" else arm):
                fit(name,target,g)
        for arm in "ABCD":
            active()
            model=arm+str(g)
            supervise("dev-"+model,*plan["dev"],"greedy",model)
    assert g==plan["generation"]
    models={a:a+str(g) for a in "ABCD"}
    refs={m:pin(JOB/f"models/{m}.json") for m in [*models.values(),"matched-camp","A0","B0"]}
    seal=JOB/"seal.json"
    if not seal.exists():
        save(seal,dict(models=refs,when=datetime.now().astimezone().isoformat(),dose=pin(JOB/"dose.json")))
    assert read(seal)["models"]==refs
    for label,model in dict(legacy=None,camp="matched-camp",**models).items():
        active()
        mode="legacy" if not model else "eval" if label=="camp" else "greedy"
        supervise("det-"+label,*plan["det"],mode,model)
    for label,model in dict(A0="A0",B0="B0",**models).items():
        active()
        supervise("sample-"+label,*plan["sample"],"sample",model)
    save(JOB/"natural.done",dict(seal=pin(seal),when=datetime.now().astimezone().isoformat()))


if __name__=="__main__":
    with exclusive("campaign"):
        try:
            run()
        except Exception:
            save(JOB/f"failure-{datetime.now():%H%M%S}.json",dict(error=format_exc()))
            raise
