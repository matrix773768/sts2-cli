"""Public card-state interface and enemy-specific win estimator. No future-menu arguments."""
from domain6 import *
from public6 import Value,fit,vector,greedy,rollout,state_at,menu,add,alternatives
from rp_source6 import DES,SPLIT,BOSSES,csv5,put5
from collections import defaultdict
import numpy as np

MODEL=JOB/'models'
WARM=MODEL/'warm.json.gz'

def raw():
    folds=read(SPLIT)['roles']
    train=set(folds['train'])
    rows=defaultdict(dict)
    for r in csv5('standard/measurements.csv'):
        s=int(r['seed'])
        if s in train and r['mode']=='full-no-manual':
            assert r['n']=='4' and r['enemy'] not in rows[s,r['key']]
            rows[s,r['key']][r['enemy']]=[float(r['p']),float(r['z'])]
    ind=read(open_pin(read(SPLIT)['old']))
    samples=[]
    for ref in ind['parts']:
        s=int(Path(ref['path']).name.split('.')[0])
        if s not in train:
            continue
        for t in read(open_pin(ref))['rows']:
            if (s,t['key']) in rows:
                y=rows[s,t['key']]
                samples.append(dict(seed=s,x=t['public'],y=[y[k][0] for k in BOSSES]+[y[k][1] for k in BOSSES],
                    key=t['key'],source='RP5-standard'))
    assert len(samples)==len(rows) and {r['seed'] for r in samples}==train
    return samples

def warm():
    gate()
    c=time.process_time()
    rows=raw()
    model=fit(rows)
    value=Value(model)
    score=value([r['x'] for r in rows])
    assert np.isfinite(score).all() and score.std()>0
    print(len(rows),model['worlds'],model['curve'],flush=True)
    print(put5(WARM,dict(model=model,cpu=time.process_time()-c,split=pin(SPLIT),
        labels=sha(FIVE/'results/standard/measurements.csv'))))

if __name__=='__main__':
    warm()
