"""Paired inclusion-exclusion contrasts; no utility is averaged across phase scales."""
from domain6 import *
from rp_extend6 import DOSE
from rp_batch6 import PHASE,put5,DES,rows,run_tasks,BOSSES,ProcessPoolExecutor
from itertools import product
from statistics import mean,stdev

MAPPING=DES/'interaction.json.gz'

def corners(i,j):
    return [[i,j],[i,3],[3,j],[3,3]]

def contrast(seed,i,j,enemy,tag):
    obs=[[r for r in rows(seed,q,tag) if r['enemy']==enemy] for q in corners(i,j)]
    assert len({sig([[r['key'],r['actor']] for r in t]) for t in obs})==1
    values=[a['win']-b['win']-c['win']+d['win'] for a,b,c,d in zip(*obs,strict=True)]
    return dict(seed=seed,i=i,j=j,enemy=enemy,n=len(values),interaction=mean(values),
        error=stdev(values)/len(values)**.5,paired=values)

def mapping():
    table=[]
    pairs=[]
    for s in read(DOSE)['dual']:
        allrows=[contrast(s,i,j,e,'two') for i,j,e in product(range(3),range(3),BOSSES)]
        table.extend(allrows)
        largest=max(allrows,key=lambda t:abs(t['interaction']))
        smallest=min([t for t in allrows if (t['i'],t['j'])!=(largest['i'],largest['j'])],
            key=lambda t:abs(t['interaction']))
        for rule,r in [('largest',largest),('control',smallest)]:
            pairs.append(dict(rule=rule,**r))
    put5(MAPPING,dict(table=table,pairs=pairs,prior=pin(PHASE/'two.json.gz')))

def run(workers):
    if not MAPPING.exists():
        mapping()
    tasks={}
    for r in read(MAPPING)['pairs']:
        for q in corners(r['i'],r['j']):
            tasks[r['seed'],tuple(q)]=[r['seed'],q,'interaction',4]
    with ProcessPoolExecutor(workers) as pool:
        run_tasks(pool,'interaction',tasks.values())
    out=[contrast(r['seed'],r['i'],r['j'],r['enemy'],'interaction') for r in read(MAPPING)['pairs']]
    print(put5(PHASE/'interactions.json.gz',dict(pairs=out,selected=pin(MAPPING))))

if __name__=='__main__':
    run(int(sys.argv[1]))
