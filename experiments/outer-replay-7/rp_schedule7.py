"""Allocation by only measured throughput and precombat eligibility. Never rank fresh worlds."""
from rp_batch7 import *
from rp_worlds import identity
from rp_origins7 import once_seed
from rp_register7 import register

FROZEN=DES/'frozen.json.gz'
MORE=DES/'extra-train.json'
NAMES=['base','strat','expand','lowfit']
TEST=['confirm','multi','half','late','lateMulti','lateHalf','confirm2']
def freeze():
    gate(4000000000)
    assert not FROZEN.exists() and not (DES/'choices.json.gz').exists()
    h=fast(PH/'probe/closed.json.gz')
    rate=h['new']/(h['end']-h['start'])
    assert rate>14
    sched={k:[] for k in TEST}
    for u in list_problems(['held','late']):
        if u['kind'] not in ('one','multi'):
            continue
        late=u['role']=='late'
        for e in enemies(u,'readout'):
            if u['kind']=='one':
                for name,n,hp in ([('late',16,'full'),('lateHalf',8,'half')] if late else
                                   [('confirm',16,'full'),('confirm2',16,'full'),('half',8,'half')]):
                    sched[name].append(task(u,e,name,n,hp,1/3))
            else:
                name='lateMulti' if late else 'multi'
                sched[name].append(task(u,e,name,8,'full',1/3))
    doses={}
    refs={}
    for name,items in sched.items():
        doses[name]=make_plan(name,items)['n']
        refs[name]=pin(PH/name/'plan.json.gz')
    # Training extension disjoint from every initial allocation, before any model run.
    d=fast(PLAN)
    old5=read(open_pin(d['prior']))
    pool=old5['prior']+sum(old5['domains'].values(),[])+d['canon']+read(EXTRA)['canon']
    add=[identity(2070000000+int(sig(['risk7-extra',HEAD,k]),16)%16000000) for k in range(128)]
    for key in ('seed','low32','canon','master'):
        assert len(set(r[key] for r in pool+add))==len(pool)+len(add)
    put5(MORE,dict(order=add,role='train',rule='All 128 worlds, no replacements. Whole supplement only before training.'))
    cfg=dict(at=now().isoformat(),initial=pin(DESIGN),more=pin(MORE),source=pin(PLAN),extra=pin(EXTRA),
        probe_rate=rate,estimates=dict(probe_cpu=[.3084,.4446,.6711],probe_bytes=[39277,40915,45212],
            capacity=10000000000,projection_bytes=5200000000,rate_budget=11),
        n=doses,refs=refs,priority=TEST,
        test="confirm only: natural fresh all acts, 16 keys full HP; secondary confirm2 separate 16 for reliability. Two public hypothetical enemies per root (1 elite, 1 boss); compare per enemy. Multi and half HP separate. No change of selection.",
        timing="Last full training extension by minute 62. If not complete use only base series. No result-driven stopping. Incomplete assay blocks quarantined and retried intact on identical keys. Confirm2 only for split-dose diagnostic.",
        train=dict(arms=['resource','plain','progress','transfer'],primary='progress',seed=712162,draw=97126,
                   steps=2048,check=128,batch=128,lr=.00035,wd=.01,clip=2,criterion='BCE + conditional loss MSE + mean loss MSE (HP /20)',
                   objective='BCE + MSE (surviving L/20) + .025 * MSE (surviving squared L/20) + masked progress MSE except plain',
                   sampler='source world uniform, then observations uniform. Retain full menu including ties.',
                   transfer='BuildEncoder only from BV64-PROGRESS, never include prior battles in new totals'),
        stats=dict(resamples=10000,seed=71027,scale='HP',primary='resource minus progress; death in percentage points is model minus control',
                   order='enemy average within act then act average per world, worlds equal',ties='first listed: 0,1,2,skip',
                   multi=MULTI,one=SINGLETON,technical='whole cell; report incomplete world/cell, never zero-fill'),
        extension='one: 2 enemies x 2 keys. multi: 2 x 1. First bin available in each act: one random enemy x 1. One pre-elite or pre-Boss snapshot x 1 at actual HP.')
    print('readout',doses,sum(doses.values()),flush=True)
    print(put5(FROZEN,cfg))

def additional(mode,n):
    gate(1500000000)
    seeds=[x['seed'] for x in read(open_pin(fast(FROZEN)['more']))['order']]
    if mode=='supplement':
        with ProcessPoolExecutor(n) as ex:
            for i,status in enumerate(ex.map(once_seed,[('train',s) for s in seeds]),1):
                if i%16==0:
                    print('new source',i,flush=True)
        with ProcessPoolExecutor(n) as ex:
            data=list(ex.map(register,[('train',s,False) for s in seeds]))
        print('additional',len(data),sum(1 for m in data if m.get('technical')),flush=True)
    if mode in ('supplement','more'):
        todo=[]
        for seed in seeds:
            picked=set()
            for u in getworld(seed).values():
                kind=u['kind']
                if kind in ('one','multi'):
                    for e in enemies(u,'more'):
                        todo.append(task(u,e,'more',2 if kind=='one' else 1,prob=1/3))
                if kind.startswith('bin') or kind in ('EliteBefore','BossBefore'):
                    code=(u['act'],kind.startswith('bin'))
                    if code in picked:
                        continue
                    picked.add(code)
                    e=order([u['id'],'additional'],ALL[u['region']])[0]
                    todo.append(task(u,e,'more',1,'full' if code[1] else 'actual',1/6))
        print('more',make_plan('more',todo,[pin(LIB/f'{s}.json.gz') for s in seeds])['n'],flush=True)
        main(n,['more'],62)

if __name__=='__main__':
    if sys.argv[1]=='freeze':
        freeze()
    else:
        additional(sys.argv[1],int(sys.argv[2]))
