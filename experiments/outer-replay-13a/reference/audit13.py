"""RP13 exploratory read-only audit of frozen RP12. Requires Python 3.10+ and NumPy.
python audit13.py experiments/outer-replay-12/results --out audit-out
"""
import argparse,csv,gzip,hashlib,json
from pathlib import Path
import numpy as np

def check(flag, reason):
    if not flag:
        raise ValueError(reason)

def save(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:round(float(x),8) if isinstance(x,(float,np.floating)) else x for k,x in r.items()})

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    src,out=args.source.resolve(),args.out.resolve()
    check(src!=out and src not in out.parents,'use a separate output folder')
    for f,h in [('panel.npz','5b66749546b3f6e6b0303b14a3004576fbe5efd55d96c26ba75277a55b848e82'),
                ('questions.json.gz','f6bee7f76875164881f04107e7cd325ec0c32bac89ea19eca2cb21e4bbcd553e')]:
        check(hashlib.sha256((src/f).read_bytes()).hexdigest()==h,'input hash mismatch '+f)
    with np.load(src/'panel.npz',allow_pickle=False) as record:
        p=dict(record)
    with gzip.open(src/'questions.json.gz','rt',encoding='utf-8') as f:
        q=json.load(f)['items']
    for field,tag in [('seed','world'),('act','act'),('slot','slot'),('history','history')]:
        check(np.array_equal([r[field] for r in q],p[tag]),tag+' order')
    bad=np.unique(p['world'][~np.isfinite(p['net']).all(axis=(1,2,3,4))])
    check(bad.tolist()==[1841300213],'excluded world')
    keep=~np.isin(p['world'],bad)
    world=p['world'][keep]
    stage=2*(p['act'][keep]-1)+p['slot'][keep]
    enemy=np.array([r['enemies'] for r in q])[keep]
    y=p['net'][keep].mean(-1) # menu,fold,enemy,action
    pred=p['predicted'][keep] # menu,model,seed,enemy,action
    models=list(p['models'])
    v=models.index('V7')
    m=models.index('Mix-Card')
    check(len(world)==288 and len(np.unique(world))==163,'world denominator')
    def agg(x,w):
        # One observation per world for inference.
        ids,inv,n=np.unique(w,return_inverse=True,return_counts=True)
        z=np.zeros((len(ids),)+x.shape[1:])
        np.add.at(z,inv,x)
        return z/n.reshape((-1,)+(1,)*(x.ndim-1))
    selected=pred.mean(3).argmin(-1)
    check(np.array_equal(selected,p['selection'][keep]),'selection')
    loss=np.take_along_axis(y.mean((1,2))[:,None,:],selected,-1).mean(-1)
    diff=agg(loss[:,v]-loss[:,m],world).mean()
    check(round(float(diff),3)==0.262,'RP12 reproduction')
    print('RP12 primary HP',diff)
    # Predict the expected net loss. Correct each model / seed independently.
    err=pred[:,None]-y[:,:,None,None]
    bias=err.mean((1,3,5))
    mse=(err[:,0]*err[:,1]).mean((2,4))
    raw=(err.mean(1)**2).mean((2,4))
    shared=np.prod(err.mean(-1),axis=1).mean(2)
    cent=err-err.mean(-1,keepdims=True)
    local=(cent[:,0]*cent[:,1]).mean((2,4))
    check(np.allclose(mse,shared+local),'projection identity')
    noise=((y[:,0]-y[:,1])**2/4).mean(-1)
    check(np.allclose(raw-mse,noise[:,None]),'noise identity')
    history=p['history'][keep]
    hp=pred[np.arange(len(world)),:,:,:,history]
    hy=y[np.arange(len(world)),:,:,history]
    he=hp[:,None]-hy[:,:,None,None,:]
    hist=(he[:,0]*he[:,1]).mean(2)
    scopes={'all':np.ones(len(world),bool),'Act1':stage<2,'Act2':stage>=2}
    scopes.update({t:stage==i for i,t in enumerate(['A1early','A1late','A2early','A2late'])})
    results=[]
    components=[]
    for name,mask in scopes.items():
        for et,idx in [('both',[0,1]),('elite',[0]),('boss',[1])]:
            # Score each enemy first, then average squared error.
            data=np.stack([mse,raw,bias,shared,local,hist],-1)
            z=agg(data[mask][:,:,idx,:].mean(2),world[mask])
            n=len(z)
            rng=np.random.default_rng(130012)
            wt=rng.multinomial(n,np.full(n,1/n),size=10000)/n
            est=z.mean(0)
            samples=wt@z[:,:,0]
            delta=samples[:,[v]]-samples
            for col,key in [(3,'background'),(4,'within'),(5,'historical')]:
                reduction=z[:,[v],col]-z[:,:,col]
                interval=np.percentile(wt@reduction,[2.5,97.5],axis=0)
                for j,model in enumerate(models):
                    components.append(dict(scope=name,target=et,metric=key,model=model,
                        MSE=est[j,col],gain=reduction[:,j].mean(),lo=interval[0,j],hi=interval[1,j]))
            for j,model in enumerate(models):
                a,b,c,d,e,f=est[j]
                ci=np.percentile(delta[:,j],[2.5,97.5])
                lo,hi=np.percentile(samples[:,j],[2.5,97.5])
                results.append(dict(scope=name,target=et,model=model,worlds=n,menus=int(mask.sum()),
                    MSE=a,MSE_lo=lo,MSE_hi=hi,RMSE=np.sqrt(a) if a>=0 else '',bias=c,
                    V7_minus_MSE=est[v,0]-a,gain_lo=ci[0],gain_hi=ci[1],
                    raw16_MSE=b,menu_mean_MSE=d,centered_MSE=e,history_MSE=f))
    # Descriptive rank between independent worlds with same act, window and enemy.
    # Use the historical action for each root. No filtering on observed differences.
    rank=[]
    for h in range(4):
        for e,kind in enumerate(['elite','boss']):
            a,b=np.triu_indices(len(world),1)
            ok=(world[a]!=world[b])&(stage[a]==h)&(stage[b]==h)&(enemy[a,e]==enemy[b,e])
            a,b=a[ok],b[ok]
            dy=np.sign(hy[a,:,e]-hy[b,:,e])
            obs=np.sign(hy[a,:,e].mean(1)-hy[b,:,e].mean(1))
            score=0.5+0.5*np.sign(hp[a,:,:,e]-hp[b,:,:,e])*obs[:,None,None]
            for j,model in enumerate(models):
                rank.append(dict(stage=['A1early','A1late','A2early','A2late'][h],target=kind,
                    model=model,pairs=len(a),worlds=len(np.unique(world[np.r_[a,b]])),
                    observed_tie=(obs==0).mean(),AB_agreement=0.5+0.5*(dy[:,0]*dy[:,1]).mean(),
                    rank16=score[:,j].mean()))
    out.mkdir(exist_ok=True,parents=True)
    save(out/'strength.csv',results)
    save(out/'rank.csv',rank)
    save(out/'decomposition.csv',components)
    print('saved',len(results),len(rank))
if __name__=='__main__':
    main()
