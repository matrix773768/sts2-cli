"""One separately accounted engineering diagnosis. Never part of development, fitting or holdout."""
import rp_run
import rp_archive
import rp_readback
from rp_run import *
from rp_plan import FILES,caps
from math import log1p

SEED=1692417282


class FrontierNode(rp_archive.Node):
    tail_credit=0.
    def value(self):
        return super().value()+self.tail_credit


class Rescue(Archive):
    def admit(self,index,w,cut,profile,selected):
        result=super().admit(index,w,cut,profile,selected)
        if w["status"]!="Death" or not w["settled"] or w["settled"][-1]["boss"]!=4:
            return result
        last=w["settled"][-1]
        # Increase the weight on the five most recent branching menus that actually led
        # to the second final boss. Coverage and diversity continue to sample globally.
        turn=[r for r in w["rows"] if r["ov_pre"]["act"]==3 and len(r["ov"].get("candidates",[]))>1]
        for r in turn[-5:]:
            node=self.nodes[identity(self.seed,w["tape"][:r["step"]])]
            node.tail_credit=max(node.tail_credit,6+min(2,last["entry"]/30))
        return result


def init():
    rp_archive.Node=FrontierNode
    rp_run.Archive=Rescue
    rp_readback.Archive=Rescue


def diagnose(name):
    check()
    init()
    verify_backend()
    cfg=dict(name=name,seeds=[SEED],arms="E",version="build3",stream="stress",interval=1,draws=1,
        workers=1,budget=caps("E",384,600,1500000),until=END.timestamp()-3600,stamp=now().isoformat(),
        backend=pin(JOB/"build3/backend.json"),code={f:sha(HERE/f) for f in FILES+("rp_frontier.py",)},
        selection="engineering seed chosen after observed second-boss death",readouts=[80,240,600],primary=[])
    path=JOB/"plans"/(name+".json")
    home=JOB/"panels"/name
    put(path,cfg)
    home.mkdir(exist_ok=False,parents=True)
    try:
        ref=rp_run.unit((home,cfg,SEED,"E"))
        assert ref
        put(home/"complete.json",dict(plan=pin(path),results=[ref]))
    finally:
        rp_run.close()
    def reader_pool(**kwargs):
        return ProcessPoolExecutor(initializer=init,**kwargs)
    rp_readback.ProcessPoolExecutor=reader_pool
    rp_readback.audit(name,name,1)


if __name__=="__main__":
    diagnose(sys.argv[1])
