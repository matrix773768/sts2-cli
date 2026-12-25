"""Assign real identities before any new outcomes. Exclusion only. No blind stream access."""
from nbase import *
from od_ids import canon
sys.path.insert(0,str(E/'outer-data-1'))
from reader import Dataset
def inv(p):
    r=read(p/'closed.json');f=p/r['inventory']['path']
    assert fh(f)==r['inventory']['hash'] and f.stat().st_size==r['inventory']['size']
    return {name:(n,h) for name,n,h in read(f)}
def split():
    checktime(1200)
    d=read(DEEP/'protocol.json');p=read(Q/'protocol.json')
    cfg=p['parentConfig'];assert d['arms']['P']==cfg and d['arms']['Width']==dict(cfg,cap=2816)
    pinned(d['build'])
    soft={};ids=set();unique=set();m=defaultdict(list)
    for path in [DEEP,Q]:
        a=read(path/'roster.gz')['worlds'];assert fh(path/'roster.gz')==read(path/'protocol.json')['roster']
        for k,t in a.items():
            for j,v in enumerate(t):
                assert v==canon(v['seed'])
                assert v['master'] not in unique and not ids.intersection((v['seed'],v['low32']))
                ids.update((v['seed'],v['low32']));unique.add(v['master'])
                m['engineering' if path==Q else 'prior_development' if k in ('fight','root') and j<384 else 'do_not_open'].append([k,j,v['seed'],v['master'],v['low32']])
    ds=Dataset('fresh')
    tx=inv(U)
    assert len(ds)==27736 and ds.hash==tx['snapshots/fresh.gz'][1] and ds.data['roles']==['training']
    assert len(Dataset('n32768'))==32768
    pop=[];exceptions=[]
    for i in range(len(ds)):
        x=ds.record(i);c=canon(x['seed']);key=c['master']
        assert x['ok'] and x['ref'][0]==c['seed'] and x['ref'][1]=='L' and x['ref'][2].startswith('training/')
        assert tx[x['ref'][2]]==(x['ref'][4],x['ref'][3])
        if key in unique or ids.intersection((c['seed'],c['low32'])):
            exceptions.append(i);continue
        ids.update((c['seed'],c['low32']));unique.add(key)
        pop.append([sha(('plan-1/root-only/freezing/'+key).encode()),i,c['seed'],key,c['low32']])
    pop.sort()
    m['unused_for_fit']=[]
    m['late_roots_only']=pop[:2048];m['fixed_development']=pop[2048:]
    sigs=put(T/'roles.gz',dict(m))
    policy=dict(base=BASE,sha_roles=sigs,count={k:len(a) for k,a in m.items()},exceptions=exceptions,
     official='P2, P2 camp, B2-NBC, Legacy, W40-TD, W-safe, C, H/F, frozen; no new starts or training. BV9 and XL parked.',
     baselines={k:d['arms'][k] for k in ['P','Width']},executable=d['build'],root_observation='Only visible state, rules, legal menu. No labels, actual RNG, seed, path from future or W decisions to proposer.',
     scope='POR-3 engineering, DEEP-1 reused development + case replay, fresh fixed cells separate from final roots. OD1 is historical training data; latter withheld from planner development only. All same donor siblings stay together. No independent population claim.',
     select='Final same-root panel from first 2048 sorted training identities (hold out ALL siblings from fixed). Round robin by act/room within hash order, take first slot from a fresh donor when feasible. Select one real decision per chosen battle by hash of locator, no value filter. Fixed: attached ranks then expand_panel over rest. Pilot engineering and iterations never see late roots.',
     matching='Conservative exact native sequence incl choices, separated by terminal / legal C / reveal. C near within 0.5 of highest W in kind. Misses remain. First-action only separate. Strict: all W picks. No extrapolation. Practical claims require later predeclared tolerance, otherwise descriptive.',
     fixed='Equal eight cells. Entry minus settled HP (death zero); bootstrap actual donor clusters. Old end-loss excluded only in DEEP portion. 0 extra and 0 natural scheduled.',
     deadlines=[BEGIN['start'],BEGIN['deadline']],floor=BEGIN['floor'],start=fh(T/'start.json'),source=ds.hash,
     files={f.relative_to(W).as_posix():fh(f) for f in [DEEP/'roster.gz',Q/'roster.gz',DEEP/'fight-map.gz',DEEP/'battle-order.json',U/'closed.json',TRACE/'closed.json',D/'handoff/SHA256SUMS',H/'lock.py']})
    h=put(T/'protocol.json',policy)
    assert h==put(D/'PROTOCOL.json',policy)
    print(h,policy['count'],len(exceptions))
if __name__=='__main__':split()
