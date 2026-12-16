"""Joint hot intervention on RP3 H. Every spawned process imports the same patched TinkerTime bindings."""
from domain12 import *
from rp_pool12 import poolmap,PLAN,RULE,put5
import rp_cycle3 as cycle
from rp_evolve import Population,Variation,Archive,token_key,GROWTH,allele,receipt,candidates,sqrt
import rp_evolve

class Hot(Population):
    def select(self):
        rng=self.rng
        total=sum(self.time.values())
        share=(.30,.53,.68)[self.top]
        # No catch-up burst when a new stage is found. Broad rollout remains active.
        evolve=self.parents and total>=45 and rng.random()<max(.12,min(.82,
               share+.8*(share-self.time["evolve"]/max(1,total))))
        if not evolve:
            return Archive.choose(self)
        channel=rng.choices(["progress","resources","distinct","recent","recover"],
                            [20,15,35,15,15])[0]
        keys=list(self.parents)
        recent=keys[-28:]
        def utility(i):
            p=self.parents[i]
            if channel=="distinct":
                val=.27*p["terminal"]+.85/sqrt(self.groups[p["build"]])
            elif channel=="resources":
                val=p["stage"]+.37*p["terminal"]+.74*p["resource"]+.22*p["z"]
            elif channel=="recover":
                val=.30*p["terminal"]+.66*p["regress"]+.36*p["resource"]
            elif channel=="recent":
                val=.46*p["terminal"]+.74*(i in recent)+.28*p["z"]
            else:
                val=p["quality"]+.14*p["resource"]
            return val-.12*sqrt(self.draws[i])+rng.gauss(0,.40)
        best=sorted(keys,key=utility,reverse=True)
        for i in best:
            p=self.parents[i]
            nodes=[self.nodes[k] for k in p["nodes"] if self.nodes[k].free()]
            if not nodes:
                continue
            acts=sorted({n.act for n in nodes})
            prior=[(.32,.47,.21),(.17,.28,.55),(.09,.17,.74)][p["terminal"]]
            act=rng.choices(acts,[(.5*prior[k-1]+1/6) for k in acts])[0]
            live=[n for n in nodes if n.act==act]
            weights=[(2.0 if n.kind in ("card","shop","smith") else 1.)/(1+n.attempts)**.6 for n in live]
            n=rng.choices(live,weights)[0]
            donor=None
            if rng.random()<.24:
                pool=[j for j in best[:18] if self.parents[j]["build"]!=p["build"]]
                if pool:
                    donor=rng.choice(pool)
            self.draws[i]+=1
            mutation,card=rng.choice([(0.,.07),(.07,.17),(.17,.34),(.34,.50)])
            return dict(id=n.path,origin=i,step=n.step,remaining=n.free(),source="evolve",
                channel=channel,donor=donor,mutation=mutation,card_hot=card,
                attempts=n.attempts,share=share,eligible=len(live),conditional_weight=weights[live.index(n)]/sum(weights))
        return Archive.choose(self)


class HotVariation(Variation):
    def __call__(self,req):
        if not self.genetic:
            return super().__call__(req)
        step=req["step"]
        state=req["public"]
        menu=req["decision"]
        k=menu["kind"]
        ix=(state["act"],state["floor"],k)
        key=token_key(state,k,self.counts.count(ix))
        self.counts+=ix,
        if step<self.cut:
            return receipt(req,self.prefix[step],reason="prefix")
        if step==self.cut:
            return receipt(req,self.rng.choice(self.selected["remaining"]),reason="unused")
        base=menu["base"]
        if k not in GROWTH or len(menu["candidates"])<2:
            return receipt(req,base,reason="reference")
        use_mate=self.other.get(key) and self.rng.random()<.45
        wanted=(self.other if use_mate else self.plan).get(key)
        chosen=base
        reason="unmatched"
        if wanted:
            matches=[x["id"] for x in menu["candidates"] if allele(k,x,state,req["offers"])==wanted]
            if len(matches)==1:
                chosen=matches[0]
                reason="cross" if use_mate else "inherit"
        if self.rng.random()<self.selected["card_hot" if k=="card" else "mutation"]:
            chosen=self.rng.choice([j for j in candidates(menu) if j!=chosen])
            reason="mutate"
        return receipt(req,chosen,reason=reason,reference=base,gene=key,want=wanted)

def runpair(task):
    tag,hot,seed=task
    assert rp_evolve.allele is allele
    cycle.Population,cycle.Variation=(Hot,HotVariation) if hot else (Population,Variation)
    prior=cycle.check
    cycle.check=gate
    try:
        r=cycle.worker((tag,'H',seed))
        x=read(open_pin(r))
        rows=[read(open_pin(t)) for t in x['receipts']]
        evolved=[t for t in rows if t['inside'] and t['source']=='evolve']
        return dict(arm=tag,seed=seed,ref=r,n=len(rows),cpu=x['spent'],evolution=sum(t['tree'] for t in evolved),
                    inside=sum(t['inside'] for t in rows),evolved=len(evolved),reason=x['reason'])
    finally:
        cycle.check=prior
        cycle.Population,cycle.Variation=Population,Variation

if __name__=='__main__':
    pilot=sys.argv[1]=='pilot'
    cert={} if pilot else read(RULE)
    count,cap=(4,120) if pilot else (cert['pairs'],cert['cap'])
    until=LOCK if pilot else DATA
    seeds=read(PLAN)['order']['pilot' if pilot else 'train'][:count]
    jobs=[]
    for hot in [False,True]:
        tag=sys.argv[1]+('-hot' if hot else '-h')
        path=JOB/'study'/tag/'plan.json'
        cfg=dict(stream='rp12-v3-'+tag,cap=cap,cutoff=until.timestamp()-60,warm={},seeds=seeds,
              arm=tag,code=sha(Path(__file__)),policy=sha(POLICY),partition=pin(PLAN))
        if not path.exists():put5(path,cfg)
        assert read(path)==cfg
        jobs.extend((tag,hot,s) for s in seeds)
    jobs.sort(key=lambda t:(seeds.index(t[-1]),t[1]))
    stats=[]
    start=time.time()
    for x in poolmap(runpair,jobs,int(sys.argv[2]),until,4,2300000000):
        print(x['arm'],x['seed'],x['n'],x['cpu'],x['evolved'],x['evolution'],flush=True)
        stats.append(x)
    put5(JOB/'study'/(sys.argv[1]+'.json'),dict(wall=time.time()-start,rows=stats))
