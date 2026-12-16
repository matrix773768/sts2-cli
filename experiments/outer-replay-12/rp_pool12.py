"""Fixed domains. No filtering by outcomes. One native frozen rollout per seed."""
from domain12 import *
from rp_origins7 import PLAN,SOURCE,identity,once_seed,put5
from rp_plan9 import old_domains
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from collections import Counter
from rp_labs import FIX

RULE=JOB/'design/rules.json'
DOSE=JOB/'design/dose.json'
def allocate():
    prior,enc=old_domains()
    for f in [NINE,TEN,ELEVEN]:
        x=read(f/'results/config.json')
        assert x['historical']['hash']==sig(prior) and x['historical']['enc_hash']==sig(enc)
        assert x['policy']==sha(POLICY)
        prior+=x['canon']
    assert len(prior)==840 and len(enc)==81920
    # Hash ordering on an injective seed range. No retries on natural attrition.
    order={}
    for j,(role,n) in enumerate([('pilot',32),('train',4800),('dev',880),('held',256),('transfer',24)]):
        order[role]=sorted(range(1841000000+j*100000,1841000000+j*100000+n),
                           key=lambda s:sig(['replay12-v3',HEAD,role,s]))
    new=list(map(identity,sum(order.values(),[])))
    for k in ['seed','low32','canon','master']:
        c={a[k] for a in new}
        assert len(c)==len(new) and not c&{a[k] for a in prior+enc}
    return dict(order=order,canon=new,identity=FIX,head=HEAD,policy=sha(POLICY),contract=sha(CONTRACT),
       known=len(prior),digest=sig(prior),encoder=len(enc),encoder_hash=sig(enc),
       held='act 1+position%2. First eligible only per global interval. No substitution.',
       ranges={'1':[[1,4],[8,14]],'2':[[17,20],[24,30]]},assignment='prefixes only')
def poolmap(fn,tasks,n,limit,report=40,reserve=1400000000):
    todo=iter(tasks)
    at=time.time()
    done=0
    with ProcessPoolExecutor(n) as pool:
        q=set()
        while True:
            while len(q)<n+2:
                x=next(todo,None)
                if x is None:break
                gate(reserve)
                assert now()<limit
                q.add(pool.submit(fn,x))
            if not q:break
            ready,q=wait(q,return_when=FIRST_COMPLETED)
            for r in ready:
                done+=1
                yield r.result()
                if done%report==0:print('complete',done,round(time.time()-at,1),shutil.disk_usage(ASSET).free,flush=True)
    print('total',done,time.time()-at,flush=True)
def origins(role,n,seeds,limit):
    start=time.time()
    a=Counter()
    for t in poolmap(once_seed,[(role,s) for s in seeds],n,limit):
        a[t]+=1
        assert a['technical']<max(4,sum(a.values())*.05)
    rows=[read(SOURCE/role/f'{s}.json') for s in seeds]
    for x in rows:
        assert x['split']==sha(PLAN)
        if 'file' in x:open_pin(x['file'])
    stats=dict(n=len(rows),wall=time.time()-start,cpu=sum(x.get('cpu',0) for x in rows),
        failures=a['technical'],bytes=sum(f.stat().st_size for f in (SOURCE/role).glob('*')),workers=n)
    print(role,stats,flush=True)
    target=SOURCE/role/'manifest.json.gz'
    if not target.exists():put5(target,dict(stats=stats,plan=pin(PLAN),items=rows))
if __name__=='__main__':
    gate()
    if not PLAN.exists():
        assert sys.argv[1]=='pilot' and now()<LOCK
        print(put5(PLAN,dict(allocate(),time=now().isoformat())),flush=True)
    p=read(PLAN)
    for role in sys.argv[1:-1]:
        n=32 if role=='pilot' else read(RULE)['count'][role]
        if n:origins(role,int(sys.argv[-1]),p['order'][role][:n],LOCK if role=='pilot' else DATA)
