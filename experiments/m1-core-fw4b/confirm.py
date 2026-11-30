"""Freeze the recoverable development winner before producing fresh paired observations."""
import gzip
import json
import os
import sys
import time
from pathlib import Path
import numpy as np
import torch

HERE=Path(__file__).resolve().parent
FW4A=HERE.parent/'m1-core-fw4a'
HERE=Path(os.environ.get('FW4B_EVIDENCE_DIR',HERE)).resolve()
sys.path.insert(0,str(FW4A))
from evaluate import WORLD,BIN,MODELS,Policy,Runner,metrics,panel,job,save_gz,digest,summary

RUN=WORLD/'fw4a-work/next-run'
TMP=WORLD/'fw4b-work'
PANELS={'greedy':(91_000_000,1024),'stochastic':(92_000_000,512)}
torch.set_num_threads(1)


def save(name,obj):
    (HERE/name).write_text(json.dumps(obj,indent=1,allow_nan=False)+'\n',encoding='utf8')


def read(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def load_runner(path):
    net=Policy()
    cp=torch.load(path,weights_only=False,map_location='cpu')
    net.load_state_dict(cp['model'])
    runner=Runner(BIN,TMP/path.stem,3)
    net.export(runner.weights)
    return runner,cp


def rank(m):
    return [m['status'].get('Victory',0),m['reach'][2],m['reach'][1],m['mean_floor']]


def paired(a,b):
    assert [(r['seed'],r['rng']) for r in a]==[(r['seed'],r['rng']) for r in b]
    def vector(r):
        out=[r['status']=='Victory',*(r.get('act',0)>=i for i in (1,2,3)),r.get('floor',0),
             *[i in r.get('boss_seen',[]) for i in (1,2,3)],*[i in r.get('boss_pass',[]) for i in (1,2,3)]]
        assert 'floor' in r and 'act' in r
        return out
    def stats(x):
        with np.errstate(divide='ignore',invalid='ignore'):
            return np.concatenate([x[...,:5],x[...,8:11]/x[...,5:8]],axis=-1)
    x,y=[np.asarray([vector(r) for r in group],float) for group in (a,b)]
    point=stats(y.mean(0))-stats(x.mean(0))
    rng=np.random.default_rng(49051)
    draws=[]
    for _ in range(40):
        ix=rng.integers(len(a),size=(100,len(a)))
        draws.append(stats(y[ix].mean(1))-stats(x[ix].mean(1)))
    draws=np.concatenate(draws)
    result={}
    for j,k in enumerate(['win','act1','act2','act3','floor','boss1','boss2','boss3']):
        sims=draws[:,j]; sims=sims[np.isfinite(sims)]
        ci=np.quantile(sims,[.025,.975]).tolist() if len(sims) else [None,None]
        method='paired percentile'
        if j<4 and np.array_equal(x[:,j],y[:,j]):
            bound=1-.05**(1/len(a))
            ci=[-bound,bound];method='exact upper bound on discordance'
        result[k]=dict(diff=float(point[j]) if np.isfinite(point[j]) else None,ci=ci,method=method,replicates=len(sims))
    return result


def main():
    HERE.mkdir(parents=True,exist_ok=True)
    if (HERE/'selection.json').exists():raise FileExistsError('Use the sealed results')
    start=time.perf_counter()
    original=MODELS['20M']
    inventory={}
    for path in [original,*sorted(RUN.glob('*.pt'))]:
        runner,cp=load_runner(path)
        s=cp['state'];u=s['update']
        record=read(RUN/f'update-{u:07}.json.gz')
        rows=panel(runner,[dict(job(53_000_000+i,i,mode='greedy'),contract='repair') for i in range(96)])
        expected=record.get('initial',record.get('dev'))
        weights=digest(runner.weights)
        if expected is not None:
            assert json.loads(json.dumps(summary(rows)))==expected
            assert weights==record.get('weights',record.get('dev_weights'))
        elif path.name!='latest.pt':raise ValueError(path)
        save_gz(HERE/f'dev-{u}.gz',rows)
        inventory[path.name]=dict(update=u,total=s['total'],sha=digest(path),weights=weights,
                                  historical=expected is not None,metrics=metrics(rows))
    candidate=max(sorted(RUN.glob('*.pt')),key=lambda p:rank(inventory[p.name]['metrics']))
    engine=digest(BIN)
    assert engine==json.loads((FW4A/'selection.json').read_bytes())['engine']
    spec=dict(inventory=inventory,candidate=candidate.name,candidate_sha=digest(candidate),engine=engine,
              rank=['wins','act3','act2','mean_floor'],panels=PANELS,policy_rng='300000000+i',reference_sha=digest(MODELS['FW2']),
              parent_sha=digest(original))
    save('selection.json',spec)
    print('Locked',candidate.name,inventory[candidate.name]['total'],flush=True)
    groups={};receipts={}
    for arm,path in [('FW2',MODELS['FW2']),('FW3',original),('FW4B',candidate)]:
        runner,_=load_runner(path)
        for mode,(seed,n) in PANELS.items():
            t=time.perf_counter();w=runner.worker_s
            rows=panel(runner,[dict(job(seed+i,300000000+i,mode=mode),contract='repair') for i in range(n)])
            assert [(r['seed'],r['rng']) for r in rows]==[(seed+i,300000000+i) for i in range(n)]
            assert all(r['task']=='A' and r['prefix_len']==0 for r in rows)
            groups[arm,mode]=rows
            p=HERE/f'fresh-{arm}-{mode}.gz'
            save_gz(p,rows)
            receipts[arm+'-'+mode]=dict(**metrics(rows),wall_s=time.perf_counter()-t,worker_s=runner.worker_s-w,
                                       weights=digest(runner.weights),sha=digest(p))
            print(arm,mode,receipts[arm+'-'+mode]['status'],flush=True)
    effects={m:{b+'-minus-'+a:paired(groups[a,m],groups[b,m]) for a,b in [('FW3','FW4B'),('FW2','FW4B'),('FW2','FW3')]} for m in PANELS}
    save('confirmation.json',dict(receipts=receipts,effects=effects,elapsed_s=time.perf_counter()-start))


if __name__=='__main__':main()
