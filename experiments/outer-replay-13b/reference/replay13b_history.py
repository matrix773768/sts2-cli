"""Read-only RP13A diagnostic. Python>=3.10 and NumPy. Never fits a model."""
from pathlib import Path
import argparse, json, gzip, csv
import numpy as np


def additive(p):
    t=p.reshape(*p.shape[:-1],4,4,4)
    z=sum(t.mean(axes,keepdims=True) for axes in [(-2,-1),(-1,-3),(-2,-3)])
    return (z-2*t.mean((-3,-2,-1),keepdims=True)).reshape(p.shape)


def pick(x,i):
    return np.take_along_axis(x,i[...,None],axis=-1)[...,0]


def panel(src,k):
    with np.load(src/f'observed{k}.npz',allow_pickle=False) as z:
        world=z['world']
        y=z['loss'].astype(float).mean(-1)
        dead=z['dead']
    with np.load(src/f'scores{k}.npz',allow_pickle=False) as z:
        pred=z['prediction'][:,:,list(z['models']).index('Mix-Card')]
    with gzip.open(src/f'inputs{k}.json.gz','rt',encoding='utf-8') as f:
        roots=json.load(f)
    assert [r['seed'] for r in roots]==world.tolist()
    n=len(world)
    assert pred.shape==(n,2,3,84) and y.shape==(n,2,2,64)
    assert np.isfinite(pred).all() and np.isfinite(y).all()
    p=pred[...,20:]
    x=p.argmin(-1)
    g=pred[...,:4].argmin(-1)
    for table in (pred[...,4:20],p):
        z=table.reshape(*g.shape,-1,4)
        g=g*4+np.take_along_axis(z,g[...,None,None],axis=-2)[...,0,:].argmin(-1)
    act=np.array([r['act'] for r in roots])
    assert (act==2).sum()=={10:10,11:13,12:9}[k]
    mu=y.mean(2)
    fixed=lambda idx:pick(mu[:,:,None,:],idx).mean(-1)
    direct=pick(y,y[:,:,::-1].argmin(-1)).mean(-1)
    model=fixed(x)
    greedy=fixed(g)
    uniform=mu.mean(-1)
    residual=p-additive(p)
    assert np.allclose(additive(residual),0,atol=1e-9)
    for mask,stage in [(act>0,'all'),(act==1,'act1'),(act==2,'act2')]:
        num=np.square(residual[mask]).sum()
        den=np.square((p-p.mean(-1,keepdims=True))[mask]).sum()
        print(k,stage,'n',mask.sum(),'additive share',round(1-num/den,5),
              'X=G',round((x[mask]==g[mask]).mean(),5))
    assert abs((greedy-model).mean()-{10:-.164,11:-.066,12:.258}[k])<.001
    for i in np.where(act==2)[0]:
        for e in (0,1):
            yield dict(panel=k,world=int(world[i]),target=('elite','boss')[e],
                       enemy=roots[i]['enemies'][e],all_dead=int(dead[i,e].all()),
                       mean_predicted_range=np.ptp(p[i,e],axis=-1).mean(),
                       uniform_minus_X=uniform[i,e]-model[i,e],
                       uniform_minus_X8=uniform[i,e]-direct[i,e],
                       X8_gain_over_X=model[i,e]-direct[i,e],
                       G_minus_X=greedy[i,e]-model[i,e])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    a=parser.parse_args()
    rows=[r for k in (10,11,12) for r in panel(a.source,k)]
    assert len(rows)==64
    hit=[r for r in rows if r['target']=='boss' and r['X8_gain_over_X']>3]
    print('Exploratory cases',[(r['world'],r['enemy']) for r in hit])
    assert len(hit)==5 and all(r['enemy']=='KNOWLEDGE_DEMON_BOSS' for r in hit)
    with a.output.open('x',encoding='utf-8',newline='') as out:
        writer=csv.DictWriter(out,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
