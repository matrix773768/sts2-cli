"""Immutable endpoint queries. Reuse by full problem + picks + namespace + both streams."""
from domain6 import *
from rp_assay6 import *
from rp_value6 import WARM,Value,greedy,rollout,state_at
from collections import Counter
import itertools
from statistics import fmean

PLAN=DES/'training.json.gz'
STORE=JOB/'samples'
PHASE=JOB/'phase'
BUDGET=DES/'dose.json'

def plan():
    assert read(JOB/'pilot/passed.json')['ready']==pin(READY)
    roles=read(READY)['eligible']
    n=len(roles['train'])
    assert n>=4 and roles['held']
    data=dict(folds=roles,ready=pin(READY),warm=pin(WARM),dual=roles['train'][:4],
        two_k=2,paired_k=2,discover=2,challenge=4,confirm=8,follow='warm',candidates=10,
        objective='3 equal single win probabilities; stage progress used only inside each enemy',
        closure='one recorded future. All four choices under the same frozen V0 policy',
        natural=roles['held'][:4],primary='Q-V',exposed='RP5 supplement, unused by all fits',
        held_policy=['rule','V','Q','history','R','E','M'])
    if not BUDGET.exists():
        put5(BUDGET,data)
    assert data==read(BUDGET)
    value=Value(read(WARM)['model'])
    examples=[]
    for role in ('train','dev'):
        for s in roles[role]:
            u=checked(s)
            seq,trace=rollout(u,greedy(value))
            branches=[]
            for j in range(4):
                options=[]
                for i in range(4):
                    v,_=rollout(u,greedy(value),seq[:j]+[i])
                    options.append(v)
                    if i==seq[j]:
                        assert v==seq
                branches.append(dict(prefix=seq[:j],options=options))
            examples.append(dict(seed=s,role=role,seq=seq,trace=trace,branches=branches))
    print(put5(PLAN,dict(spec=pin(BUDGET),rows=examples)))

def identity(u,seq,tag,n):
    return dict(domain=NATIVE,problem=sig(u),sequence=seq,tag=tag,n=n,
        state=sig(endpoint(u,seq)),version=read(READY)['backend']['sha256'],
        policy=read(JOB/'start.json')['policy'],engine=FIX,keys=[
            [e,k,str(q['key']),actor] for e in BOSSES for k in range(n)
            for q,actor in [query(u,seq,e,k,tag)]])

def path(seed,seq,tag):
    assert tag.replace('-','').isalnum()
    return STORE/tag/str(seed)/(''.join(map(str,seq))+'.json.gz')

def rows(seed,seq,tag):
    return read(path(seed,seq,tag).with_suffix('.receipt'))['labels']

def evaluate(item):
    seed,seq,tag,n=item
    gate(350000000)
    u=checked(seed)
    dest=path(seed,seq,tag)
    cfg=identity(u,seq,tag,n)
    rec=dest.with_suffix('.receipt')
    if rec.exists():
        oldref=read(rec)
        assert oldref['spec']==cfg and pin(dest)==oldref['payload']
        return pin(rec)
    if dest.exists():
        result=read(dest)
        assert result['spec']==cfg
        samples=result['samples']
    else:
        samples=[]
        try:
            for enemy,k,key,actor in cfg['keys']:
                m=fight(u,seq,enemy,k,tag)
                assert m['label']['actor']==actor and m['label']['key']==key
                samples.append(m)
        except Exception:
            put5(dest.parent/f'failure-{time.time_ns()}.json.gz',dict(cfg=cfg,partial=samples,error=traceback.format_exc()))
            raise
        put5(dest,dict(spec=cfg,samples=samples))
    assert len(samples)==n*3
    return put5(rec,dict(spec=cfg,payload=pin(dest),labels=[m['label'] for m in samples]))

def run_tasks(pool,name,tasks):
    tasks=list(tasks)
    dst=PHASE/(name+'.json.gz')
    start=time.time()
    if dst.exists():
        assert read(dst)['tasks']==tasks
        return read(dst)
    assert len({(s,tuple(q),t) for s,q,t,n in tasks})==len(tasks)
    print(name,len(tasks),'endpoints',sum(t[3]*3 for t in tasks),'fights',flush=True)
    refs=[]
    for i,ref in enumerate(pool.map(evaluate,tasks),1):
        refs.append(ref)
        if i%12==0 or i==len(tasks):
            print(name,i,'/',len(tasks),'elapsed',round(time.time()-start,2),flush=True)
    obj=dict(tasks=tasks,receipts=refs,dispatch=start,complete=time.time())
    put5(dst,obj)
    return obj

def train_tasks():
    b=read(BUDGET)
    for r in read(PLAN)['rows']:
        seen=set()
        for v in r['branches']:
            for seq in v['options']:
                if tuple(seq) not in seen:
                    seen.add(tuple(seq))
                    yield [r['seed'],seq,'paired',b['paired_k']]
        assert len(seen)==13

def dual_tasks():
    b=read(BUDGET)
    for s in b['dual']:
        for seq in itertools.product(range(4),repeat=2):
            yield [s,list(seq),'two',b['two_k']]

def collect(workers):
    gate(800000000)
    if not PLAN.exists():
        plan()
    with ProcessPoolExecutor(workers) as pool:
        run_tasks(pool,'two',dual_tasks())
        run_tasks(pool,'paired',train_tasks())

if __name__=='__main__':
    collect(int(sys.argv[1]))
