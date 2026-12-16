"""Post-publication verification. Never initiates play or rewrites a published payload."""
from rp_blind8 import *
from collections import defaultdict
AUDIT=JOB/'audit'

def strip_clocks(x):
    if isinstance(x,list):
        return [strip_clocks(v) for v in x]
    if isinstance(x,dict):
        return {k:strip_clocks(v) for k,v in x.items() if not k.endswith('_ns')}
    return x

def recheck():
    v=fast(ENG/'accepted.json')
    c=Counter()
    for ref in v['refs']:
        raw=fast(open_pin(ref))
        r,t=raw['summary'],raw['t']
        _,u,_=prior(SEVENTH/'engineering/sources.json.gz')[r['reg']]
        assert r['enemy']==t['enemy']
        for block in raw['data']:
            j=block['a']
            q,a=request(u,t,j,j,block['h'])
            assert audit(u,t['moves'][j],q,a,block['proof'],block['offers'])==block['label']
        q,a=request(u,t,0,0,'N')
        orig=raw['baseline']
        audit(u,[0],q,a,orig['proof'],orig['offers'])
        for field in ('conditional_B','conditional_C','entry','actions','fight','after'):
            x,y=raw['data'][0]['proof'][field],orig['proof'][field]
            assert strip_clocks(x)==strip_clocks(y)
            if x!=y:c[field+'_timers']+=1
        for x,y in zip(raw['data'][::2],raw['data'][1::2]):
            pair=compare(x,y)
            assert not pair['entered']
            assert set(pair['initial'])<= {'run'} and set(pair['board'])<= {'max_hp'}
            a,b=[z['proof']['entry']['initial']['run'] for z in (x,y)]
            assert {k for k in a if a[k]!=b[k]}=={'hp','max_hp'}
            c.update(pairs=1,divergent=int(pair['first'] is not None))
        if r['negatives']:
            assert r['negatives'][0]=='entry_hp_out_of_range' and len(r['negatives'])==7
            c.update(negative=len(r['negatives']))
    assert c['pairs']==48 and c['negative']==28
    return dict(c)

def verify_one(ref):
    f=open_pin(ref)
    d=fast(f)
    if f.name.endswith('.missing'):
        raw=fast(open_pin(d['partial']))
        msg=raw['error']
        assert len(raw['partial'])==d['n']
        assert ('assertion failed: ended' in msg or
                ('C-end step=' in msg and 'assertion `left == right` failed' in msg))
        t=raw['cfg']['task']
        assert raw['cfg']==config8(find(t['id']),t)
        return dict(task=sig(t),partial=d['n'])
    t=d['t']
    u=find(t['id'])
    p=open_pin(d['payload'])
    assert (p,f)==paths(t)[:2]
    raw=fast(p)
    assert raw['cfg']==config8(u,t) and sig(raw['cfg'])==d['config']
    total=Counter()
    detail=[]
    records=raw['records']
    for (j,k,h),x,r in zip(itertools.product(range(len(t['moves'])),range(t['n']),t['arms']),records,d['rows'],strict=True):
        assert (j,k,h)==(x['a'],x['k'],x['h'])
        q,a=request(u,t,j,k,h)
        proof=x['proof']
        assert x['label']==audit(u,t['moves'][j],q,a,proof,x['offers'])
        assert compact(u,t,x)==r
        c=r['counts']
        total.update(battles=1,actions=r['n'],transitions=c.get('transitions',0),B=c.get('b_verified',0),
            C=c.get('c_verified',0),revival=int(r['revive']),win_after=int(r['revive'] and r['won']),
            precombat=int(r['opened']!=r['start']),net_heal=int(r['net']<0),
            wuppy=int(any(name=='Wuppy' for name,hp,m in proof['entry']['rp7']['roster'])))
        detail.append((r['key'],r['actor'],r['cache'],r['proof']))
    if t['arms']=='NH':
        assert d['pairs']==[compare(n,h) for n,h in zip(records[::2],records[1::2])]
    return dict(task=sig(t),counts=dict(total),digest=sig(detail))

def run_check(name,ex):
    path=AUDIT/(name+'.json.gz')
    if path.exists():return
    closed=donefile(name)
    manifest=fast(closed)
    tasks=gettasks(name)
    assert manifest['complete'] and manifest['plan']==sig(tasks)
    refs=manifest['refs']
    assert len(refs)==len(tasks) and set(refs)==set(map(sig,tasks))
    st=time.time()
    out=[]
    c=Counter()
    for key,v in zip(refs,ex.map(verify_one,refs.values(),chunksize=5),strict=True):
        assert v['task']==key
        c.update(v.get('counts',{}))
        out.append(v)
    print(name,len(out),c['battles'],round(time.time()-st,2),flush=True)
    put5(path,dict(lock=pin(closed),rows=out,total=dict(c)))

if __name__=='__main__':
    gate(150000000,False)
    if not (AUDIT/'engineering.json').exists():
        print(put5(AUDIT/'engineering.json',recheck()),flush=True)
    with ProcessPoolExecutor(int(sys.argv[1])) as ex:
        for g in sys.argv[2:]:
            run_check(g,ex)
