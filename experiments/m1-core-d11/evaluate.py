"""Confirmation is read after model selection. Inference never receives outcome fields."""
import time
from collections import Counter,defaultdict
import numpy as np
import torch
from common import *
from learn import Model,features,enemies,d1
from score import score,stats
def read_panel(split):
    rs=[];h=[];half=[];screen_counts=Counter();failure=Counter()
    for fn in sorted(E.glob(split+"-*.gz")):
        a=read(fn);enc=a["enc"];broad={r["id"] for r in a["broad"]};picked=set(a["chosen"])
        data=a["broad"]+[r for r in a["candidates"] if r["id"] in picked]
        lookup={r["id"]:j for j,r in enumerate(data)}
        full=np.zeros((len(data),193),int);hf=full.copy()
        for j,row in enumerate(a["labels"]):
            i=lookup[row["root"]]
            if row["status"] not in ("Victory","Defeat"):failure[row["status"]]+=1;continue
            k=0 if row["status"]=="Defeat" else data[i]["spec"]["hp"]-row["end"]+97
            full[i,k]+=1
            if j%2==0:hf[i,k]+=1
        for r in data:
            rs.append(r|dict(domain=a["domain"],stratum="broad" if r["id"] in broad else "stress"))
        h.extend(full);half.extend(hf)
        screen_counts["candidates"]+=len(a["candidates"]);screen_counts["eligible"]+=a["eligible"]
        screen_counts["selected"]+=len(a["chosen"])
    return rs,np.stack(h),np.stack(half),dict(screen_counts),dict(failure)

def grouped(rs,h,cat):
    g=defaultdict(list)
    for i,r in enumerate(rs):
        e=r["spec"]["encounter"];d=r["domain"];s=r["stratum"];risk=h[i,0]/max(h[i].sum(),1)
        names=[d,d+"/"+s,"enc/"+e,"enc/"+e+"/"+s,"source/"+r["source"],"theme/"+r["theme"],
               "risk/"+("low" if risk<.2 else "high" if risk>=.8 else "mid"),"act/"+str(r["spec"]["act"])]
        species={v["species"] for w in cat[e]["worlds"] for v in w}
        names.extend("species/"+d+"/"+s+"/"+k for k in species)
        cards={c["id"] for c in r["spec"]["deck"]}
        names.extend("cards/"+k for k,cs in previous.THEMES.items() if len(cards&set(cs.split()))>=2)
        for k in names:g[k].append(i)
    return g
def paired(diff,rs,idx,domain):
    blocks=defaultdict(list)
    for i in idx:
        key=rs[i]["family"] if domain=="A" else rs[i]["spec"]["encounter"]
        blocks[key].append(i)
    groups=list(blocks.values());rng=np.random.default_rng(9321)
    # A estimates root-weighted differences; B/C weight encounter identities equally.
    draws=rng.integers(len(groups),size=(2000,len(groups)))
    out={}
    for k in ("nll","death_brier","death_mae","severe_mae","w1"):
        v=diff[k];s=np.array([np.nansum(v[g]) for g in groups]);n=np.array([np.isfinite(v[g]).sum() for g in groups])
        if domain!="A":
            s=s/np.maximum(n,1);n=(n>0).astype(float)
        den=n[draws].sum(1);boot=s[draws].sum(1)/np.maximum(den,1)
        if n.sum():out[k]=[s.sum()/n.sum(),*np.quantile(boot[den>0],[.025,.975]).tolist()]
    return out

