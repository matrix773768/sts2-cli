"""Post hoc explanation of the X-vs-G split. Uses published selections only."""
from base14 import *
from metrics14 import interval,SEEDS
from verify14 import actions
import numpy as np,csv

def checks(source,output,individual):
    old=source=='RP12'
    prior=HOME.with_name('outer-replay-13a')/'results/observed12.npz' if old else LAST/'transfer.npz'
    dest='rp12_transfer.npz' if old else 'transfer.npz'
    with np.load(prior) as p,np.load(RES/dest) as a:
        world=p['world'];sort=world.argsort()
        if not old:assert np.array_equal(world,a['world'])
        loss=p['loss'].mean(-1)
        decision=a['action'] if old else a['action'][:,-1]
        pred=a['pred'] if old else a['pred'][:,-1]
    assert len(set(world))==len(world)==(16 if old else 23)
    cfg=read(LOCK14)
    with (RES/('lookback.csv' if old else 'metrics.csv')).open(encoding='utf8') as f:
        values={r['model']:r for r in csv.DictReader(f) if r['panel']=='transfer' and (old or
                    (r['step'],r['scope'],r['target'])==('4499','all','both'))}
    seen={}
    for g in 'ABCD':
        jobs=[j for j,(pool,s,arm) in enumerate(cfg['runs']) if pool=='full' and ((arm=='A')==(g in 'AC'))]
        assert [cfg['runs'][j][1] for j in jobs]==list(SEEDS)
        k=int(g in 'CD')
        v=pred[jobs,k].astype('float64')
        act=actions(np.concatenate([v,v.mean(0,keepdims=True)],axis=0))
        assert np.array_equal(act[:3],decision[jobs,k])
        y=np.take_along_axis(loss[None],act[:,:,None,:,:],axis=-1)
        # Seed, world, fold, enemy, X or G. Preserve pairing before any aggregation.
        for mode,ss in [('single',slice(0,3)),('ensemble',slice(3,4))]:
            z=y[ss].mean((0,3))
            x,zg=z[...,0],z[...,1]
            same=(act[ss,...,0]==act[ss,...,1]).mean((0,2))
            metric=values['full/'+g]
            prefix='' if mode=='single' else 'ensemble_'
            for name,array0 in [('x',x),('g',zg),('x_over_g',zg-x),('gx_same',same)]:
                assert abs(array0.mean()-float(metric[prefix+name]))<1e-9
            for j,w in enumerate(world):
                individual.append(dict(panel=source,world=int(w),model=g,mode=mode,same=same[j],
                    x1=x[j,0],x2=x[j,1],g1=zg[j,0],g2=zg[j,1],saving=(zg-x)[j].mean()))
            seen[g,mode]=(x,zg)
    for mode in ('single','ensemble'):
        def record(effect,v):
            point=v.mean(1)
            mean,lo,hi=interval(point[sort])
            output.append(dict(panel=source,mode=mode,effect=effect,worlds=len(world),mean=mean,lo=lo,hi=hi,
                    first=v[:,0].mean(),second=v[:,1].mean(),positive=int((point>0).sum()),negative=int((point<0).sum()),
                    ties=int((point==0).sum()),largest=int(world[point.argmax()]),largest_gain=point.max(),
                    two_largest_sum=np.sort(point)[-2:].sum(),loo_min=(point.sum()-point.max())/(len(world)-1),
                    loo_max=(point.sum()-point.min())/(len(world)-1)))
        for g in 'ABCD':
            x,greedy=seen[g,mode]
            record(g+'_G_minus_X',greedy-x)
        ax,ag=seen['A',mode]
        dx,dg=seen['D',mode]
        record('A_minus_D_at_X',ax-dx)
        record('A_minus_D_at_G',ag-dg)
        record('D_search_margin_change',(dg-dx)-(ag-ax))
    print('margin identity',source,len(world),flush=True)

if __name__=='__main__':
    safe(False)
    results=[];individual=[]
    for source in ('RP13B','RP12'):checks(source,results,individual)
    table('search_margins.csv',results)
    table('search_worlds.csv',individual)
