"""Evaluate the frozen weights on the same REP-11C historical and independent panels."""
import collections,pickle,math
from contract import *
from dev import read_rows,learning,aggregate,natstats,model_from,PREP
import numpy as np
def evaluate():
    spec=read(OUT/"sealed.json")
    previous=read(prior.OUT/"development.json")
    out={}
    for key,old in [("A","B-XL@best"),("B","B-XL@32768")]:
        uid=spec["index"][key]["uid"];stats=previous[old]
        assets.verify(stats["predictions"]);out[uid]=dict(stats,source="REP-11C frozen predictions")
    old=read_rows(prior.OLD_CACHE,True)["dev"]+read_rows(prior.B_CACHE,True)["dev"]
    op=learning.dev_panel(old);oset={r[0] for r in old};del old
    assert len(oset)==8192 and len(op[3])==1081
    samples=[];labels=[]
    for first in range(prior.START,prior.START+196608,256):
        with (PREP/f"{first}.pkl").open("rb") as f:a,b=pickle.load(f)
        samples.extend(a);labels.extend(b)
    assert len(labels)==49150
    for uid,e in spec["unique"].items():
        if uid in out:continue
        m=model_from(assets.verify(e),"cuda")
        pn=learning.probability(m,op[0],"cuda");pc=learning.probability(m,op[2],"cuda")
        new=learning.probability(m,samples,"cuda")
        hist=aggregate(op,pn,pc,oset);hist["natural"]=natstats(op[0],op[1],pn)
        path=DATA/f"dev-predictions-{uid}.json.gz"
        save(path,dict(new=[[*r,float(p)] for r,p in zip(labels,new,strict=True)],old=[[*r,float(p)] for r,p in zip(op[1],pn,strict=True)],
            cf=[dict(world=w,boss=b,step=s,base=base,observed=ys,predicted=pc[i:i+len(ys)].tolist()) for w,b,i,ys,base,s in op[3]]))
        out[uid]=dict(historical=hist,independent=natstats(samples,labels,new),predictions=assets.entry(path),source="REP-11D")
        save(OUT/"development.json",out)
    save(OUT/"development.json",out)
    uids=spec["groups"]["confirm"]
    left=zipped(assets.verify(out[uids["C"]]["predictions"]))["new"]
    right=zipped(assets.verify(out[uids["A"]]["predictions"]))["new"]
    worlds=collections.defaultdict(list)
    for l,r in zip(left,right,strict=True):
        assert l[:-1]==r[:-1]
        w,_,_,_,y,a=l;b=r[-1]
        def bce(v):return -math.log(max(1e-7,v if y else 1-v))
        worlds[w].append((bce(a)-bce(b),(a-y)**2-(b-y)**2))
    assert len(worlds)==24575 and all(len(x)==2 for x in worlds.values())
    means=np.array([np.mean(v,axis=0) for v in worlds.values()]);summary={}
    for k,v in zip(["bce","brier"],means.T):
        mid=float(v.mean());half=1.96*float(v.std(ddof=1))/len(v)**.5
        summary[k]=dict(mean=mid,ci95=[mid-half,mid+half])
    save(OUT/"development-paired.json",dict(comparison="C minus A",worlds=len(worlds),metrics=summary))
if __name__=="__main__":evaluate()
