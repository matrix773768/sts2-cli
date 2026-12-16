"""Three finite searches. Only these agents may observe the complete menu list."""
from domain6 import *
from rp_assay6 import worker,STAGE,checked,put5
from rp_batch6 import evaluate,rows,run_tasks,PHASE,DES,BOSSES,ProcessPoolExecutor
from rp_learn6 import DOSE,FROZEN,PUBLIC,Value,state_at
from rp_aux6 import AUX,RULE
from statistics import fmean
from collections import defaultdict
from itertools import product,combinations
from random import Random

SPACE=list(product(range(4),repeat=4))
LOCK=DES/'submitted.json.gz'
SEARCH=JOB/'search'
ARMS=('R','E','M')

def summary(obs):
    n=len(obs)
    return dict(p=fmean(t['won'] for t in obs),hp=fmean(t['paid'] for t in obs),
        z=[fmean(t['z'] for t in obs if t['enemy']==e) for e in BOSSES],
        rates=[fmean(t['won'] for t in obs if t['enemy']==e) for e in BOSSES],n=n)

def attributes(records,x):
    def percentile(j):
        return fmean((t['z'][j]<x['z'][j])+.5*(t['z'][j]==x['z'][j]) for t in records)
    return x['p'],fmean(percentile(j) for j in range(3)),x['hp'],-x['index']

def leaders(records,g):
    assert records
    best=max(records,key=lambda t:attributes(records,t))
    specialists=[max(records,key=lambda t:(t['rates'][j],t['z'][j],-t['index'])) for j in range(3)]
    def diverse(t):
        return (t['p']==0,sum(i!=j for i,j in zip(best['seq'],t['seq'])),t['index'])
    return [best,specialists[(g-1)%3],max(records,key=diverse)],specialists

def proposal(u,arm,g,history,value):
    """One random, single-site or joint proposal per track. No cross-arm sharing of scores."""
    s=u['seed']
    seen={tuple(a['seq']) for a in history}
    pool=[a for a in history if a['inside']]
    parents,_=leaders(pool,g)
    out=[]
    for j,t in enumerate(parents):
        rng=Random(sig(['rp6/prop',s,g,j,'uniform' if arm=='R' else 'mutation']))
        if arm=='R':
            possible=[x for x in SPACE if x not in seen]
            base=None
        else:
            base=t['seq']
            order=1 if j!=1 else 2
            possible=[x for x in SPACE if x not in seen and sum(a!=b for a,b in zip(x,base))==order]
            if not possible:
                possible=[x for x in SPACE if x not in seen and sum(a!=b for a,b in zip(x,base))<=2]
        shortlist=rng.sample(possible,min(8,len(possible)))
        mode='uniform'
        scores=None
        if arm=='M' and j!=1:
            scores=value([state_at(u,v) for v in shortlist]).tolist()
            mode='high' if j==0 else 'low'
            sel=(max if j==0 else min)(range(len(scores)),key=lambda i:scores[i])
            prob=1.
        else:
            sel=0
            prob=1/len(possible)
        seq=shortlist[sel]
        seen.add(seq)
        out.append(dict(seq=list(seq),parent=base,g=g,mode=mode,space=len(possible),prob=prob,
            conditioning='shortlist' if scores else 'unseen legal proposals',shortlist=shortlist,scores=scores))
    return out

def bill(task):
    s,q,tag,k=task
    dest=SEARCH/'meter'/str(s)/(''.join(map(str,q))+'.json')
    if dest.exists():
        d=read(dest)
        open_pin(d['receipt'])
        return d
    lab=worker(STAGE)
    c=lab.cpu()
    ref=evaluate(task)
    d=dict(receipt=ref,total=lab.cpu()-c)
    put5(dest,d)
    return d

