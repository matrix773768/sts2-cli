"""Assign sources before looking at menus. No search of confirmation worlds."""
from domain7 import *
from rp_worlds import identity
from rp_pool5 import put5
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from collections import Counter
import traceback

PLAN=JOB/'design/partition.json'
SOURCE=JOB/'origins'
LAB=None
def plan():
    gate(200000000)
    prior=FIFTH/'design/new-worlds.json.gz'
    old5=read(prior)
    seen=old5['prior']+sum(old5['domains'].values(),[])
    assert all(identity(x['seed'])==x for x in seen)
    roles={}
    for role,n in [('engineering',4),('train',80),('dev',16),('held',40)]:
        roles[role]=[2120000000+int(sig(['risk7',HEAD,role,k]),16)%18000000 for k in range(n)]
    new=[identity(x) for x in sum(roles.values(),[])]
    for col in ['canon','master','low32','seed']:
        assert len({x[col] for x in new+seen})==len(new+seen)
    rp6=read(SIXTH/'design/worlds.json')['roles']
    assert set(sum(rp6.values(),[]))<=set(x['seed'] for x in seen)
    historical={k:v for k,v in rp6.items() if k!='held'}
    historical['dev']=historical['dev']+rp6['held']
    # The mechanism case and feasibility worlds have no role in model selection.
    for k in ('train','dev'):
        if 2042055839 in historical[k]:
            historical[k].remove(2042055839)
            historical['engineering'].append(2042055839)
    print(put5(PLAN,dict(created=now().isoformat(),base=HEAD,prior=pin(prior),policy=sha(POLICY),
          order=roles,old=historical,canon=new,protocol="O96-SF8 default single rollout per seed",
          reduction="fixed prefixes by role only, no replacement on attrition",no_old_initialization=True)))
    print('unique',len(seen),len(new),flush=True)

def once_seed(pair):
    global LAB
    role,seed=pair
    target=SOURCE/role/f'{seed}.json'
    if target.exists():
        return read(target)['status']
    from rp_labs import Lab2,FIX
    gate(300000000)
    started=time.time()
    meta=dict(seed=seed,role=role,policy=FIX,split=sha(PLAN))
    if LAB is None:
        LAB=Lab2(JOB/'workers'/f'natural-{os.getpid()}-{time.time_ns()}',FIX,False,'stage2')
        Finalize(None,LAB.close,exitpriority=5)
    f=target.with_suffix('.json.gz')
    try:
        x=read(f) if f.exists() else LAB.play(seed)
        assert x['seed']==seed and x['verified'] and x['identity']==FIX and not x['result']['invalid']
        w=x['world']
        assert w['status']==x['status'] and w['steps']==len(w['tape'])
        meta.update(status=x['status'],n=len(w['ov_fights']),steps=w['steps'],
              cpu=x['cpu_run']+x['cpu_proof'],file=pin(f) if f.exists() else put5(f,x))
    except Exception:
        meta.update(status='technical',error=traceback.format_exc()[-1350:])
        print(seed,meta['error'],flush=True)
        LAB.close()
        LAB=None
    put5(target,dict(meta,wall=time.time()-started))
    return meta['status']

def collect(n,groups):
    gate(2000000000)
    tasks=[(p,s) for p in groups for s in read(PLAN)['order'][p]]
    start=time.time()
    meter=Counter()
    with ProcessPoolExecutor(n) as pool:
        for i,status in enumerate(pool.map(once_seed,tasks)):
            meter[status]+=1
            if i<3 or i%8==7:
                print('processed',i+1,round(time.time()-start,2),'technical',meter['technical'],flush=True)
            if i>=2 and meter['technical']>=max(3,(i+1)//5):
                raise RuntimeError('origin recovery')
    print('processed',len(tasks),round(time.time()-start,2),'technical',meter['technical'])

if __name__=='__main__':
    if not PLAN.exists():
        plan()
    collect(int(sys.argv[1]),sys.argv[2:])
