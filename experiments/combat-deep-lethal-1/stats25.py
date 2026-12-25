"""Paired original-run uncertainty, retaining all conditions in their original clusters."""
from pathlib import Path
import numpy as np,math,statistics,sys,csv,io,collections
from cold_lethal import D,read,record,fh,H
def boot(X,groups,level,n=5000):
    X=np.asarray(X,float)
    if X.ndim==1:X=X[:,None]
    names,ix=np.unique(groups,return_inverse=True);slots=np.zeros((len(names),X.shape[1]+1))
    np.add.at(slots,ix,np.column_stack([X,np.ones(len(X))]))
    rng=np.random.default_rng(20261225)
    res=[]
    for _ in range(n//50):
        vals=slots[rng.integers(0,len(names),size=(50,len(names)))].sum(1)
        res.extend(vals[:,:-1]/vals[:,-1:])
    l=(1-level)/2;low,high,upper=np.quantile(res,[l,1-l,.95],axis=0)
    sensitivity=slots[abs(slots[:,0]).argmax()]
    return dict(roots=len(X),donors=len(names),mean=X.mean(0).tolist(),lo=low.tolist(),hi=high.tolist(),
        one_sided=upper.tolist(),donor=(slots[:,:-1]/slots[:,-1:]).mean(0).tolist(),level=level,
        remove_largest=float((X[:,0].sum()-sensitivity[0])/max(1,len(X)-sensitivity[-1])))
def main(tag):
    f=D/tag;status=read(f/'verified.json');assert status['table']==fh(f/'scores.gz')
    table=read(f/'scores.gz');config=read(f/'start.json')
    labels=['P','Eval','Plan','Blind','W','Ref']
    allrows=[];pair={};arms={};full=[];examples=[]
    for i,m,identity,conditions in table:
        assert len(conditions)==config['conditions']
        root=dict(donor=m,root=identity)
        for k in conditions[0][0]:
            if all(q[0][k]is not None for q in conditions):root[k]=statistics.fmean(q[0][k][0] for q in conditions)
        if all(k in root for k in ('P','Eval','Plan')):full.append(root)
        allrows.append((m,conditions))
    for k in labels:
        v=[t[0][k]for _,cs in allrows for t in cs if k in t[0]]
        if not v:continue
        a=[t for t in v if t is not None]
        arms[k]=dict(n=len(v),missing=v.count(None),hp=statistics.fmean(t[0]for t in a),death=sum(1-t[1]for t in a),
            drink=sum(t[2] for t in a),discard=sum(t[3]for t in a),kill=collections.Counter(t[4]for t in a),
            tail=np.percentile([t[0]for t in a],[1,5,10,50]).tolist())
    for ref,alt,subset in [('P','Plan',False),('Eval','Plan',False),('Blind','Plan',False),('W','Plan',False),('P','Eval',False),('P','W',False),
                           ('P','Plan',True),('P','Ref',True),('Ref','Plan',True)]:
        records=[];groups=[];dif=[];r=collections.Counter();dw=[];variances=[];cases=[]
        for i,(m,cs)in enumerate(allrows):
            if subset and 'Ref'not in cs[0][0]:continue
            vals=[]
            for j,(v,first)in enumerate(cs):
                a=v[alt];b=v[ref]
                if not a or not b:r['unresolved']+=1;continue
                d=a[0]-b[0];dif.append(d);r['pairs']+=1
                r['saved'if a[1]>b[1]else 'lost'if a[1]<b[1]else 'both_win'if a[1]else 'both_dead']+=1
                if a[1]and b[1]:dw.append(d)
                if d!=0:cases.append([d,i,j])
                vals.append([d,b[1]-a[1],a[2]-b[2],a[3]-b[3],first[alt][0]-first[ref][0]])
            if len(vals)==len(cs):
                records.append(np.mean(vals,axis=0));groups.append(m)
                variances.append(float(np.var(np.array(vals)[:,0])))
        if len(records)<2:continue
        name=alt+'-'+ref+('/ref'if subset else '')
        result=boot(records,groups,.975 if name in ('Plan-P','Plan-Eval')else .95)
        cases.sort();idx=[*cases[:3],*cases[-3:]]
        result.update(counts=r,dual_hp=statistics.fmean(dw)if dw else None,tail=np.percentile(dif,[1,5,50,95,99]).tolist(),
          worst=min(dif),best=max(dif),cases=idx,variance_within=statistics.fmean(variances),variance_means=float(np.var(np.array(records)[:,0])))
        pair[name]=result
    if 'Ref-P/ref'in pair:
        u=pair['Ref-P/ref']
        if u['mean'][0]>=1 and u['lo'][0]>0:u['capture']=pair['Plan-P/ref']['mean'][0]/u['mean'][0]
    sio=io.StringIO();keys=['donor','root','P','Eval','Plan']
    writer=csv.DictWriter(sio,fieldnames=keys,extrasaction='ignore');writer.writeheader();writer.writerows(full)
    report=dict(absolute=arms,pairs=pair,source=fh(f/'scores.gz'),roots=record(f/'roots.csv',sio.getvalue().encode()),reader=fh(Path(__file__)))
    record(f/'results.json',report)
    print(tag,len(full),{k:[round(v[x][0],4)for x in ('mean','lo','hi')]for k,v in pair.items()})
if __name__=='__main__':main(sys.argv[1])
