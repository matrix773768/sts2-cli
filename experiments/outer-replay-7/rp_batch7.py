"""Production ledger. One atomic unit covers all actions and all keys of a single comparison."""
from rp_register7 import *
import itertools,concurrent.futures,statistics,random
from functools import lru_cache
from hashlib import sha256

PH=JOB/'phases'
DATA=JOB/'samples'
DESIGN=DES/'dose.json'
SINGLETON=[[i] for i in range(4)]
MULTI=[[0,1],[1,2],[2,0],[3,3]]
FOUR=[[0,1,2,0],[1,2,0,1],[2,0,1,2],[3,3,3,3]]
@lru_cache(256)
def getworld(s):
    return {u['id']:u for u in fast(LIB/f'{s}.json.gz')['problems']}

def problem(key):
    if key.endswith('-chance'):
        row=fast(JOB/'future'/'panel'/(key+'.json.gz'))
        assert row['id']==key and row['role']=='held' and row['act']==1
        return row
    return getworld(int(key.split('-')[0]))[key]

def actions(u):
    return {0:[[]],1:SINGLETON,2:MULTI,4:FOUR}[len(u['menus'])]

def list_problems(groups):
    for role,s,old in assignments():
        if role in groups:
            yield from getworld(s).values()

def order(key,values):
    return sorted(values,key=lambda t:sig(['risk7-allocation',key,t]))

def enemies(u,tag):
    g=ALL[u['region']]
    return [order([u['id'],tag],h)[0] for h in (g[:3],g[3:])]

