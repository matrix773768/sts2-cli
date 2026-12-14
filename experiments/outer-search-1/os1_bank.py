"""Finite continuation library. At most one valid switch into any fixed trajectory."""
from os1_run import *
from os1_audit import load
from os1_follow import rows
from os1_router import proposals,features,evaluate,Router
from os1_fit import table
from collections import Counter,defaultdict
import numpy as np


def library(tags):
    names=[]
    for tag in tags:
        for ref in read(JOB/"stages"/(tag+".json"))["plans"]:
            spec=read(open_pin(ref))['spec']
            names.append(spec["name"])
    return {k:read(open_pin(read(home(k)/"plan.json")["spec"]["model"])) for k in sorted(names)}


def menus(label,base,lo,n,tags):
    bank=library(tags)
    assert not any(p['method']=='router' for p in bank.values())
    values=table("complete")["table"]
    source=home(base)
    data=[]
    available=Counter()
    for seed in range(lo,lo+n):
        if seed%32==0:
            active()
        w,_,_=load(base,seed)
        frontier=set(bank)
        batches=[]
        for m in w.get("menus",[]):
            batch=[]
            for key,alt in proposals(m,bank,frontier):
                frontier.remove(key)
                t=m["step"]
                feat=features(m,key,alt,values)
                batch.append(dict(key=key,alt=alt,step=t,prefix=sig(w["tape"][:t]),root=sig(m),x=feat))
                available[key]+=1
            if batch:
                batches.append(batch)
            if not frontier:
                break
        data.append([seed,batches])
    save(JOB/"bank"/(label+".json.gz"),dict(base=base,plan=pin(source/"plan.json"),
        data=data,library=bank,values=values,available=available))
    print(label,available,flush=True)


def paired(meta):
    candidates=meta['library']
    a=rows(meta['base'])
    b={key:rows(key) for key in candidates}
    frames=[]
    counters=Counter()
    for seed,batches in meta['data']:
        if not a[seed]['ok'] or any(not v[seed]['ok'] for v in b.values()):
            counters["unresolved"]+=1
            continue
        lookup={r['key']:r for batch in batches for r in batch}
        for key,v in b.items():
            row=v[seed]
            if key in lookup:
                r=lookup[key]
                x=row["first"]
                assert [x["root"],x["first"],x["alt"],x["prefix"]]==[r["root"],r["step"],r["alt"],r["prefix"]]
                r["d"]=[row[m]-a[seed][m] for m in ("win","reach","act1")]
                counters["valid_switch"]+=1
            else:
                assert not row['overrides'] and a[seed]['tape']==row['tape'] and a[seed]['win']==row['win']
                counters["same"]+=1
        frames.append((seed,batches))
    return frames,counters


def materialize(frames):
    fs={}
    inputs=[]
    for i,(seed,batches) in enumerate(frames):
        for batch in batches:
            for r in batch:
                for key in r['x']:
                    fs.setdefault(key,len(fs))
                r['index']=len(inputs)
                inputs.append((i,r))
    x=np.zeros((len(inputs),len(fs)))
    for j,(_,r) in enumerate(inputs):
        for key,val in r['x'].items():
            x[j,fs[key]]=val
    y=np.array([r['d'] for i,r in inputs],float)
    fold=np.array([int(sig(["OS1/fold",frames[i][0]])[:8],16)%5 for i,r in inputs])
    return fs,x,y,fold


def outcome(frames,scores,threshold):
    result=Counter()
    for seed,batches in frames:
        for batch in batches:
            r=max(batch,key=lambda r:scores[r['index']])
            if scores[r['index']]>threshold:
                result.update(switch=1,gain=int(r["d"][0]>0),loss=int(r["d"][0]<0),
                    net=r["d"][0],reach=r["d"][1],act1=r["d"][2])
                break
    return dict(result)


def train(label):
    source=JOB/"bank"/(label+".json.gz")
    meta=read(source)
    frames,counters=paired(meta)
    fs,x,y,fold=materialize(frames)
    print('coverage',len(frames),counters,'matrix',x.shape,flush=True)
    results=[]
    for obj,target in [('win',y[:,0]),('mixed',y@np.array([1.,.15,.08]))]:
        for penalty in [80,400]:
            oof=np.zeros(len(x))
            for f in range(6):
                train=fold!=f
                gram=x[train].T@x[train]
                normal=x[train].T@target[train]
                w=np.linalg.solve(gram+np.eye(gram.shape[0])*penalty,normal)
                if f<5:
                    oof[~train]=x[~train]@w
            weights={key:float(w[i]) for key,i in fs.items()}
            name=f"{label}-{obj}-{penalty}"
            for gate in (0.,.01,.025,.04):
                results.append(dict(name=name,threshold=gate,**outcome(frames,oof,gate)))
            policy=dict(method="router",library=meta['library'],weights=weights,values=meta['values'],
                threshold=0.,source=pin(source),label=name,target=obj,penalty=penalty)
            fixed(JOB/"bank"/(name+".json"),policy)
    fixed(JOB/"bank"/(label+"-fit.json"),dict(results=results,counts=counters,valid=len(frames),
        training=[pin(JOB/"audits"/(k+".json.gz")) for k in sorted(meta['library'])]))
    print('OOF',[(r["name"],r["threshold"],r.get("net",0),r.get("switch",0)) for r in results],flush=True)


if __name__=="__main__":
    if sys.argv[1]=="menus":
        menus(sys.argv[2],"dev-raw",3250100000,768,sys.argv[3:])
    else:
        train(sys.argv[2])
