"""Post-fit error localization and matched-risk ranking on the confirmation panel."""
from collections import Counter,defaultdict
import time
import numpy as np
from data import E,THEMES,gzip,json,read,save
from score import score,stats

def species(tag):
    ids=set()
    with gzip.open(E/(tag+".jsonl.gz"),"rt") as f:
        for line in f:
            for k,_ in json.loads(line).get("enemies",[]):ids.add(k)
    return ids

def main():
    start=time.perf_counter();roots=read(E/"confirm-roots.gz");pred=read(E/"confirm-predictions.gz")
    hist=np.array(pred["hist"]);n=hist.sum(1);d=hist[:,0]/n
    p=np.array(pred["probs"]["broad-11"]);err=score(p,hist)
    g=defaultdict(list)
    for i,r in enumerate(roots):
        cards=Counter(c["id"] for c in r["spec"]["deck"])
        for theme,keys in THEMES.items():
            if len(set(keys.split())&cards.keys())>=2:g[theme].append(i)
    order=np.argsort(-abs(p[:,0]-d))[:8]
    worst=[dict(id=int(i),source=roots[i]["source"],family=roots[i]["family"],encounter=roots[i]["spec"]["encounter"],
                hp=roots[i]["spec"]["hp"],n=int(n[i]),pred=p[i,0],obs=d[i]) for i in order]
    pairs=[]
    for i,r in enumerate(roots):
        s=r["spec"]
        for j,t in enumerate(roots[:i]):
            u=t["spec"]
            if (s["encounter"]==u["encounter"] and abs(s["hp"]-u["hp"])<=8 and r["family"]!=t["family"] and abs(d[i]-d[j])>=.15):
                pairs.append((i,j))
    ranking={}
    for k,probs in pred["probs"].items():
        pd=np.array(probs)[:,0]
        cmp=[np.sign((pd[i]-pd[j])*(d[i]-d[j])) for i,j in pairs]
        ranking[k]=dict(pairs=len(cmp),concordance=float(np.mean((np.array(cmp)+1)/2)) if cmp else None)
    # Same held-out encounter set, with actual roster novelty checked separately.
    train=species("broad");ood=species("ood")
    save("diagnostics.json",dict(seconds=time.perf_counter()-start,worst=worst,
        mechanisms={k:dict(n=len(v),**stats(err,v)) for k,v in g.items()},ranking=ranking,
        heldout_species=sorted(ood-train),shared_species=sorted(ood&train)))
if __name__=="__main__":main()