def task(u,e,tag,n,hp='full',prob=1.,only_skip=False):
    h=u['start']['max']
    if hp=='half':
        hp=max(1,h//2)
    if hp=='actual':
        hp=u['start']['hp']
    return dict(id=u['id'],group=tag,enemy=e,hp=hp,n=n,prob=prob,
        moves=[[3]] if only_skip else actions(u),role=u['role'],seed=u['seed'])

def config(t):
    u=problem(t['id'])
    assert (u['seed'],u['role'])==(t['seed'],t['role'])
    domain=t['group']+'/'+u['id']
    return dict(t=t,input=sig(u),strategy=sha(POLICY),protocol=PROTOCOL,backend=sha(JOB/STAGE/'backend.json'),
        domain=domain,constructs=[sig(endpoint(u,x)) for x in t['moves']])

def locations(t):
    p=DATA/t['group']/str(t['seed'])/(sig(t)[:24]+'.json.gz')
    return p,p.with_suffix('.receipt')

def has(t):
    return locations(t)[1].exists()

def measure(t):
    gate(800000000)
    u=problem(t['id'])
    dest,rec=locations(t)
    cfg=config(t)
    if rec.exists():
        rr=fast(rec)
        assert rr['config']==sig(cfg) and pin(dest)==rr['payload']
        return pin(rec)
    if dest.exists():
        data=fast(dest)
        assert data['cfg']==cfg
        records=data['records']
    else:
        records=[]
        try:
            for j,x in enumerate(t['moves']):
                for k in range(t['n']):
                    check()
                    row=fight(u,x,t['enemy'],t['hp'],cfg['domain'],k)
                    records.append(dict(k=k,action=j,**row))
        except Exception:
            error=traceback.format_exc()
            failed=put5(dest.parent/f'failed-{time.time_ns()}.json.gz',dict(cfg=cfg,partial=records,error=error))
            if 'assertion failed: ended' not in error or t['role'] not in ('held','late'):
                raise
            print('unresolved',t['id'],t['enemy'],len(records),flush=True)
            # A dead collector must not process more jobs. Never retain a partial comparison.
            from rp_query7 import BANK
            lab=BANK.pop(STAGE)
            try:
                lab.close()
            except OSError:
                pass
            return {'missing':failed}
        put5(dest,dict(cfg=cfg,records=records))
    assert len(records)==t['n']*len(t['moves'])
    flat=[dict(k=r['k'],a=r['action'],**r['label'],play=r['play'],verify=r['verify'],proof=sig(r['proof'])) for r in records]
    return put5(rec,dict(config=sig(cfg),t=t,payload=pin(dest),rows=flat))

def make_plan(name,tasks,extra=None):
    f=PH/name/'plan.json.gz'
    assert len({sig(t) for t in tasks})==len(tasks)>0
    data=dict(tasks=tasks,n=sum(t['n']*len(t['moves']) for t in tasks),details=extra)
    if f.exists():
        assert fast(f)==data
    else:
        put5(f,data)
    return data

def meter(name):
    f=PH/name/'plan.json.gz'
    t=fast(f)['tasks']
    return sum(len(x['moves'])*x['n'] for x in t if has(x)),len(t)

def run_tasks(name,pool,n,deadline):
    gate(1000000000)
    f=PH/name/'plan.json.gz'
    tasks=fast(f)['tasks']
    complete=f.with_name('closed.json.gz')
    if complete.exists():
        return fast(complete)
    seen={sig(t):pin(locations(t)[1]) for t in tasks if has(t)}
    batch=[t for t in order(['shuffle',name],tasks) if not has(t)]
    begin=time.time()
    cnt=0
    submitted=0
    pending={}
    print('begin',name,len(tasks),len(seen),'planned',fast(f)['n'],now().isoformat(),flush=True)
    while pending or submitted<len(batch):
        while submitted<len(batch) and len(pending)<n*2 and now()<deadline:
            gate(900000000)
            t=batch[submitted]
            pending[pool.submit(measure,t)]=t
            submitted+=1
        if not pending:
            break
        done,_=concurrent.futures.wait(pending,timeout=12,return_when=concurrent.futures.FIRST_COMPLETED)
        for v in done:
            t=pending.pop(v)
            seen[sig(t)]=v.result()
            cnt+=len(t['moves'])*t['n']
            if len(seen)%30==0 or len(seen)<=3:
                print(name,len(seen),len(tasks),'new',cnt,'elapsed',round(time.time()-begin,2),flush=True)
    missing={k:v['missing'] for k,v in seen.items() if 'missing' in v}
    lost=sum(t['n']*len(t['moves']) for t in tasks if sig(t) in missing)
    result=dict(start=begin,end=time.time(),new=cnt-lost,plan=pin(f),refs={k:v for k,v in seen.items() if k not in missing},
                missing=missing,complete=len(seen)==len(tasks))
    print('end',name,len(seen),cnt,'elapsed',round(time.time()-begin,2),flush=True)
    if result['complete']:
        put5(complete,result)
    else:
        put5(f.with_name(f'partial-{time.time_ns()}.json.gz'),result)
    return result

def lock():
    gate(1600000000)
    pilots=[]
    for reg,ids in ALL.items():
        for e in ids:
            path=ENG/(e+'.json.gz')
            v=fast(path)
            assert v['summary']['n']==4
            pilots.append(dict(v['summary'],bytes=path.stat().st_size,ref=pin(path)))
    lib=[pin(LIB/f'{s}.json.gz') for r,s,h in assignments()]
    d=dict(at=now().isoformat(),partition=pin(PLAN),late=pin(EXTRA),sources=lib,pilots=pilots,backend=pin(JOB/STAGE/'backend.json'),
        metric='HP saved vs resource, matched enemy, equal encounter then equal act then equal world. Full HP. one single-menu root per available act; multi separate. All 40 fresh allocations, no replacement. Late panel separate.',
        eligibility='ordinary or elite reward, 3+skip only. One/multi deterministic uniform hash among eligible roots. Other bins one per third. No performance selection. H and RP6 separate. Death retained, incomplete groups excluded intact.',
        doses='2 skip-only probe keys for each enemy at one menu per training world and act. 1-2 training keys per cell. 2 dev. Held 16/8/4 or 2 chosen on throughput alone before fitting, half HP and multi secondary. Each arm evaluated on identical measurements.',
        strat='One additional enemy with max 1[split death]+absolute paired net loss spread divided by cap. Break ties toward intermediate mean net/cap then fixed hash. All actions, full HP, separate streams. Selection conditional on six observed probes is deterministic.',
        timing='No training expansion after 14:25. Last dispatch 15:10:40. Complete model freeze before fresh labels. Supervisor 15:16:40. No confirmation tuning.',
        models='resource, BV64 with second moment, BV64 with second moment and progress (primary). Same minibatches, no historical checkpoint. Best dev jointly scored on death, conditional HP, unconditioned mean. No initial Q or tree search.',
        funding='10 decimal GB logical cap. Keep >=110 GB after 2 GB reserve and next batch. Projection after skip probes. No 100k quota.')
    print(put5(DESIGN,d),flush=True)

def fit_plan():
    if not DESIGN.exists():
        lock()
    tasks={name:[] for name in ('probe','base','dev','expand','lowfit')}
    for u in list_problems(['train','dev']):
        kind=u['kind']
        es=ALL[u['region']]
        if u['role']=='dev':
            if kind in ('one','multi'):
                for e in enemies(u,'dev'):
                    tasks['dev'].append(task(u,e,'dev',2,prob=1/3))
            continue
        if kind=='one':
            for e in es:
                tasks['probe'].append(task(u,e,'probe',2,only_skip=True))
        if kind in ('one','multi','four'):
            for e in enemies(u,'base'):
                tasks['base'].append(task(u,e,'base',2 if kind!='multi' else 1,prob=1/3))
            if kind=='one':
                tasks['lowfit'].append(task(u,order([u['id'],'lowfit'],es)[0],'lowfit',1,'half',1/6))
        elif kind.startswith('bin'):
            tasks['expand'].append(task(u,order([u['id'],'expand'],es)[0],'expand',1,'full',1/6))
        else:
            # Natural resources in the source, standardized manual potion protocol in the assay.
            hp=order([u['id'],'hp'],['actual','half','full'])[0]
            # Pair pre/post from each camp or shop on the same enemy.
            akey=u['id'].replace('After','Before')
            e=order([akey,'snap'],es)[0]
            tasks['base'].append(task(u,e,'base',1,hp,1/6))
    for name,items in tasks.items():
        d=make_plan(name,items)
        print('plan',name,len(items),d['n'],flush=True)

def strat_plan():
    rows=fast(PH/'probe/closed.json.gz')
    assert rows['complete']
    buckets={}
    for ref in rows['refs'].values():
        v=fast(open_pin(ref))
        assert v['t']['role']=='train'
        t=v['t']
        a,b=v['rows']
        h=a['start']
        swing=abs(a['net']-b['net'])/h
        value=[int(a['won']!=b['won'])+swing,-abs((a['net']+b['net'])/(2*h)-.5),sig(t)]
        buckets.setdefault(t['id'],[]).append([value,t['enemy']])
    tasks=[]
    for key,scores in sorted(buckets.items()):
        assert len(scores)==6
        tasks.append(task(problem(key),max(scores)[1],'strat',2))
    print('strat',make_plan('strat',tasks,buckets)['n'],flush=True)

def main(n,names,minute):
    deadline=min(START+timedelta(minutes=minute),CUTOFF)
    if 'probe' in names:
        fit_plan()
    with ProcessPoolExecutor(n) as pool:
        for name in names:
            if name=='strat':
                strat_plan()
            if name.startswith(('confirm','late','half','multi')):
                assert (DES/'choices.json.gz').exists()
            if not run_tasks(name,pool,n,deadline)['complete']:
                break

if __name__=='__main__':
    main(int(sys.argv[1]),sys.argv[3:],int(sys.argv[2]))
