"""Post-hoc engineering probe of long-range credit from a real, failed continuation."""
from math import exp, log1p
import rp_run
import rp_readback
from rp_run import *
from rp_plan import FILES,caps


class Progress(Archive):
    def __init__(self,*args):
        super().__init__(*args)
        self.endings={}
        self.uses={}

    def admit(self,index,w,cut,profile,selected):
        stats=super().admit(index,w,cut,profile,selected)
        if w["status"]!="Death" or not w["settled"]:
            return stats
        last=w["settled"][-1]
        end=w["ov_end"]
        won=sum(bool(f["boss"] and f["win"]) for f in w["settled"])
        # Real progress is the main criterion. Preserve ties with healthy entrances
        # and long fights as a weak fallback, not as wins or labels.
        merit=.18*end["floor"]+1.6*won+2.6*last["entry"]/max(1,end["max"])
        merit+=.012*min(len(last["actions"]),60)
        path=[identity(self.seed,w["tape"][:r["step"]]) for r in w["rows"]
              if r["ov"]["kind"]!="fixed" and len(r["ov"]["candidates"])>=2]
        self.endings[index]=(merit,end["floor"],path)
        self.uses[index]=0
        return stats

    def choose(self):
        draw=self.rng.random()
        if draw>=.78 or not self.endings:
            return super().choose()
        # First select one of the best still-live trajectories. Then move its
        # divergence point backwards by a random distance (absolute floor band).
        options=[]
        for i,(merit,floor,path) in self.endings.items():
            if any(self.nodes[k].free() for k in reversed(path)):
                options.append((merit-.67*log1p(self.uses[i]),i))
        if not options:
            return super().choose()
        top=sorted(options,reverse=True)[:12]
        _,i=self.rng.choices(top,[exp(m) for m,_ in top])[0]
        merit,floor,path=self.endings[i]
        self.uses[i]+=1
        lo,hi=self.rng.choice([(0,2),(3,8),(3,8),(9,16)])
        free=[self.nodes[k] for k in path if self.nodes[k].free()]
        pool=[n for n in free if lo<=floor-n.floor<=hi] or free
        weights=[(1+n.health)/(1+n.attempts) for n in pool]
        node=self.rng.choices(pool,weights)[0]
        return dict(source="progress",draw=draw,id=node.path,origin=node.origin,step=node.step,
            remaining=node.free(),eligible=len(pool),weight=weights[pool.index(node)]/sum(weights),
            profiles=[],value=merit,attempts=node.attempts,failed_trial=i,lookback=[lo,hi])


def initialize():
    rp_run.Archive=Progress
    rp_readback.Archive=Progress


def main(name,mode):
    check()
    verify_backend()
    path=JOB/"plans"/(name+".json")
    home=JOB/"panels"/name
    code={f:sha(HERE/f) for f in FILES+("rp_progress.py","rp_readback.py")}
    if mode=="audit":
        cfg=read(path)
        assert cfg["code"]==code
        def reader_pool(**kwargs):
            return ProcessPoolExecutor(initializer=initialize,**kwargs)
        rp_readback.ProcessPoolExecutor=reader_pool
        rp_readback.audit(name,name,2)
        return
    assert mode=="run"
    seeds=[r["seed"] for r in read(JOB/"partitions.json")["groups"]["engineering"][:2]]
    cfg=dict(name=name,seeds=seeds,arms="F",version="build3",stream="progress-engineering",
        interval=1,draws=1,workers=2,budget=caps("F",512,850,2_000_000),
        until=END.timestamp()-1500,stamp=now().isoformat(),readouts=[144,480,850],primary=[],
        backend=pin(JOB/"build3/backend.json"),code=code,
        selection="post hoc first two engineering ancestors. Unprivileged fresh search with progress guidance")
    assert time.time()<cfg["until"]
    put(path,cfg)
    home.mkdir(exist_ok=False,parents=True)
    with ProcessPoolExecutor(max_workers=2,initializer=initialize) as pool:
        results=list(pool.map(rp_run.unit,[(home,cfg,s,"F") for s in seeds]))
    put(home/"complete.json",dict(plan=pin(path),results=results))


if __name__=="__main__":
    main(*sys.argv[1:])
