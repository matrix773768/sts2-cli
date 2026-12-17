"""Explanatory cuts only. No checkpoint, candidate, training, or world selection."""
from base14 import *
import metrics14 as m
import numpy as np
from itertools import combinations
from collections import defaultdict

def cross(rows,y,p,names):
    # Held only. Construct all eligible unordered world pairs, never an iid pair interval.
    # Pair each enemy separately. Keep all 4x4 combinations within each pair.
    assert p.shape[-1]==4
    estimate=np.concatenate((p,p.mean(2,keepdims=True)),2)
    actual=y.mean(-1)
    for match in (False,True):
        cells=defaultdict(list)
        for i,row in enumerate(rows):
            for e,enemy in enumerate(row['enemies']):
                cells[(enemy,row['cap'] if match else 0)].append((i,e))
        edges=[(a,b) for c in cells.values() for a,b in combinations(c,2)]
        u,v=np.asarray(edges).transpose(1,2,0)
        assert np.all(u[0]!=v[0])
        a,b=(actual[w[0],:,w[1]] for w in (u,v))
        pa,pb=(estimate[w[0],:,:,w[1]] for w in (u,v))
        gap=a[:,:,:,None]-b[:,:,None,:]
        truth=gap.mean(1)
        guessed=pa[...,None]-pb[...,None,:]
        score=m.direction(guessed,truth[:,None,None]).mean((-1,-2))
        repeat=m.direction(gap[:,0],gap[:,1])
        for i,n in enumerate(names):
            yield dict(model=n,equal_cap=match,worlds=len(set(u[0])|set(v[0])),pairs=len(edges),
                endpoint_pairs=len(edges)*16,repeat=repeat.mean(),non_tie=np.mean(truth!=0),
                rank=score[:,i,:3].mean(),ensemble_rank=score[:,i,3].mean())

def details(panel,rows,y,p,names):
    p=np.concatenate((p,p.mean(2,keepdims=True)),2)
    k=y.shape[3]
    a,d=[names.index('full/'+g) for g in 'AD']
    truth=y.mean(-1)
    pick=p[...,-k:].argmin(-1)
    greedy=m.greedy(p) if k==64 else pick
    for j,meta in enumerate(rows):
        for e,enemy in enumerate(meta['enemies']):
            obs=truth[j,:,e,:]
            for z,seed in enumerate((*m.SEEDS,'ensemble')):
                out=dict(panel=panel,world=meta['seed'],act=meta['act'],enemy=enemy,seed=seed,
                    all_mean=obs.mean(),uniform_span=np.ptp(obs.mean(0)))
                for idx,readout in ((a,'A'),(d,'D')):
                    x,g=pick[j,idx,z,e],greedy[j,idx,z,e]
                    r=p[j,idx,z,e,-k:]
                    out.update({readout+'_'+key:v for key,v in dict(X=int(x),G=int(g),first=r[x],
                        gap=np.sort(r)[1]-r[x],pred_mean=r.mean(),bias=r.mean()-obs.mean(),span=np.ptp(r),
                        foldA=obs[0,x],foldB=obs[1,x],x_loss=obs[:,x].mean(),g_loss=obs[:,g].mean()).items()})
                out['switch']=int(out['A_X']!=out['D_X'])
                out['saved']=out['A_x_loss']-out['D_x_loss']
                out['predicted_A_gain']=p[j,a,z,e,-k:][out['D_X']]-out['A_first']
                out['predicted_D_gain']=p[j,d,z,e,-k:][out['A_X']]-out['D_first']
                yield out

def run():
    safe(False)
    runs=read(LOCK14)['runs']
    cases=[]
    for panel in ('held','transfer'):
        with np.load(RES/(panel+'.npz')) as a, np.load(LAST/(panel+'.npz')) as b:
            y=b['loss']
            assert np.array_equal(a['world'],b['world'])
            idx={x['seed']:x for x in fast(LAST/'roots.json.gz')[panel]}
            rows=[idx[w] for w in a['world']]
            names,p=m.readouts(runs,{},a['pred'],-1)
            p=p.astype(float)
        if panel=='held':table('cross_root.csv',list(cross(rows,y,p,names)))
        cases.extend(details(panel,rows,y,p,names))
    assert len(cases)==(117+23)*2*4
    table('choices.csv',cases)
    print('case rows',len(cases),flush=True)
if __name__=='__main__':run()
