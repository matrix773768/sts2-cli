"""Out-of-sample B stochastic deployment calibration under the natural visitation distribution."""
from stats import *
def evaluate():
    worlds=defaultdict(dict);status=Counter()
    keys=("value","return","bias","observations")
    for r in rows("stochastic"):
        if r["arm"]!="BB":continue
        status[r["status"]]+=1
        if r["status"] not in ("Death","Victory"):continue
        trace=r["trace"];v=np.array([x[3] for x in trace])
        g=np.cumsum([x[5] for x in reversed(trace)])[::-1]
        combat=np.array([x[6] for x in trace])
        masks={"opening":np.arange(len(v))==0,"all":np.ones(len(v),dtype=bool),"combat":combat,"outside":~combat}
        # Fixed cut points in REP-4A.1 reward units; no return used in assignment.
        edges=[-np.inf,0,.01,.02,.03,.04,.05,np.inf]
        for lo,hi in zip(edges,edges[1:]):masks[f"{lo}..{hi}"]=(v>=lo)&(v<hi)
        for tag,sel in masks.items():
            if sel.any():worlds[tag][r["seed"]]=(v[sel].mean(),g[sel].mean(),(v-g)[sel].mean(),int(sel.sum()))
    result={}
    for tag,z in worlds.items():
        values=np.array(list(z.values()))
        result[tag]=dict(worlds=len(z),observations=int(values[:,-1].sum()),
            visit_weighted=table(keys[:3],values[:,:3],weights=values[:,-1]),
            world_weighted=table(keys[:3],values[:,:3]))
    save(HERE/"onpolicy.json",dict(status=status,groups=result))
if __name__=="__main__":evaluate()
