"""Freeze a public policy and roster before launching a FULL comparison."""
from os1_env import *


def home(name):
    assert name.replace("-","").isalnum() and name.isascii()
    return JOB/"panels"/name


def plan(name,first,n,policy=None,arm="all",workers=14,gates=None):
    active()
    folder=home(name)
    mode="legacy" if policy is None else "eval"
    if policy is not None:
        fixed(JOB/"models"/(name+".json"),policy)
    spec=dict(name=name,mode=mode,model=None if policy is None else pin(JOB/"models"/(name+".json")),
              arm=arm,roots=[],width=1,depth=1)
    assert 3250000000<=first<first+n<=3260000000
    seeds=list(range(first,first+n))
    if gates is not None:
        assert arm in ("later","first")
        seeds=[s for s in seeds if str(s) in gates]
    sources=["os1_worker.py","os1_policy.py"]
    if policy and policy["method"] not in ("identity","table","skip"):
        sources.append("os1_extensions.py")
    if policy and policy["method"]=="adapter":
        sources.extend(["os1_adapter.py",*policy.get("dependencies",[])])
        assert all(Path(p).name==p and p.startswith("os1_") for p in sources)
    if policy and policy["method"]=="router":
        sources.extend(["os1_router.py","os1_dynamic.py","os1_adapter.py"])
    code={p:sha256((HERE/p).read_bytes()).hexdigest() for p in sources}
    fixed(folder/"plan.json",dict(spec=spec,seeds=seeds,code=code,workers=workers,gates=gates or {},
        assigned=[first,n]))


def run(name):
    active()
    with exclusive("run-"+name):
        folder=home(name)
        p=read(folder/"plan.json")
        if not (folder/"result.json").exists():
            assert not list(folder.glob("*failure.json"))
            for k,v in p["code"].items():
                assert sha256((HERE/k).read_bytes()).hexdigest()==v
            verify_backend()
            job("os1_dynamic" if "os1_dynamic.py" in p["code"] else "os1_worker",[name],name)
        result=read(folder/"result.json")
        assert result["plan"]==pin(folder/"plan.json") and result["families"]==len(p["seeds"])
        return result


def one(name,first,n,policy=None,**kwargs):
    plan(name,first,n,policy,**kwargs)
    return run(name)


if __name__=="__main__":
    if sys.argv[1]=="pilot":
        for label,policy in [("raw",None),("identity",dict(method="identity")),("skip",dict(method="skip"))]:
            one("pilot-"+label,3250000000,48,policy)
    elif sys.argv[1]=="legacy":
        one(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
    else:
        for name in sys.argv[1:]:
            run(name)
