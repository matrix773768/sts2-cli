"""Small fixed replay of B's components within the already released interim panel."""
from rollouts import *
from build_gate_diag import BEXE
from host import job_cpu
from statistics import mean
from statistics_value import clustered

SWITCHES={
    "shadow":dict(diag_no_active=True,diag_no_commit=True),
    "reveal":dict(diag_no_commit=True),
    "refund":dict(diag_no_commit=True,diag_no_charge=True),
}
class GateScorer(Scorer):
    def __init__(self,cfg,flags):
        super().__init__(ASSET/cfg["checkpoint"]["path"],cfg["reveal_margin"],cfg["order_margin"])
        self.flags=flags
    def policy(self,arm):
        _,outer,value,organizer=super().policy(arm)
        return BEXE,outer,value,organizer
    def run(self,arm,requests,*a,**kw):
        return super().run(arm,[dict(q,**self.flags) for q in requests],*a,**kw)

def init(cfg):
    global conf
    conf=cfg

def block(task):
    label,mode,first,num=task
    global resources
    if "resources" not in globals():resources={}
    if label not in resources:resources[label]=GateScorer(conf,mode)
    run_block("B",first,num,"diagnosis-gate-"+label,resources[label],32)

def read_worlds(stage,arm,start,n):
    result=[]
    for i in range(start,start+n,4):
        part=p.load(RAW/stage/arm/f"{i}.json.gz")
        assert part["native_verified"]
        for w in part["rows"]:
            result.append(dict(world=w["world"],clear=w["clear"],reached=w["reached"],loss=w["loss"],potions=w["potions"],
                status=w["status"],hash=w["hash"],cost=w["cost"],tape=w["actions"]))
    assert [r["world"] for r in result]==list(range(start,start+n))
    return result

def main():
    start=4291400000;n=256
    pause=read(OUT/"diagnostic-pause-index.json.gz");assert start+n<=pause["untouched_seed_reservation"][0]
    cfg=read(OUT/"protocol.json")["policy"]
    existing="independent-act-capped-replay";rows={k:read_worlds(existing,k,start,n) for k in ("A","B")}
    costs={}
    jobs=multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(8,mp_context=jobs,initializer=init,initargs=(cfg,)) as pool:
        check=[("parity",{},i,4) for i in range(start,start+24,4)]
        list(pool.map(block,check))
        check=read_worlds("diagnosis-gate-parity","B",start,24)
        assert [(r["hash"],r["status"],r["tape"],r["cost"].get("active_reveal",0)) for r in check]==[(r["hash"],r["status"],r["tape"],r["cost"].get("active_reveal",0)) for r in rows["B"][:24]]
        for label,flags in SWITCHES.items():
            t=time.perf_counter();c=job_cpu()
            work=[(label,flags,i,4) for i in range(start,start+n,4)]
            list(pool.map(block,work))
            costs[label]=dict(wall=time.perf_counter()-t,cpu=job_cpu()-c)
            rows[label]=read_worlds("diagnosis-gate-"+label,"B",start,n)
            print(label,sum(v["clear"] for v in rows[label]),flush=True)
    pairs={}
    for a,b in [("A","B"),("A","shadow"),("shadow","reveal"),("reveal","refund"),("reveal","B")]:
        x,y=rows[a],rows[b]
        pairs[b+"-"+a]=dict(clear=clustered([r["world"] for r in x],[z["clear"]-r["clear"] for r,z in zip(x,y)]),
             loss=clustered([r["world"] for r in x],[z["loss"]-r["loss"] for r,z in zip(x,y)]))
    summary={}
    for k,v in rows.items():
        stat=sum((Counter(r["cost"]) for r in v),Counter())
        summary[k]=dict(clear=sum(r["clear"] for r in v),reached=sum(r["reached"] for r in v),potions=mean(r["potions"] for r in v),statuses=Counter(r["status"] for r in v),cost=dict(stat))
    path=RAW/"diagnosis-gate-aggregate.json.gz";write(path,rows)
    write(OUT/"diagnostic-gate-ablations.json",dict(worlds=n,first=start,parity_worlds=24,switches=SWITCHES,arms=summary,pairs=pairs,
        cost=costs,artifact=bindings(path),exe=bindings(BEXE),scope="Already viewed first 256 interim worlds. Native replay validates each variant. Development diagnosis only."))
if __name__=="__main__":main()
