"""Ancestor-paired inference. Choice and treatment at each first fork are fixed."""
from os1_follow import *
import math
import numpy as np


def mcnemar(plus,minus):
    n=plus+minus
    if not n:
        return 1.
    return min(1.,2*sum(math.comb(n,i) for i in range(min(plus,minus)+1))/(1<<n))


def bootstrap(mat,seed=161209,b=20000):
    mat=np.asarray(mat,float)
    gen=np.random.default_rng(seed)
    out=[]
    for start in range(0,b,250):
        ix=gen.integers(0,len(mat),size=(min(250,b-start),len(mat)),dtype=np.int32)
        out.append(mat[ix].mean(axis=1))
    return np.column_stack((mat.mean(axis=0),np.percentile(np.concatenate(out),[2.5,97.5],axis=0).T)).tolist()


def bit(z,key='win'):
    return z[key] if z and z["ok"] else None


def details(rowset):
    ok=[r for r in rowset if r and r["ok"]]
    stats={k:sum(r[k] for r in ok) for k in ('win','reach','act1','overrides','skips','deck','fights')}
    return dict(n=len(rowset),effective=len(ok),**stats,switched=sum(r["overrides"]>0 for r in ok),
        boss_rate=stats['win']/stats['reach'] if stats["reach"] else None,rate=stats['win']/len(ok) if ok else None)


def paired(xs,ys):
    complete=[(x,y) for x,y in zip(xs,ys,strict=True) if bit(x)!=None and bit(y)!=None]
    assert complete
    diffs=np.array([[a[k]-b[k] for k in ('win','act1','reach')] for a,b in complete])
    plus=int((diffs[:,0]>0).sum())
    minus=int((diffs[:,0]<0).sum())
    ci=bootstrap(diffs)
    limits=[]
    for worst in (0,1):
        limits.append(sum((bit(x) if bit(x)!=None else worst)-(bit(y) if bit(y)!=None else 1-worst)
                     for x,y in zip(xs,ys))/len(xs))
    return dict(n=len(complete),gain=plus,loss=minus,net=plus-minus,interval=ci[0],act1=ci[1],reach=ci[2],
        left=sum(bit(x) for x,y in complete),right=sum(bit(y) for x,y in complete),
        exact_p=mcnemar(plus,minus),bounds=limits)


def factorial(tag):
    spec=read(JOB/"locksheets"/(tag+".json"))
    branches=read(JOB/"forks"/(tag+".json.gz"))
    first,n=spec['seeds']
    ids=list(range(first,first+n))
    ref=rows(spec['raw'])
    candidate=rows(spec['full'])
    once=rows(tag+'-first')
    later=rows(tag+'-later')
    gates=branches["gates"]
    assert set(once)==set(later)==set(map(int,gates))
    assert set(branches["same"])|set(branches["missing"])|set(once)==set(ids)
    assert len(once)+len(branches["same"])+len(branches["missing"])==len(ids)
    assert set(ids)<=ref.keys() and set(ids)==candidate.keys()
    for seed in branches["same"]:
        if candidate[seed]["ok"]:
            assert candidate[seed]["tape"]==ref[seed]["tape"] and not candidate[seed]["overrides"]
        once[seed]=later[seed]=ref[seed]
    for seed in once:
        g=gates.get(str(seed))
        if g:
            for panel in (candidate,once):
                if panel[seed]['ok']:
                    change=panel[seed]['first']
                    for k in ("first","base","alt","root","prefix"):
                        assert g[k]==change[k],(seed,k)
                    if g.get("rule"):
                        assert panel[seed]['chosen']==g["rule"]
            if later[seed]['ok'] and g.get("rule"):
                assert later[seed]['chosen']==g["rule"]
    data={key:[d.get(s) for s in ids] for key,d in {"raw":ref,"first":once,"later":later,"all":candidate}.items()}
    names=list(data)
    paths=list(zip(*data.values(),strict=True))
    complete=np.array([all(bit(r)!=None for r in p) for p in paths])
    exposure=np.array([str(s) in gates for s in ids])
    win=np.array([[bit(r) if bit(r)!=None else -1 for r in p] for p in paths])
    def joint(mask):
        use=mask&complete
        if not use.any():
            return None
        y=win[use]
        d=y[:,3]-y[:,1]-y[:,2]+y[:,0]
        diffs=np.column_stack([y[:,3]-y[:,0],y[:,1]-y[:,0],y[:,2]-y[:,0],y[:,3]-y[:,2],y[:,3]-y[:,1],d])
        contrast=bootstrap(diffs)
        for i in range(2):
            delta=y[:,1+2*i]-y[:,2*i]
            assert np.all(delta==diffs[:,1+2*i])
        return dict(n=int(use.sum()),totals=y.sum(axis=0).tolist(),intervals=dict(zip(
            ['all_raw','first_raw','later_raw','all_later','all_first','interaction'],contrast)),
            outcomes=Counter(''.join(map(str,v)) for v in y.tolist()),
            net_sign_reversals=int(((y[:,1]-y[:,0])*(y[:,3]-y[:,2])<0).sum()))
    low=high=0
    for vs in win:
        for weight,value in zip((1,-1,-1,1),vs):
            low+=weight*value if value>=0 else min(weight,0)
            high+=weight*value if value>=0 else max(weight,0)
    score=dict(tag=tag,labels=names,summary={k:details(v) for k,v in data.items()},
        primary=paired(data['all'],data['raw']),common=joint(np.ones(n,bool)),exposed=joint(exposure),
        interaction_bounds=[float(low/n),float(high/n)],forks=len(gates),same=len(branches['same']),
        unavailable=len(branches["missing"]),rules=Counter(g.get("rule") or "fixed" for g in gates.values()),
        early=joint(np.array([bool(str(s) in gates and candidate[s].get("first") and candidate[s]["first"]["act"]==1) for s in ids])),
        late=joint(np.array([bool(str(s) in gates and candidate[s].get("first") and candidate[s]["first"]["act"]==2) for s in ids])))
    fixed(JOB/"comparisons"/(tag+".json"),score)
    fixed(JOB/"comparisons"/(tag+"-pairs.json.gz"),dict(labels=names,seeds=ids,clear2=win.tolist(),fork=exposure.tolist(),
        reach=[[bit(r,"reach") for r in p] for p in paths],act1=[[bit(r,"act1") for r in p] for p in paths]))
    print(tag,score["primary"],score["common"]["intervals"],flush=True)


if __name__=="__main__":
    for label in sys.argv[1:]:
        factorial(label)
