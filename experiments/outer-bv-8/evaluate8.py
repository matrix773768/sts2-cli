"""Lock the population before training and cold-read each EMA on the isolated development set."""
from bv import *
from evidence8 import metrics,filecheck,summary
from produce8 import pinned
import train8 as train, model8 as m, labels8
from model8 import torch,np
import math
def lock():
    cfg=pinned()
    assert train.CFG==cfg['train']
    cache=U/'cache/training/cache.json'
    pop=load(cache)
    population=load(OUT/'admission-correction.json')
    assert population['parent']==digest(OUT/'admission.json')
    assert len(pop['blocks'])==population['units'] and 128*len(pop['blocks'])==population['training']
    assert not (U/'models/main').exists() and pop['rows_rechecked']==pop['n']
    assert pop['blocks']==[int(p.stem) for p in sorted((U/'complete/training').glob('*.json'))]
    count=sum(pop['count'][k] for k in ['NA','NB','NC','RA','RB','RC'])
    for i in pop['blocks']:
        z=load(U/'catalog/training'/f'{i:05d}.gz')
        assert sum(q['accepted'] for q in z['assigned'])==sum(load(U/'shards/training'/f'{i:05d}/cache.json')['count'][k]
            for k in ['NA','NB','NC','RA','RB','RC'])
    steps=min(8192,max(512,math.ceil(12*count/120)))
    put(OUT/'learning-lock.json',dict(cfg=train.CFG,steps=steps,cache=digest(cache),t=stamp(),population=pop,active=count,
        protocol=digest(OUT/'protocol.json'),elapsed=elapsed()))
    print('locked',steps,pop['count'],stamp(),flush=True)
@torch.inference_mode()
def eval_model(net,pack,n):
    now=[];after=[]
    for i in range(0,n,256):
        c,f=net(pack,torch.arange(i,min(i+256,n)))
        now.append(m.unpack_current(c));after.append(m.unpack_future(f))
    return [torch.cat(z).double().numpy() for z in (now,after)]
def score(name):
    main=name=='main'
    phase='dev' if main else 'probe'
    m.configure()
    folder=U/'models'/name
    src=folder/'frozen.json';ref=load(src)
    steps=ref['steps']
    assert ref['cfg']==train.CFG
    if main:
        li=load(OUT/'learning-lock.json')
        assert li['cache']==ref['dataset'] and li['steps']==steps
    pack,y,flags,meta=train.read_cache(U/'cache'/phase,'cpu')
    y=y.double().numpy()
    flags=flags.numpy()
    active=meta['support']
    tables={group:np.array(sorted(j for k,ii in active.items() if k in cat for j in ii),dtype=int) for group,cat in
         {'N':['NA','NB','NC'],'R':['RA','RB','RC'],'natural_R':['world'],'F':['future']}.items()}
    for k,ix in tables.items():
        if k=='F':y[ix]*=np.asarray(labels8.SCALE)
        else:y[ix,:4]*=np.array([20,1,20,1])
    def evaluate(c,f,bins):
        return {k:metrics(y[ix],(f if k=='F' else c)[ix],flags[ix],k=='F',bins) for k,ix in tables.items()}
    history={}
    for cut in [steps*j//4 for j in range(1,5)]:
        data=[];rows={}
        for i,seed in enumerate(m.SEEDS):
            point=load(folder/str(seed)/f'{cut}.json')
            assert point['seed']==seed and point['cache']==ref['dataset']
            if cut==steps:assert point==ref['nets'][i]
            net=m.cold(point)
            result=eval_model(net,pack,len(y))
            data.append(result)
            rows[str(seed)]=evaluate(*result,False)
        rows['ensemble']=evaluate(*(np.mean(z,axis=0) for z in zip(*data)),cut==steps)
        history[str(cut)]=rows
        print('dev',cut,{k:summary(r['net' if k!='F' else 'clear']) for k,r in rows['ensemble'].items()},flush=True)
    complete=[]
    for seed in m.SEEDS:
        d=folder/str(seed)
        v=load(d/'complete.json')
        assert v['resumed_steps']==8 and v['repeated']==(steps//4 if seed==m.SEEDS[0] else 0)
        points=[load(d/f'{steps*i//4}.json') for i in range(1,5)]
        v['curve']=[{k:z[k] for k in ('metrics','step','wall','ema','sha','diag')} for z in points]
        complete.append(v)
    if main:
        filecheck(OUT/'development.json',dict(phase=phase,cache=load(U/'cache'/phase/'cache.json'),history=history))
        filecheck(OUT/'trained.json',dict(frozen=digest(src),model=ref,seeds=complete,cold=True))
def main(mode):
    pinned()
    if mode=='lock':lock()
    else:
        assert mode in ('pilot','main')
        score(mode)
if __name__=='__main__':run(main)
