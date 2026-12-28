"""Second statistical reader. Does not import the main aggregation, samples, trees or trainer."""
from env5 import *
from statistics import fmean
import math
import numpy as np
def equal(v):
    # v[world] = two lists of common-eligibility conditional differences.
    # World bootstrap paired across seeds. Equal seed means conditional on eligibility.
    arr=np.array([[fmean(a)if a else np.nan for a in x] for _,x in sorted(v.items())])
    arr=arr[np.any(np.isfinite(arr),axis=1)]
    def fold(x):
        count=np.sum(np.isfinite(x),axis=-2)
        return np.mean(np.nansum(x,axis=-2)/np.maximum(count,1),axis=-1),np.all(count>0,axis=-1)
    if not len(arr)or not fold(arr)[1]:return {}
    n=len(arr);theta=fold(arr)[0]
    rng=np.random.default_rng(50317);draws=rng.integers(n,size=(10000,n),dtype=np.int32)
    u,a=fold(arr[draws])
    p,q=np.quantile(u[a],[.025,.975])
    leave=[float(fold(np.delete(arr,i,0))[0]) for i in range(n) if fold(np.delete(arr,i,0))[1]]
    return dict(n=n,n51=sum(np.isfinite(arr[:,0]).tolist()),n173=sum(np.isfinite(arr[:,1]).tolist()),
                mean=float(theta),lo=float(p),hi=float(q),reps=int(a.sum()),
                influence=max(leave,key=lambda x:abs(x-theta)) if leave else None)
def getraw():
    lock=get('lock.json');cv=[];check=[];line=[]
    seen=set()
    for split in ['transfer','review']:
        plan=get(split+'/selection.gz')
        for i,r in enumerate(plan['normal']+plan['weak']):
            assert (r['room'],r['seed'])not in seen
            seen.add((r['room'],r['seed']))
            for j in range(4):
                k=get(f'{split}/plays/{i}-{j}.gz')
                assert r['entry']==k['key']and k['ticket']==number('external-math5',r['entry'],j)
                values={}
                for a,b in k['runs'].items():
                    spent,ok,last,ns=b['B'][0]
                    assert ok and ns==sum(x[16]for x in b['T'])and sum(x[3]for x in b['T'])==spent
                    assert all(t[0]==idx and t[2]>0 for idx,t in enumerate(b['T']))
                    values[a]=[0,spent,None,b['wall']]
                cv.append((split,0,r['room'],r['seed'],r['entry'],j,values))
        for i,r in enumerate(plan['real']):
            record=get(f'{split}/real/{i}.gz')
            if 'error'in record:
                assert record['error']=='rule';line.append([split,i,r['act']]);continue
            assert record['q']['ids'][1]==number('external5',r['world'],r['off'],1)
            for j,runs in enumerate(record['runs']):
                values={}
                for a,x in runs.items():
                    assert 'error'not in x and sum(max(v-w,0)for v,w in x['events'])==x['loss']
                    assert x['death']==(x['hp']<=0)
                    values[a]=[int(x['death']),x['loss'],x['pots'],x['wall']]
                cv.append((split,r['act'],'all',r['world'],r['j'],j,values))
    # Evaluate the supplied independent single-seed checker on the entire Normal plan.
    sys.path.insert(1,str(OUT/'kit'))
    import paired5
    for arm in 'Mm':
        p=[];rows=[]
        for split,act,room,w,k,j,d in cv:
            if act!=0 or room!='Normal':continue
            p.append(dict(world=w,entry=k,condition=j))
            rows.append(dict(**p[-1],old_status='ok',new_status='ok',old_hp=d['E'][1],new_hp=d[arm][1],
                old_ms=d['E'][3]/1e6,new_ms=d[arm][3]/1e6,p_ms=''))
        def sheet(name,x):
            s=io.StringIO();q=csv.DictWriter(s,list(x[0]),lineterminator='\n')
            q.writeheader();q.writerows(x);save(name,s.getvalue().encode());return OUT/name
        b=sheet('audit/plan.csv',p);r=sheet(f'audit/seed-{51 if arm=="M" else 173}.csv',rows)
        report=paired5.audit(b,r,'math')
        assert not report['incomplete']and report['planned_pairs']==384
        core=report['hp_saved_common_success']
        ref=next(a for a in tab('MATCH.csv') if (a['source'],a['room'],a['split'],a['old'],a['new'])==('tree','Normal','both','E',arm))
        assert abs(core['mean']-float(ref['mean']))<1e-6
        check.append(report)
    active=[]
    for i,r in enumerate(lock['full_dev']['keys'],1):
        v=get(f'field/{i}.gz')
        for trial in ('results','repeat'):
            if trial not in v:continue
            for k,t in v[trial].items():
                assert 'error'not in t and sum(t['bills'])==t['loss']
                if k!='P':assert t['full']['loss']==t['loss'] and bool(t['full']['dead'])==t['death']
            active.append((v[trial]['M']['clock']['wall']/v[trial]['P']['clock']['wall'],r['rank'],trial))
    return cv,dict(omissions=line,kit=check,panel_trials=len(active),max_p=max(active))
def report():
    cv,result=getraw()
    rows=[]
    for group in ('transfer','review','both'):
        for act,room in [(0,'Normal'),(0,'Weak'),(1,'all'),(2,'all'),(3,'all')]:
            for old,new in ([('EE','Mm'),('Bb','Mm'),('GG','Mm'),('EE','Ll')]if act==0 else [('NN','Mm'),('Bb','Mm'),('Hh','Mm'),('NN','Hh')]):
                vals=defaultdict(lambda:defaultdict(lambda:[[],[]]))
                for split,a,kind,w,entry,j,d in cv:
                    if a!=act or kind!=room or group not in (split,'both')or any(k not in d for k in old+new):continue
                    for ix,(x,y)in enumerate(zip(old,new)):
                        od,ol,op,_=d[x];nd,nl,np0,_=d[y]
                        if act:vals['win'][w][ix].append(od-nd)
                        if not od and not nd:
                            vals['gain'][w][ix].append(ol-nl)
                            if act:vals['potion'][w][ix].append(op-np0)
                if not vals:continue
                ref=next(z for z in tab('MATCH.csv')if [z[k]for k in ('split','act','room','old','new')]==[group,str(act),room,old,new])
                for metric,g in vals.items():
                    e=equal(g)
                    if not e:continue
                    if metric=='win'or act==0:
                        for k in ['mean','lo','hi']:
                            assert abs(e[k]-float(ref[('w_'if act else'')+k]))<1e-6
                    rows.append(dict(split=group,act=act,room=room,old=old,new=new,metric=metric,**{k:round(t,7)if type(t)==float else t for k,t in e.items()}))
    result['paired']=len(rows)
    table('SEEDS.csv',rows);save('independent.json',result)
    print(result['omissions'],result['max_p'],result['paired'])
if __name__=='__main__':report()
