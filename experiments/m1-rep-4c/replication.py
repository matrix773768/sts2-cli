"""Independent policy draws for the four discovery reversals. Fixed worlds stay fixed."""
from stats import *
def replicate():
    roots=read(HERE/"roots.json")["actions"];discovery=read(HERE/"counterfactual.json")["roots"]
    selected={}
    for r in discovery:
        b,f=[r["differences"][a] for a in ("BB","FF")]
        if b and f and ((b["q"][1]>0 and f["q"][2]<0) or (f["q"][1]>0 and b["q"][2]<0)):
            selected[r["id"]]=int(np.sign(b["q"][0]))
    assert selected=={30:-1,51:-1,64:-1,65:1}
    jobs=[]
    for rid in selected:
        root=roots[rid]
        for rep in range(128):
            for arm in ("BB","FF"):
                for action in root["ids"]:
                    jobs.append(dict(seed=root["seed"],arm=arm,prefix=root["prefix"],sample=True,rng=742000000+rid*1000+rep,forced=action,root_id=rid,rep=rep,compact=True))
    stage("replication",jobs)
    runs=defaultdict(dict);statuses=defaultdict(Counter)
    for r in rows("replication"):
        key=r["root_id"],r["arm"],r["forced"]
        assert r["trace"][0][0]==r["forced"]
        statuses[key][r["status"]]+=1
        if r["status"] in ("Death","Victory"):runs[key][r["rep"]]=r["reward"]
    out=[]
    for rid,sign in selected.items():
        row=dict(id=rid,discovery_B_direction=sign,arms={})
        for arm,direction in (("BB",sign),("FF",-sign)):
            x,y=roots[rid]["ids"];a,b=runs[rid,arm,x],runs[rid,arm,y]
            common=sorted(a.keys()&b.keys());delta=np.array([a[k]-b[k] for k in common])
            rng=np.random.default_rng(420912);bs=[]
            for _ in range(100):bs.extend(delta[rng.integers(0,len(delta),(1000,len(delta)))].mean(1))
            lo,hi=np.quantile(bs,[.05/16,1-.05/16])
            row["arms"][arm]=dict(pairs=len(delta),mean=float(delta.mean()),family_interval=[lo,hi],direction_confirmed=bool(lo>0 if direction>0 else hi<0),status=[statuses[rid,arm,x],statuses[rid,arm,y]])
        out.append(row)
    save(HERE/"replication.json",dict(reps=128,bootstrap_draws=100000,interval_level=1-.05/8,roots=out))
if __name__=="__main__":replicate()
