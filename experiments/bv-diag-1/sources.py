"""Compact authenticated public opportunities. No outcomes in sampling tables."""
from base import *
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import public8 as pub
STAGES=('A1E','A1M','A2E','A2ML')
def stage(act,t):
    return ('A1E' if t<1/3 else 'A1M' if t<2/3 else 'late') if act==1 else ('A2E' if t<1/3 else 'A2ML')
def conflict(p):return any(k=='PetrifiedToad' for k,*_ in p['native_counters'])
@lru_cache(None)
def manifest():
    assert digest(U/'closed.json')==digest(OUT/'closed.json')==PRIOR
    assert digest(U/'inventory.json.gz')==load(U/'closed.json')['inventory']
    return load(U/'inventory.json.gz')['files']
def records(phase,count=None):
    for p in sorted((U/'blocks'/phase).glob('*.gz'))[:count]:
        rel=p.relative_to(U).as_posix()
        assert [p.stat().st_size,digest(p)]==manifest()[rel]
        block=load(p)
        for ref,r in zip(block['refs'],block['receipts'],strict=True):
            assert ref[:4]==[r['seed'],r['arm'],r['path'],r['hash']]
            assert manifest()[r['path']]==[ref[4],r['hash']]
            yield {k:r[k] for k in ('seed','arm','path','hash','signature','verification')}|dict(block=rel)
def raw(rc):
    s,k=rc['seed'],rc['arm']
    p=U/rc['path']
    assert p.name==f'{s}-{k}.gz' and digest(p)==rc['hash']
    a=load(p)
    assert a['seed']==a['world']['world']==s and a['arm']==k and not a['forced']
    assert a['verified'] and a['verification']==rc['verification']=='FULL' and a['proof']['actual'] and a['proof']['outside']
    assert rc['signature']==a['signature'] and a['variant']==['Official','off','W']
    assert a['network']=='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96'
    if p.parent.name=='confirm':assert a['model']==WEIGHT
    return a
def opportunity(w,r,q):
    p=pub.visible(q)
    t=pub.progress(p,q['nodes'])
    opts=r['ov']['candidates']
    assert [x['id'] for x in opts]==[0,1,2,3] and p['phase']=='CardReward'
    return dict(step=r['step'],act=p['act'],region=pub.region(p),t=t,stage=stage(p['act'],t),
        boss=q['boss'],L=r['ov']['base'],toad=conflict(p),cards=q['offers'],enchant=q['enchant'],
        historical=[o['projection']['deck'][-1] for o in opts[:3]],query=sig(q))
def compact(rc):
    p=W/'public'/rc['path']
    if p.exists():
        assert load(p)['rc']==rc
        return
    a=raw(rc);w=a['world']
    pending={q['step']:q for q in a['query']}
    es={}
    for b in w['od_entries']:
        j=b['step']
        r=next(x for x in w['rows'] if x['step']==j)
        q=pub.query(w,r,pending[j])
        assert sig(q)==pending[j]['hash'] and q['boss']==b['boss'] and not q['after']
        assert b['edge']==w['tape'][j] and r['ov_pre']['phase']=='MapChoice'
        assert w['ov_fights'][next(i for i,f in enumerate(w['ov_fights']) if f['step']==j+1)]['enc']==b['boss']
        es[b['act']]=dict(step=j,enemy=b['boss'],prefix=sig([a['seed'],w['tape'][:j+1]]),
                fingerprint=sig(b),toad=any(x[0]=='PetrifiedToad' for x in b['counts']))
    menus=[]
    if a['arm']=='L':
        for r in pub.candidates(a):
            h=pending[r['step']]
            q=pub.query(w,r,h)
            assert sig(q)==h['hash'] and not q['after']
            x=opportunity(w,r,q)
            assert x['step']<es.get(x['act'],{'step':10**6})['step']
            menus.append(x)
    save(p,dict(rc=rc,entries=es,menus=menus,tape=w['tape'][:max([x['step'] for x in menus]+[0])]))
def index():
    z=load(OUT/'boss-index.json.gz')
    rows=defaultdict(dict)
    for r in z['rows']:
        if r['act']==2 and r['arm'] in 'LP':rows[r['seed']][r['arm']]=r
    return {k:v for k,v in rows.items() if len(v)==2}
def extract(mode):
    safe()
    t=time.time()
    conf=set(index())
    if mode=='pilot':pool=[('takeover',None),('probe',None),('training',4)]
    elif mode=='roster':pool=[('panel',None),('regret',None),('diagnostic',None),('dev',None),('confirm',None)]
    elif mode=='donor':pool=[('training',56)]
    else:raise ValueError(mode)
    with ProcessPoolExecutor(5) as exe:
        for typ,n in pool:
            rs=[r for r in records(typ,n) if (r['arm']=='L' or r['arm']=='P' and (r['seed'] in conf or typ=='takeover')) and r['verification']=='FULL']
            for j in range(0,len(rs),256):
                safe()
                list(exe.map(compact,rs[j:j+256],chunksize=3))
                print(typ,j,len(rs),round(time.time()-t,1),flush=True)
            save(W/'refs'/f'{mode}-{typ}.gz',rs)
if __name__=='__main__':supervise(extract)
