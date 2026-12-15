"""Small deterministic regression checks. Does not open held-out worlds or start a game."""
from rp_env import *
from rp_archive import Archive, Rollout, group, identity, opportunity
from rp_model import encode, estimate
from rp_fit import fit, evaluate
from rp_readback import decode
from rp_worlds import partitions
from copy import deepcopy
from collections import Counter


def selftest():
    groups=partitions()
    assert groups==read(JOB/"partitions.json")["groups"]
    assert identity(10,[1])!=identity(10,[1,0])!=identity(11,[1,0])
    # Two entrance addresses can intentionally have the same coarse build.
    ex=read(JOB/"smoke/s03/A.json.gz")["world"]
    s=ex["rows"][0]["ov_pre"]
    hidden=dict(s,instances=["other"],seed=12,rng="fault",base_action=777)
    assert encode(hidden,1)==encode(s,1) and group(s)==group(hidden)
    bad=deepcopy(s)
    bad["deck"][0]["level"]+=1
    assert encode(bad,1)!=encode(s,1)
    count=0
    for r in ex["rows"]:
        encode(r["ov_pre"],r["ov_pre"]["act"])
        for c in r["ov"].get("candidates",[]):
            if c.get("projection"):
                encode(c["projection"],r["ov_pre"]["act"])
                count+=1
    test=read(JOB/"smoke/s03/callback.json.gz")
    trials=[v for row in test["model_requests"] for _,v in (row.get("preview") or [])]
    assert any(opportunity(v,.5)[1] for v in trials)
    archive=Archive(123,"D","build3","test")
    assert archive.choose() is None
    archive.admit(0,ex,0,None,None)
    for _ in range(50):
        selected=archive.choose()
        n=archive.nodes[selected["id"]]
        assert n.free() and not n.seen.intersection(selected["remaining"])
    rows=[]
    for seed in range(8):
        for stage in range(3):
            x=encode(ex["rows"][stage*38]["ov_pre"],stage+1)
            rows.append(dict(seed=seed,act=stage+1,features=x,labels={
                f"enemy-{j}":[.15+.2*stage,float(j<=stage)] for j in range(4)}))
    model=fit(rows)
    assert 0<=estimate(model,s,1)<=1
    try:
        evaluate(rows,model)
    except AssertionError:
        pass
    else:
        raise AssertionError("accepted a training ancestor")
    result=evaluate([dict(x,seed=99) for x in rows[:3]],model)
    assert result["stats"][0]["builds"]==3
    from rp_progress import Progress
    focus=Progress(123,"F","build3","test")
    focus.admit(0,ex,0,None,None)
    trials_f=[focus.choose() for _ in range(50)]
    assert any(t["source"]=="progress" for t in trials_f)
    assert all(t["remaining"] for t in trials_f)
    import rp_transfer as transfer
    transfer.PARENT,transfer.MODEL="D",model
    child=transfer.ChildArchive(123,"L","build3","test")
    child.admit(0,ex,0,None,None)
    assert all(0<=n.prior<=1 for n in child.nodes.values())
    print("pass: path, projection, isolation, open actions, model",count,len(trials))


def check_readback():
    from rp_readback import review
    plan=read(JOB/"plans/development4.json")
    home=JOB/"panels/development4"
    first=plan["seeds"][0]
    group=review(home,plan,first,"D")
    assert group["rows"] and any("training" in r for r in group["rows"])
    print("checked completed D readback",first,len(group["rows"]))


if __name__=="__main__":
    selftest()
    if sys.argv[1:]==["readback"]:
        check_readback()