def archive(pool,b,policies):
    goal=b['search_cap']
    data={s:{a:dict(records=[],meter=0.,init=q['rule']['seq']) for a in ARMS} for s,q in policies.items()}
    for g in range(4):
        dest=SEARCH/f'round-{g}.json.gz'
        if dest.exists():
            data={int(k):v for k,v in read(dest).items()}
            continue
        planned={}
        todo={}
        for s,actions in data.items():
            u=checked(s)
            for arm,t in actions.items():
                if t['meter']>=goal:
                    continue
                c=time.process_time()
                if g==0:
                    todo[s,arm]=[dict(seq=t['init'],mode='rule',g=0,prob=1.)]
                else:
                    value=Value(read(FROZEN)['V']) if arm=='M' else None
                    todo[s,arm]=proposal(u,arm,g,t['records'],value)
                t['meter']+=time.process_time()-c
        # Process one child per arm and stop scheduling an arm after the cap.
        for j in range(3 if g else 1):
            jobs={}
            for (s,a),proposals in todo.items():
                if data[s][a]['meter']<goal:
                    q=proposals[j]['seq']
                    jobs[s,tuple(q)]=[s,q,'discover',b['discover']]
            costs=dict(zip(jobs,pool.map(bill,jobs.values()),strict=True))
            for (s,a),proposals in todo.items():
                t=data[s][a]
                if t['meter']>=goal:
                    continue
                c=time.process_time()
                v=proposals[j]
                d=costs[s,tuple(v['seq'])]
                obs=read(open_pin(d['receipt']))['labels']
                record=dict(**summary(obs),**v,index=len(t['records']),measurement=d['total'])
                t['meter']+=time.process_time()-c+d['total']
                t['records'].append(dict(record,elapsed=t['meter'],inside=t['meter']<=goal))
            print('generation',g,j,len(jobs),'requested',now().isoformat(),flush=True)
        put5(dest,{str(s):v for s,v in data.items()})
    return data

def run(workers):
    b=read(DOSE)
    assert read(PUBLIC)['frozen']==pin(FROZEN)
    policies={r['seed']:r['choices'] for r in read(PUBLIC)['rows']}
    assert read(AUX)['original']==pin(PUBLIC)
    for r in read(AUX)['entries']:
        policies[r['seed']].update(r['choices'])
    assert list(policies)==b['folds']['held']
    if not LOCK.exists():
        with ProcessPoolExecutor(workers) as pool:
            data=archive(pool,b,policies)
            test={}
            for s,arms in data.items():
                for arm,t in arms.items():
                    c=time.process_time()
                    initial=t['init']
                    winners,expert=leaders([r for r in t['records'] if r['inside']],4)
                    top=winners[0]['seq']
                    t.update(top=top,specialists=[r['seq'] for r in expert])
                    # An unchanged representative also receives the same extra keys.
                    for q in (initial,top):
                        test[s,tuple(q)]=[s,q,'challenge',b['challenge']]
                    t['meter']+=time.process_time()-c
            run_tasks(pool,'challenge',test.values())
        entries=[]
        for s,arms in data.items():
            picks={k:r['seq'] for k,r in policies[s].items()}
            for arm,t in arms.items():
                c=time.process_time()
                a,z=[summary(rows(s,q,'challenge')) for q in (t['init'],t['top'])]
                chosen=t['top'] if z['p']>a['p'] else t['init']
                picks[arm]=chosen
                t.update(defender=a,challenger=z,chosen=chosen,discovery=summary(rows(s,chosen,'discover')))
                t['meter']+=time.process_time()-c
            assert set(picks)==set(b['held_policy']+read(RULE)['extra'])
            entries.append(dict(seed=s,arms=arms,picks=picks))
        put5(LOCK,dict(entries=entries,public=pin(PUBLIC),extra=pin(AUX),challenge=pin(PHASE/'challenge.json.gz'),
            at=now().isoformat(),configuration=pin(DOSE),code=sha(HERE/'rp_search6.py')))
    print('submissions',pin(LOCK),flush=True)

def confirmation(workers):
    b=read(DOSE)
    jobs={}
    for r in read(LOCK)['entries']:
        for name,seq in r['picks'].items():
            jobs[r['seed'],tuple(seq)]=[r['seed'],seq,'confirm',b['confirm']]
    with ProcessPoolExecutor(workers) as pool:
        run_tasks(pool,'confirm',jobs.values())

if __name__=='__main__':
    {'search':run,'confirm':confirmation}[sys.argv[1]](int(sys.argv[2]))
