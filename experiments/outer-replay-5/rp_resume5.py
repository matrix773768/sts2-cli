"""Reconstruct only a failed, checkpointed H search after its original future has exited."""
from rp_expand5 import *
from rp_pool5 import put5

def resume(seeds):
    spec=assignment()
    assert spec["tag"]=="supplement" and spec["enabled"] is False
    for k,h in spec["files"].items():
        assert sha(HERE/k)==h
    gate(2400000000)
    verify_backend()
    todo=[]
    faults=[]
    assert 1<=len(set(seeds))==len(seeds)<=spec["workers"]
    for seed in seeds:
        assert {"seed":seed,"arm":"H"} in spec["assign"]
        h=JOB/"study"/spec["tag"]/"H"/str(seed)
        assert not (h/"complete.json").exists()
        last=sorted((h/"faults").glob("*.json"))[-1]
        t=read(last)
        assert t["task"]==[spec["tag"],"H",seed]
        assert "PermissionError" in t["error"] and "meter.json" in t["error"]
        assert "gate(500000000)" in t["error"]
        evidence=sorted(h.glob("*.receipt.json"))
        assert evidence and last.stat().st_mtime_ns>=evidence[-1].stat().st_mtime_ns
        faults.append(dict(error=pin(last),last=pin(evidence[-1]),n=len(evidence),charged=read(evidence[-1])["end"]))
        todo.append(tuple(t["task"]))
    print("continuation",seeds,[(v["n"],v["charged"]) for v in faults],flush=True)
    lock=put5(JOB/"future"/f"continued-{time.time_ns()}.json.gz",dict(assignment=pin(LOCKED),faults=faults,
        jobs=todo,time=now().isoformat(),domain=sha(HERE/"domain5.py")))
    refs=collect(start,todo,len(todo),"continuation",new_search=True)
    print(put5(JOB/"future"/f"restored-{time.time_ns()}.json.gz",dict(plan=lock,files=refs)))


if __name__=="__main__":
    resume([int(s) for s in sys.argv[1:]])
