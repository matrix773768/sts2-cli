"""Fixed isolated replay. Run the same B2-NBC exchange, independent entry and FULL proof as DEEP-1.
A prefix-cut record is deliberately a different type; never assigned FULL."""
from nbase import *
import brotli,polab as lab,poentry,poidentity,inspect,csv
from functools import lru_cache
PROTO=read(T/'protocol.json')
P=PROTO['baselines']['P']
WIDTH=dict(P,cap=2816)
assert WIDTH==PROTO['baselines']['Width']
assert P==dict(cap=192,challenge=2,dose=2,guard=True,identity=True,mode=2,pack=True,trace=False,variant=6)
def binary(build):
    if build=='d1':
        v=read(DEEP/'build/d1/meta.json')['binary']
        assert v['hash']=='75858abd53c00a97c5a0a62f689e4ad790a2fec2e2086e8aca2343b25cab2752'
        a=dict(path=v['path'],sha256=v['hash'],bytes=v['size'])
    else:a=read(T/'build'/build/'meta.json')['binary']
    pinned(a)
    return a
def src():
    return {x.__name__:fh(Path(x.__file__)) for x in [lab,poentry,poidentity,sys.modules[__name__]]}
def prepare(folder,build,name):
    guard(2e9)
    m=read(U/'build.json');m['binary']=binary(build)
    assert not folder.exists(),folder
    put(folder/'build.json',m);put(folder/'start.json',dict(at=now(),build=build,experiment=name,files=src()))
def boot(folder,slots=None,mask=6):
    lab.Q=HOME;lab.put=put;lab.safe=lab.check=guard
    lab.boot(folder,slots,mask)
    old=poidentity.check
    def check(w,c):
        cap=c.get('cap') or 96
        assert c['mode']==2 and c['identity'] and c['variant']==6
        if cap<=384:return old(w,c)
        assert cap<=3072 and w['por']['mode']==2 and w['por']['counts'][0]==0 and w['por']['cap']==cap
        entries={s['step']:s for s in w['ov_fights']}
        for r,z in zip(w['por']['roots'],w['search_log'],strict=True):
            i=entries[r[0][1]];hard=i['entry']['act']==2 and i['room'] in ('Elite','Boss')
            assert ('co' in z)==hard and z['stats']['steps']<=cap
            if hard:assert z['co']['actor']==0 and z['co']['limit']==cap and not any(z['co']['calls'])
        return True
    poidentity.check=check
    # Only the explicitly separate tie arm may switch execution AFTER the H/F decision.
    # Mirror the existing H/F receipt lift. Keep the original quote, path and selected index.
    base_run=lab.live.nv.LAB.run
    def lift(*args,**kwargs):
        w,r=base_run(*args,**kwargs)
        if lab.pc.get('ntie'):
            by={x['step']:x for x in w['search_log']}
            for z in by.values():
                if 'ntie' in z:
                    i,j=z['ntie'];o=z['options']
                    assert o[i]['end']==o[j]['end'] and o[i]['end']['terminal'] and o[i]['end']['hp']>0
                    assert z['scores'][i]==z['scores'][j] and z['nplan']['metrics'][i][1]>0==z['nplan']['metrics'][j][1]
                    actual=w['tape'][z['step']:z['step']+len(o[j]['actions'])]
                    if not lab.pc.get('ncut'):assert actual==o[j]['actions']
            for r0 in r['b_receipts']:
                z=by[r0['step']]
                if r0['applied'] and 'ntie' in z:
                    i,j=z['ntie']
                    assert r0['path']==z['options'][i]['actions']
                    r0['pre_conserve']=r0['path'];r0['path']=z['options'][j]['actions']
        return w,r
    lab.live.nv.LAB.run=lift
def battle(b,cfg):
    assert not cfg.get('ncut') and cfg.get('tx_key') is None
    a=orjson.loads(lab.encode(poentry.battle(b,cfg)))
    if a['status']=='ActionLimit':return a
    assert a['verified'] and a['verification']=='FULL'
    return a
def cut(b,cfg):
    live=lab.live;nv=live.nv;engine=nv.LAB
    seed=b['seed'];prefix=b['prefix'];orig=b['expected']
    live.paired.select(live.W);engine.co=poidentity.hard(cfg,live.TAG);engine.extract={}
    engine.arm='L';engine.od_inputs=[];engine.od_cost=0
    j=nv.fight_job(seed,prefix,orig)|dict(act=b['act'])
    q=dict(j,task='A',outer_query=dict(tp8_natural=True,prefix=prefix),por_entry=True,act2_run=True,
          act2_chance=True,record=True,extended=True,audit_root_public=True,ov_record=True)
    del q['prefix']
    lab.pc=dict(cfg,ncut=True)
    t=clock();cpu=live.arena.cpu()
    w,r=engine.run(q,'B2-NBC')
    wall=clock()-t;policy=engine.policy_ns
    assert w['status']=='NightRoot' and len(w['search_log'])==1,w['status']
    poidentity.check(w,cfg)
    assert w['world']==b['seed'] and w['tape']==cfg.get('tx_force',[])
    ent,=w['ov_fights']
    assert ent['entry']==b['public'] and ent['step']==0
    z=w['search_log'][0]
    assert z['step']==len(w['tape']) and z['submission']['public']['step']==z['step']
    return orjson.loads(lab.encode(dict(world=w,result=r,seed=seed,verification='prefix-cut',policy_ns=policy,
            wall=wall,cpu=live.arena.cpu()-cpu,lanes=dict(engine.calls))))
def from_deep(job,i,arm=None):
    z=DEEP/'runs'/job;ticket=read(z/f'index/{i}.gz')
    v=ticket['arms'][arm or ticket['donor']]['artifact']
    x=(z/v['path']).read_bytes()
    assert len(x)==v['size'] and sha(x)==v['hash']
    a=orjson.loads(brotli.decompress(x))
    assert ticket['seed']==a['seed'] and a['verified'] and a['verification']=='FULL'
    return a
@lru_cache(1)
def deepmap():
    return read(DEEP/'fight-map.gz')
@lru_cache(2)
def deepdonor(n):
    return from_deep('supplyfight',n)
def deep(i):
    n,j=deepmap()[i]
    return poentry.encounter(deepdonor(n),j)
def first(n):
    return list(csv.DictReader((D/'handoff/panel/fixed-1024.csv').open(encoding='utf-8-sig')))[:n]
def scrub(x):
    if isinstance(x,dict):return {k:scrub(v) for k,v in x.items() if k not in ('trace1','native_profile','elapsed3','price_sec','generation_ns','seconds','cpu','ns','proposer','nplan','submission') and not k.endswith(('_ns','_s','_us'))}
    if isinstance(x,list):return [scrub(v) for v in x]
    return x
def identity(a):
    w=a['world'];r=a['result'];p=a['proof']
    return {k:sig(scrub(z)) for k,z in dict(
        actual=[w[name] for name in ['tape','settled','ov_end','ov_fights','act2_milestones','hash','audit_root_public','cards']],
        decisions=w['search_log'],b=r['b_receipts'],c=r['c_receipts'],d=w['por']['additional'],
        proof=[p[k] for k in ['trace','settlement','counts','boundary']],lanes=a['lanes']).items()}
def head(a):return a['world']['search_log'][0]
def save(folder,label,a):
    return put(folder/(label+'.gz'),a)