def main():
    start=time.perf_counter()
    records=[read(p) for p in E.glob("*-*-*-*-*.json") if p.name.startswith(("both-","id-","mechanism-"))]
    records=[r for r in records if not r["pilot"]]
    versions=defaultdict(list)
    for r in records:versions[(r["mode"],r["width"],r["n"],r["epochs"])].append(r)
    assert all(len(group)==2 for group in versions.values())
    best=min((k for k in versions if k[0]=="both"),key=lambda k:np.mean([r["curves"][-1][1] for r in versions[k]]))
    save(E/"selected.json",dict(development_choice=list(best),receipt=[r["key"] for r in versions[best]]))
    rs,h,half,screen,fail=read_panel("confirm");cat=read(E/"catalog.gz")["entries"]
    feats=tuple(torch.from_numpy(z) for z in features(rs));tables=enemies()
    groups=grouped(rs,h,cat);allrows={};pred={};report={}
    with torch.inference_mode():
        for r in records:
            ck=torch.load(E/(r["key"]+".pt"),weights_only=True)
            m=Model(r["width"],r["mode"],*tables);m.load_state_dict(ck["model"])
            z=m(*feats).double().exp().numpy();assert np.allclose(z.sum(1),1,atol=1e-6)
            pred[r["key"]]=z.astype(np.float32)
            rows=score(z,h);allrows[r["key"]]=rows;cal={}
            for d in ("A","B","C","A/broad","B/broad","C/broad","A/stress","B/stress","C/stress"):
                idx=np.array(groups[d]);bins=[]
                for j in range(10):
                    ix=idx[np.minimum(9,(z[idx,0]*10).astype(int))==j]
                    if len(ix):bins.append([j,len(ix),z[ix,0].mean(),(h[ix,0]/h[ix].sum(1)).mean()])
                cal[d]=bins
            report[r["key"]]=dict(metrics={k:stats(rows,g) for k,g in groups.items()},calibration=cal)
            for d in ("A","B","C"):
                for s in ("broad","stress"):
                    vs=[v for k,v in report[r["key"]]["metrics"].items() if k.startswith("species/"+d+"/"+s+"/")]
                    if vs:report[r["key"]]["metrics"][f"macro/{d}/{s}"]={k:float(np.mean(a)) if (a:=[v[k] for v in vs if v[k] is not None]) else None for k in vs[0]}
        old=d1.Distribution();old.load_state_dict(torch.load(D1/"evidence/broad-11.pt",weights_only=True))
        ref=old(*d1.encode(rs)).double().exp().numpy();allrows["frozen-D1"]=score(ref,h)
    def avg(k):
        return {m:np.mean([allrows[r["key"]][m] for r in versions[k]],axis=0) for m in allrows[versions[k][0]["key"]]}
    def diff(x,y):return {k:v-y[k] for k,v in x.items()}
    contrasts={}
    for lhs,rhs in [("both","id"),("mechanism","id"),("both","mechanism")]:
        delta=diff(avg((lhs,128,100000,8)),avg((rhs,128,100000,8)))
        contrasts[lhs+"-"+rhs]={tag:paired(delta,rs,groups[tag],tag[0]) for tag in ["A/broad","B/broad","C/broad","A/stress","B/stress","C/stress"]}
        for d in ("A","B","C"):
            for subset in ("risk/mid","source/synergy"):
                ix=sorted(set(groups[subset])&set(groups[d]))
                if ix:contrasts[lhs+"-"+rhs][d+"/"+subset]=paired(delta,rs,ix,d)
    idx=[i for i in groups["A/broad"] if rs[i]["spec"]["encounter"] in d1.ENCOUNTERS]
    oldcomp=paired(diff(avg(best),allrows["frozen-D1"]),rs,idx,"A")
    noise=score(half/np.maximum(1,half.sum(1,keepdims=True)),h-half);eligible=(half[:,1:].sum(1)>=10)&((h-half)[:,1:].sum(1)>=10)
    summary={}
    for k,ix in groups.items():
        info=dict(roots=len(ix),worlds=int(h[ix].sum()),eligible=int((h[ix,1:].sum(1)>=10).sum()),zero_alive=int((h[ix,1:].sum(1)==0).sum()))
        if "/" not in k or k[0:2] in ("A/","B/","C/"):
            sel=[i for i in ix if eligible[i]]
            info.update(half_death_mae=float(np.nanmean(noise["death_mae"][ix])),half_w1=stats(noise,sel)["w1"] if sel else None)
        summary[k]=info
    np.savez_compressed(E/"predictions.npz",hist=h,half=half,root=np.array([r["id"] for r in rs]),**pred)
    save(E/"confirmation.gz",dict(counts=summary,screen=screen,fail=fail,models=report,contrasts=contrasts,
         d1_overlap=dict(roots=len(idx),old=stats(allrows["frozen-D1"],idx),selected=stats(avg(best),idx),paired=oldcomp),
         seconds=time.perf_counter()-start))
if __name__=="__main__":main()
