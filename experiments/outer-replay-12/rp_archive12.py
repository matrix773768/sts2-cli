"""Coverage audit only. Excluded from all questions, supervision and predictions.
Each checked physical prefix either resolves to a native proof digest or has an explicit error.
"""
from domain12 import *
from rp_recover12 import rec,menu_windows,qualify,source,check_prefix,rotation,fast,put5,idxset,libpath
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,FIRST_COMPLETED,wait
from functools import lru_cache
import gc,traceback
AUD=JOB/'archive-check'
def existing(z):
    s=z['seed']; k=z['tag']
    out={}
    for g in (k,'test'+k):
        for u in fast(libpath(g,s))['db']:
            x=u['keys']
            assert len(u['native'])==4
            out[x['prefix']]=dict(origin=g,pre=u['preflight'],proof=u['native'],options=sig(u['menus'][0]['options']))
    return out
@lru_cache(2)
def world(ref):
    z=fast(open_pin(dict(ref)))
    return z,existing(z),{t['index']:t for t in z['trajectories']}
@lru_cache(3)
def original(ref,seed):
    return rec(dict(ref),seed)['world']
def live(stage):
    if now()>=DATA-timedelta(seconds=75):return False
    if stage=='fit':
        return not (JOB/'model/trained.json').exists()
    return (JOB/'batches/TB.json.gz').exists()
def proof(task):
    ref,i,stage=task
    gate(1800000000)
    z,prior,rr=world(tuple(sorted(ref.items())))
    s=z['seed'];tag=z['tag']
    f=AUD/tag/str(s)/f'{i:04d}.json.gz'
    if f.exists():
        assert fast(f)['ref']==ref
        return pin(f)
    if not live(stage):return
    gc.disable()
    out=[]
    for x in z['nodes'][i*24:(i+1)*24]:
        if x['prefix'] in prior:
            out.append(dict(prefix=x['prefix'],**prior[x['prefix']]))
            continue
        if not live(stage):return
        gate(1800000000)
        row=rr[x['owner']]
        p=x['prefix']
        w=original(tuple(sorted(row['ref'].items())),s)
        r,m=next((r,m) for r,m in menu_windows(w,x['act']) if r['step']==x['step'])
        assert sig([s,w['tape'][:r['step']]])==p
        q=source(s,'archive-only',row['ref'],w,r,[m],origin=tag,lineage=x['line'])
        q.pop('public')
        q.update(id=f'{s}_review{tag}_{p[:24]}',kind='single')
        error=qualify(q)
        if not error:
            try:
                verified=[check_prefix(q,[j]) for j in range(4)]
            except ValueError as e:error=str(e)
        if error:out.append(dict(prefix=p,origin='extra',error=error))
        else:out.append(dict(prefix=p,origin='extra',pre=q['preflight'],proof=verified,options=sig(m['options'])))
    gc.collect()
    return put5(f,dict(ref=ref,index=i,rows=out))
def work(stage,n):
    assert stage in ('fit','spare') and (JOB/'model/information.json.gz').exists()
    cost=time.time()
    tasks=[]
    for ref in fast(idxset('old'))['refs']:
        z=fast(open_pin(ref))
        for j in range((len(z['nodes'])+23)//24):
            if not (AUD/z['tag']/str(z['seed'])/f'{j:04d}.json.gz').exists():
                tasks.append((j,ref,stage))
    tasks.sort(key=lambda q:(q[0]//12,q[1]['path'],q[0]))
    i=finished=0
    q=set()
    print('archive-only',stage,len(tasks),flush=True)
    with ProcessPoolExecutor(n) as pool:
        while i<len(tasks) or q:
            while i<len(tasks) and len(q)<n and live(stage):
                gate(1800000000)
                j,ref,mode=tasks[i]
                q.add(pool.submit(proof,(ref,j,mode)))
                i+=1
            if not q:break
            ready,q=wait(q,return_when=FIRST_COMPLETED)
            for f in ready:
                if f.result():finished+=1
            if finished%100==0:print(finished,round(time.time()-cost),flush=True)
    put5(AUD/f'{stage}-{time.time_ns()}.json',dict(stage=stage,workers=n,pending=len(tasks)-finished,
        finished=finished,wall=time.time()-cost,at=now().isoformat(),data=pin(JOB/'model/information.json.gz')))
    print('done',finished,len(tasks),time.time()-cost,flush=True)
def report():
    from rp_table12 import emit,table
    from rp_diversity12 import fingerprints
    rows=[];registered=[];issues=Counter();lines=[]
    for ref in fast(idxset('old'))['refs']:
        z=fast(open_pin(ref))
        s=z['seed'];tag=z['tag']
        prior=existing(z)
        allrows=prior.copy()
        for f in sorted((AUD/tag/str(s)).glob('*.json.gz')):
            v=fast(f)
            assert v['ref']==ref
            chunk=z['nodes'][v['index']*24:v['index']*24+24]
            for x,r in zip(chunk,v['rows'],strict=True):
                p=x['prefix']
                assert r['prefix']==p
                if p in prior:assert r==dict(prefix=p,**prior[p])
                else:
                    assert p not in allrows
                    allrows[p]=r
                    if 'error' in r:issues[str(r['error'])]+=1
                    else:assert len(r['proof'])==4
            registered.append(pin(f))
        cohorts={}
        for x in z['nodes']:
            k=x['act'],x['region'],x['line'],x['source']
            cohorts.setdefault(k,[]).append(x)
        passed={p for p,r in allrows.items() if 'error' not in r}
        for (a,reg,l,src),members in cohorts.items():
            eligible=[t for t in members if t['prefix'] in passed]
            lines.append(dict(seed=s,tag=tag,act=a,region=reg,line=l,source=src,n=len(members),
                tried=sum(t['prefix'] in allrows for t in members),**{'legal_'+k:v for k,v in fingerprints(eligible).items()}))
        good=[x for x in z['nodes'] if x['prefix'] in passed]
        assert len(good)==len(passed)
        rows.append(dict(seed=s,tag=tag,raw=z['counts']['raw'],valid=z['counts']['recovered'],physical=len(z['nodes']),
             previously=len(prior),attempted=len(allrows),untested=len(z['nodes'])-len(allrows),
             rejected=len(allrows)-len(passed),**fingerprints(good)))
    table('historical_recovery.csv',rows)
    emit('historical_lines.json.gz',dict(slices=lines,failures=issues,proof_set=sig(registered)))
    print('prior / tested / accepted / input / not checked',*[sum(r[k] for r in rows) for k in ['previously','attempted','n','input','untested']],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='report':report()
    else:work(sys.argv[1],int(sys.argv[2]))
