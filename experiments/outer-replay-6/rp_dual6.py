"""Post-fit replication across the complete small search space. Training worlds only."""
from domain6 import *
from rp_audit6 import verify
from rp_batch6 import ProcessPoolExecutor,run_tasks,put5,checked,dual_tasks,rows,DES
from rp_search6 import attributes,summary
from rp_export6 import dump,inv,names
from rp_learn6 import FROZEN
from statistics import fmean
from collections import defaultdict,Counter

PLAN=DES/'two-fresh.json.gz'
def lock():
    candidates=defaultdict(list)
    for s,q,tag,n in dual_tasks():
        assert checked(s)['role']=='train'
        values=summary(rows(s,q,tag))
        candidates[s].append(dict(seq=q,index=len(candidates[s]),**values))
    groups=[]
    for s,c in candidates.items():
        u=checked(s)
        assert len(c)==16
        earlier=[m['history'] for m in u['menus'][:2]]
        best=max(c,key=lambda x:attributes(c,x))
        groups.append(dict(seed=s,discovery=c,history=earlier,winner=best['seq']))
    assert len(groups)==4
    print(put5(PLAN,dict(groups=groups,n=4,fit=pin(FROZEN),prior=pin(JOB/'phase/two.json.gz'),
        at=now().isoformat(),purpose='independent read on registered 16-way peaks after training, no feedback')))

def run(workers):
    plan=read(PLAN)
    jobs=[[s,q,'two-fresh',plan['n']] for s,q,t,k in dual_tasks()]
    with ProcessPoolExecutor(workers) as pool:
        reg=run_tasks(pool,'two-fresh',jobs)
    checked_refs=[]
    results=[]
    for job,ref in zip(jobs,reg['receipts'],strict=True):
        s,q,t,n=job
        r=verify([s,q,t,ref])
        checked_refs.append(r)
        a=read(open_pin(ref))
        results.append(dict(seed=s,seq=q,tag=t,spec=a['spec'],endpoint=inv(checked(s),q),
            rows=[{k:v[k] for k in ('actor','key','enemy','k','hp','paid','won','stage','z','end','trace','live')}
                  for v in a['labels']]))
    comparisons=[]
    for g in plan['groups']:
        s=g['seed']
        c=g['discovery']
        q=g['winner']
        history=g['history']
        prior=next(x for x in c if x['seq']==q)
        fresh={tuple(x['seq']):summary(rows(s,x['seq'],'two-fresh'))['p'] for x in c}
        comparisons.append(dict(seed=s,seq=q,names=names(checked(s),q),history=history,
            history_names=names(checked(s),history),discovery=prior['p'],first_mean=fmean(x['p'] for x in c),
            first_history=next(x['p'] for x in c if x['seq']==history),fresh=fresh[tuple(q)],
            fresh_mean=fmean(fresh.values()),fresh_history=fresh[tuple(history)]))
    dump('two_fresh.csv',comparisons)
    dump('two_fresh.json.gz',dict(records=results,design=plan))
    print(put5(JOB/'audit/two-fresh.json.gz',dict(group='two-fresh',records=checked_refs,
        total=sum((Counter(r['counts']) for r in checked_refs),Counter()))))

if __name__=='__main__':
    if sys.argv[1]=='lock':
        lock()
    else:
        run(int(sys.argv[1]))
