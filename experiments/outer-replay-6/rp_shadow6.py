"""Inspect the locked pre-defense peaks on another domain, never used to resubmit."""
from domain6 import *
from rp_batch6 import run_tasks,PHASE,DES,put5,ProcessPoolExecutor
from rp_search6 import LOCK,ARMS,SPACE
from rp_export6 import signals,sample,dump,problem,names,contrast
from rp_audit6 import verify
from random import Random
from collections import Counter

PLAN=DES/'diagnostic.json.gz'

def run(n):
    if not PLAN.exists():
        assert not (PHASE/'confirm.json.gz').exists()
        cases=[]
        for r in read(LOCK)['entries']:
            s=r['seed']
            q={a:r['arms'][a]['top'] for a in ARMS}
            q.update(rule=r['picks']['rule'],history=r['picks']['history'],
                random=list(Random(sig(['single-random',s])).choice(SPACE)))
            cases.append(dict(seed=s,actions=q))
        put5(PLAN,dict(at=now().isoformat(),sources=pin(LOCK),cases=cases,n=8,
            purpose='diagnostic before replacement; no reading or reuse of confirm keys, no resubmission'))
    jobs={}
    cfg=read(PLAN)
    for case in cfg['cases']:
        s=case['seed']
        for q in case['actions'].values():
            jobs[s,tuple(q)]=[s,q,'shadow',cfg['n']]
    with ProcessPoolExecutor(n) as pool:
        reg=run_tasks(pool,'shadow',jobs.values())
    table=[]
    by={}
    for c in cfg['cases']:
        s=c['seed']
        by[s]={}
        for a,q in c['actions'].items():
            vals=signals(sample(s,q,'shadow'))
            by[s][a]=vals['p']
            table.append(dict(seed=s,arm=a,seq=q,names=names(problem(s),q),**vals))
    checked=[]
    for job,ref in zip(reg['tasks'],reg['receipts'],strict=True):
        checked.append(verify([*job[:3],ref]))
    dump('pre_defense.csv',table)
    dump('pre_contrasts.csv',[contrast(a,b,by) for a in ARMS for b in ('rule','random','history')])
    print(put5(JOB/'audit/shadow.json.gz',dict(records=checked,group='shadow',total=sum((Counter(r['counts']) for r in checked),Counter()))))

if __name__=='__main__':
    run(int(sys.argv[1]))
