"""Independent cold reader. No simulator, launcher or production statistics imports."""
from pathlib import Path
import gzip,json,hashlib,sys,collections,time,csv,io,statistics,os
import numpy as np,orjson
H=Path(__file__).resolve().parent
W=next(x for x in H.parents if (x/'sts2-rep').is_dir())
T=W/'sts2-assets/experiment-logs/combat-kernel-1/run01'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return orjson.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes())
def eq(a,b):
    volatile={'nplan','native_profile','proposer','elapsed3','price_sec','seconds','cpu','ns'}
    def norm(q):
        if type(q)==list:return [norm(z)for z in q]
        if type(q)==dict:return {k:norm(v)for k,v in q.items()if k not in volatile and not k.endswith(('_s','_ns','_us'))}
        return q
    def slate(a):
        w=a['world'];p=w['por'];s=a['result'];f=a.get('proof',{})
        keys=('tape','world','settled','search_log','ov_end','ov_fights','cards','act2_milestones','hash','audit_root_public')
        return norm([[w.get(k) for k in keys],p['additional'],p['cHead'],a['lanes'],s['b_receipts'],s['c_receipts'],
                     [f.get(k)for k in ('trace','boundary','settlement','counts')]])
    assert slate(a)==slate(b)
def verify(a,z=None):
    w=a['world'];s=w['search_log'];p=w['por']
    assert not p['counts'][0] and len(s)==len(p['roots'])
    for f,u in zip(s,p['roots'],strict=True):
        assert u[0][0]==f['step']and len(f['options'])==f['count']
        assert f['stats']['steps']<=p['cap']
        if 'co'in f:assert not f['co']['actor']and not any(f['co']['calls'])
        if f['count']>=2:assert len(f['scores'])==f['count']
    if z:
        assert z['cpu']==a['policy_ns'] and z['roots']==len(s)
        assert z['proposal']==sum(t['proposer'][0]for t in s)
        assert z['native']==sum(t['stats']['steps']for t in s)
    if a['verification']=='prefix-cut':
        assert w['status']=='NightRoot' and len(s)==1
        return
    if a['status']=='ActionLimit':assert not a['verified'];return
    assert a['verified']and a['verification']=='FULL'
    f,=w['settled'];q=a['proof'];t=w['tape']
    assert q['actual'] and q['outside'] and w['steps']==len(t) and [i[1]for i in f['actions']]==t
    assert q['trace']['settlements'][-1]==[a['offset']+len(t)-1,f['hp']]
    assert q['boundary']['end']==w['ov_end'] and q['boundary']['death']==(f['hp']==0)
    assert q['extra']['passed']==q['extra']['submitted']
    for k in 'bc':assert q['counts'].get(k+'_submitted',0)==q['counts'][k+'_passed']
def stats(m):
    def arr(xs):return np.asarray(xs,dtype=np.float64)
    ans={}
    for key,v in m.items():
        a=arr(v);ans[key]=[float(a.sum()),*np.percentile(a,[50,95]).tolist()]
    return ans
def boot(rows,arms):
    donors=sorted(set(i[0]for i in rows));ix={k:i for i,k in enumerate(donors)}
    out={};x=np.zeros((len(donors),len(arms),4))
    for m,s in rows:
        for i,k in enumerate(arms):
            q=s[k];x[ix[m],i]+=[q['cpu'],q['proposal'],q['cycles'],q['generation']]
    rng=np.random.default_rng(251225)
    samples=np.concatenate([x[rng.integers(len(donors),size=(50,len(donors)))].sum(axis=1)for _ in range(100)])
    for j,k in enumerate(arms):
        for ref in ('N','P'):
            if ref==k or ref not in arms:continue
            i=arms.index(ref)
            out[k+'/'+ref]=[list(x[:,j].sum(0)/x[:,i].sum(0)),*np.percentile(samples[:,j]/samples[:,i],[2.5,97.5],axis=0).tolist()]
    return out
