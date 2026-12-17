"""Secondary, descriptive contrasts only. Input is the two immutable public arrays."""
from pathlib import Path
import csv,gzip,json,io
import numpy as np
from stats13b import paired

OUT=Path(__file__).resolve().parent/'results'
def extract():
    with np.load(OUT/'transfer.npz',allow_pickle=False) as z:
        world=z['world'];labels=z['models'];pred=z['pred'][...,-64:];loss=z['loss'].astype(float)
    assert list(labels)==['11996','23992','47984','95968','V7','Natural-Card','Mix-Card']
    with gzip.open(OUT/'roots.json.gz') as f:roots={r['seed']:r for r in json.load(f)['transfer']}
    best=pred.argmin(-1)
    obs=loss.mean(-1)
    avg=obs.mean(1)
    loc=np.take_along_axis(avg[:,None,None],best[...,None],axis=-1)[...,0]
    assert loc.shape==(len(world),len(labels),3,2)
    high=loc[:,3]
    x4=(np.take_along_axis(obs[:,0],obs[:,1].argmin(-1,keepdims=True),-1)[...,0]+
        np.take_along_axis(obs[:,1],obs[:,0].argmin(-1,keepdims=True),-1)[...,0])/2
    history=np.array([avg[i,:,roots[s]['history']] for i,s in enumerate(world)])
    arms={str(m):loc[:,i] for i,m in enumerate(labels) if i!=3}
    arms.update(history=history[:,None],X4=x4[:,None],uniform=avg.mean(-1)[:,None])
    acts=np.array([roots[s]['act'] for s in world])
    blocks=[]
    for name,group in [('all',np.ones(len(acts),bool)),('A1',acts==1),('A2',acts==2)]:
        for tier,sl in [('both',slice(None)),('elite',slice(0,1)),('boss',slice(1,2))]:
            for m,y in arms.items():
                gain=(y-high)[group,:,sl].mean((1,2))
                value,lo,hi=paired(gain)
                blocks.append(dict(scope=name,target=tier,n=len(gain),reference=m,advantage=value,lo=lo,hi=hi,
                             better=int((gain>0).sum()),worse=int((gain<0).sum()),same=int((gain==0).sum())))
    comparisons=[]
    paths=[]
    for h,s in enumerate(world):
        root=roots[s]
        for e,foe in enumerate(root['enemies']):
            for j,init in enumerate((91061,92317,93871)):
                i,k=best[h,2:4,j,e]
                comparisons.append(dict(seed=int(s),act=root['act'],enemy=foe,init=init,
                    small=i,large=k,changed=int(i!=k),saving=avg[h,e,i]-avg[h,e,k],
                    A=obs[h,0,e,i]-obs[h,0,e,k],B=obs[h,1,e,i]-obs[h,1,e,k]))
            for k in range(64):
                cards=[menu[(k//div)%4] for menu,div in zip(root['offers'],(16,4,1))]
                paths.append(dict(seed=int(s),act=root['act'],enemy=foe,path=k,first=cards[0],second=cards[1],
                    third=cards[2],A=obs[h,0,e,k],B=obs[h,1,e,k],loss=avg[h,e,k],
                    predicted_small=pred[h,2,:,e,k].mean(),predicted_large=pred[h,3,:,e,k].mean(),
                    votes_small=int((best[h,2,:,e]==k).sum()),votes_large=int((best[h,3,:,e]==k).sum())))
    return dict(contrasts=blocks,switches=comparisons,paths=paths)
def csv_bytes(rows):
    buf=io.StringIO(newline='')
    w=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return buf.getvalue().encode('utf-8')
def check():
    for name,items in extract().items():
        assert (OUT/(name+'.csv')).read_bytes()==csv_bytes(items)
if __name__=='__main__':
    from extra13 import extend
    extend()
    from rp_table12 import publish,RES
    assert RES==OUT
    for name,items in extract().items():publish(name+'.csv',csv_bytes(items))
    check()
