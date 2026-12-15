"""Paired incremental transfer test. A parent and one model-guided child, each with empty memory."""
from rp_env import *
from rp_run import put, ProcessPoolExecutor,as_completed
import rp_archive
import rp_run
import rp_readback
from rp_model import estimate,order
from rp_plan import FILES,caps
from rp_worlds import partitions

TRANSFER=FILES+("rp_model.py","rp_transfer.py","rp_fit.py","rp_readback.py")
PARENT=None
MODEL=None


class GuidedNode(rp_archive.Node):
    prior=None

    def value(self):
        score=super().value()
        if self.profiles or self.prior is None:
            return score
        return score+3.5*(self.prior-.5)


class ChildArchive(rp_archive.Archive):
    def __init__(self,seed,arm,version,stream):
        self.learned=arm=="L"
        super().__init__(seed,PARENT if self.learned else arm,version,stream)

    def admit(self,index,w,cut,profile,selected):
        result=super().admit(index,w,cut,profile,selected)
        if self.learned:
            for row in w["rows"]:
                if row["step"]<cut or row["ov"]["kind"]=="fixed":
                    continue
                n=self.nodes[rp_archive.identity(self.seed,w["tape"][:row["step"]])]
                n.prior=estimate(MODEL,row["ov_pre"],n.act)
        return result

    def rank(self,menu,act,ids):
        if not self.learned or menu["kind"] not in ("card","smith"):
            return super().rank(menu,act,ids)
        return order(MODEL,menu,act,ids)


def initialize(cfg):
    # Process-local substitution in this study only. Both arms use the frozen RP0 loop.
    global PARENT,MODEL
    PARENT=cfg["parent"]
    MODEL=rp_readback.decode(cfg["model"])
    assert not set(MODEL["counts"]).intersection(map(str,cfg["seeds"]))
    rp_archive.Node=GuidedNode
    rp_run.Archive=ChildArchive
    rp_readback.Archive=ChildArchive


def choose_parent(name):
    stats={}
    for arm in ("D","E"):
        counts=[]
        for seed in read(JOB/"plans"/(name+".json"))["seeds"]:
            path=JOB/"panels"/name/arm/str(seed)/"result.json"
            result=read(path) if path.exists() else {}
            if not result.get("receipts"):
                counts.append((0,480))
                continue
            row=rp_readback.decode(result["receipts"][-1])
            solved=row["status"]=="Victory" and row["inside"]
            counts.append((int(solved),row["cpu"] if solved else 480))
        stats[arm]=[sum(x for x,_ in counts),sum(t for _,t in counts)]
    return max(stats,key=lambda a:(stats[a][0],-stats[a][1],a=="D")),stats


def freeze(source,name,model_tag,limit,workers):
    check()
    assert (JOB/"audit"/(source+".json.gz")).exists()
    parent,stats=choose_parent(source)
    arms="A"+parent+"L"
    panel=JOB/"partitions.json"
    assert read(panel)["groups"]==partitions()
    seeds=[r["seed"] for r in partitions()["holdout"]]
    weight=JOB/"models"/model_tag/"weights.json.gz"
    assert read(weight)["source"]==pin(JOB/"panels"/source/"complete.json")
    assert not set(read(weight)["counts"])&set(map(str,seeds))
    until=END.timestamp()-900
    assert 30<=limit<=max(30,(until-time.time()-75)*.36) and 2<=workers<=10
    version="build3"
    cfg=dict(name=name,version=version,seeds=seeds,arms=arms,workers=workers,stream="holdout-v1",
        parent=parent,selection=stats,draws=1,interval=3,split="holdout",partition=pin(panel),
        budget=caps(arms,512,limit,2_000_000),until=until,stamp=now().isoformat(),
        backend=pin(JOB/version/"backend.json"),code={f:sha(HERE/f) for f in TRANSFER},model=pin(weight),
        readouts=sorted({k for k in [32,72,144,288,480,limit] if k<=limit}),
        unit="worker and native CPU seconds through FULL and payload fsync",mixture=[.5,.3,.2],
        primary=[f"{parent}:L@{limit}"])
    print(parent,stats,put(JOB/"plans"/(name+".json"),cfg))


def execute(name,audit=False):
    path=JOB/"plans"/(name+".json")
    cfg=read(path)
    check()
    verify_backend()
    assert cfg["backend"]==pin(JOB/cfg["version"]/"backend.json")
    assert cfg["code"]=={f:sha(HERE/f) for f in TRANSFER}
    assert cfg["partition"]==pin(JOB/"partitions.json")
    assert cfg["seeds"]==[r["seed"] for r in read(JOB/"partitions.json")["groups"][cfg["split"]]]
    home=JOB/"panels"/name
    if audit:
        # Give the independent reader the same frozen scheduler class and weights.
        def reader_pool(**kwargs):
            return ProcessPoolExecutor(initializer=initialize,initargs=(cfg,),**kwargs)
        rp_readback.ProcessPoolExecutor=reader_pool
        rp_readback.audit(name,name,4)
        return
    assert time.time()<cfg["until"]
    home.mkdir(exist_ok=False,parents=True)
    items=[(home,cfg,seed,arm) for seed in cfg["seeds"] for arm in cfg["arms"]]
    results=[]
    with ProcessPoolExecutor(max_workers=cfg["workers"],initializer=initialize,initargs=(cfg,)) as pool:
        for f in as_completed([pool.submit(rp_run.unit,item) for item in items]):
            results.append(f.result())
    put(home/"complete.json",dict(plan=pin(path),results=results))


if __name__=="__main__":
    if sys.argv[1]=="freeze":
        freeze(*sys.argv[2:5],int(sys.argv[5]),int(sys.argv[6]))
    elif sys.argv[1] in ("run","audit"):
        execute(sys.argv[2],sys.argv[1]=="audit")
    else:
        raise ValueError(sys.argv)
