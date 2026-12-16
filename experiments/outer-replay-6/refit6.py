"""Offline parity test. NumPy only. No world replay, training on the registered pair split."""
import os
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[var]='1'

from draft6 import Episode,archive
from public6 import Value,qfit,ranker,greedy,simple
import numpy as np
from statistics import fmean

def run():
    problems=archive('problems.json.gz')
    held={u['seed']:u for u in problems if u['role']=='held'}
    train={u['seed'] for u in problems if u['role']=='train'}
    dev={u['seed'] for u in problems if u['role']=='dev'}
    pairs=archive('pairs.json.gz')['pairs']
    data=[p for p in pairs if p['role']=='train']
    assert {p['seed'] for p in data}==train
    weights=archive('models.json.gz')
    model=weights['frozen']
    v0=Value(weights['warm']['model'])
    assert not set(model['V']['worlds'])&(dev|set(held))
    assert not set(weights['warm']['model']['worlds'])&(dev|set(held))
    for p in data:
        e=Episode(next(u for u in problems if u['seed']==p['seed']))
        for i in p['prefix']:
            e.step(i)
        obs=e.observe()
        assert obs['state']==p['state'] and obs['options']==p['menu'] and obs['step']==p['step']
        assert all(fmean(l['observed'])==l['delta'] for l in p['labels'])
    q=qfit(data,v0)
    cold=qfit(data,None)
    for name,w in [('Q',q),('Qcold',cold)]:
        np.testing.assert_allclose(w['coef'],model[name]['coef'],rtol=1e-9,atol=1e-12)
    policies=dict(rule=simple,V=greedy(Value(model['V'])),Q=ranker(q,v0),V0=greedy(v0),
        resource=greedy(Value(model['resource'])),Qr=ranker(weights['dense']['model'],v0),
        Qcold=ranker(cold,None))
    lock=archive('public.json.gz')
    total=0
    for row in lock['main']['rows']+lock['supplement']['entries']:
        u=held[row['seed']]
        for name,d in row['choices'].items():
            if name=='history':
                continue
            e=Episode(u)
            fn=policies[name]
            for i,t in zip(d['seq'],d['trace'],strict=True):
                scores=fn(**e.observe())
                np.testing.assert_allclose(scores,t['scores'],rtol=1e-9,atol=1e-12)
                assert int(np.argmax(scores))==i
                e.step(i)
                total+=1
            assert e.done
    assert total==len(held)*len(policies)*4
    print('OK',len(data),'train menus',q['n'],'pairs',q['nonzero'],'nonzero',total,'held decisions')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    run()