def run(tag):
    t=time.perf_counter();p=T/tag;end=load(p/'done.json')
    assert end['start']==digest(p/'start.json')
    s=load(p/'start.json');roster=load(T/(s['role']+'.gz'))[:s['n']]
    assert hashlib.sha256(orjson.dumps(roster,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)).hexdigest()==s['roster']
    seen=set();rows=[];details=[];traces=[];arms=s['arms'];checks=unresolved=0
    by=collections.defaultdict(lambda:collections.defaultdict(list))
    for m,h in end['files'].items():
        f=p/'parts'/(m+'.gz');assert digest(f)==h
        data=load(f);assert end['start']==data['start']
        for z in data['rows']:
            i=z['i'];r=roster[i];assert r==z['row']and i not in seen and r['world_key']==m
            seen.add(i)
            cell=r['act']+'/'+r['room']
            if s['mode']=='proof':
                for a in (z['reference'],z['shadow']):verify(a)
                eq(z['reference'],z['shadow'])
                u=z['trace'];checks+=u['checks'];assert u['checks']==z['stats']['native']
                if 'counts'in u:
                    assert np.sum(u['counts'])==u['checks'];traces.append(u)
                continue
            logs=z.get('receipts',z.get('tickets'))
            assert set(logs)==set(arms)
            for k,a in logs.items():
                verify(a,z.get('meter',{}).get(k))
                if k not in ('P','N'):eq(logs['N'],a)
                unresolved+=int(a.get('status')=='ActionLimit')
            samples=z.get('samples')or [[0,k,y]for k,y in z['meter'].items()]
            if s['mode']=='cut':
                for j in range(s['rounds']):
                    order=[k for l,k,_ in samples if l==j];assert order==order[::-1]and sorted(order)==sorted(arms*2)
            for j,k,y in samples:
                y=dict(y);y.update(zip(('init','branch','advance','free','lookup','other','contest','queue'),y.pop('times')))
                y.update(zip(('cwall','forward','calls'),y.pop('c_ns')));y.pop('lanes')
                y['pack']=y['cwall']-y['forward']
                details.append(dict(i=i,donor=m,cell=cell,rep=j,arm=k,**y))
                for item in (cell,'all','round'+str(j)):
                    for name,num in y.items():
                        if num is not None:by[item+'/'+k][name].append(num)
            rows.append((m,{k:{name:sum(y[name]for _,a,y in samples if a==k)for name in ('cpu','proposal','cycles','generation')}for k in arms}))
    assert sorted(seen)==list(range(len(roster)))
    result=dict(groups=len(end['files']),rows=len(seen),checks=checks,unresolved=unresolved,digest=digest(p/'done.json'),reader=digest(Path(__file__)))
    if traces:
        counts=np.sum([np.array(z['counts'])*z['repeats']for z in traces],axis=0)
        times=np.zeros((2,3,10,5))
        for u in traces:
            for i,rd in enumerate(u['rounds']):
                for flag,b in rd:times[int(flag),i]+=b
        result.update(micro=dict(n=len(traces),counts=counts.tolist(),rounds=times.tolist(),size=traces[0]['size'],segments=sum(u['segments']*u['repeats']for u in traces)))
    if details:
        out=io.StringIO();writer=csv.DictWriter(out,fieldnames=details[0].keys());writer.writeheader();writer.writerows(details)
        v=gzip.compress(out.getvalue().encode(),mtime=0)
        result.update(stats={k:stats(v)for k,v in by.items()},ratios=boot(rows,arms),table=hashlib.sha256(v).hexdigest())
        target=p/'counts.gz'
        if target.exists():assert target.read_bytes()==v
        else:target.write_bytes(v)
    dest=p/'review.json'
    if dest.exists():assert load(dest)==result
    else:dest.write_bytes(orjson.dumps(result,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY))
    print(tag,len(seen),checks,round(time.perf_counter()-t,2),{k:[round(z,4)for z in v[0]]for k,v in result.get('ratios',{}).items()})
if __name__=='__main__':
    for tag in sys.argv[1:]:run(tag)
