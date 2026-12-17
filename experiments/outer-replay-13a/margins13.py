"""Additional diagnostic: bucket on one 8-key fold, score on the other. Never bin by the test gap."""
from statistics13a import *
def run(n):
    y=load(OUT/f'observed{n}.npz')
    p=load(OUT/f'scores{n}.npz')['prediction'][...,20:]
    meta=read(OUT/f'inputs{n}.json.gz')
    ii,jj=np.triu_indices(64,1)
    groups=defaultdict(lambda:defaultdict(list))
    for k in np.argsort(y['world']):
        fp=np.array(meta[k]['endpoints'])
        distinct=fp[ii]!=fp[jj]
        left=ii[distinct];right=jj[distinct]
        for e in [0,1]:
            pred=p[k,e]
            s=pred[...,left]-pred[...,right]
            f=y['loss'][k,e].mean(-1)
            dif=f[:,left]-f[:,right]
            for i in [0,1]:
                train,test=dif[i],dif[1-i]
                mask=np.abs(train)
                for name,ok in [('zero',mask==0),('0to5',(mask>0)&(mask<=5)),('5to15',(mask>5)&(mask<=15)),('above15',mask>15)]:
                    if not ok.any():continue
                    t=train[ok];u=test[ok];r=s[...,ok]
                    data=np.stack(np.broadcast_arrays(signed(r,u).mean((1,2)),
                        (np.sign(r)*u/2).mean((1,2)),signed(t,u).mean(),np.mean(u==0),np.abs(t).mean(),
                        np.abs(u).mean(),np.mean(np.sign(t)*u/2),np.mean(ok)),axis=1)
                    groups[name][int(k),e].append((data,int(ok.sum())))
    out=[]
    for name,d in sorted(groups.items()):
        for target,enemies in [('both',[0,1]),('elite',[0]),('boss',[1])]:
            # First average nonempty folds in a question, then enemies in a world.
            byworld=defaultdict(list)
            total=0;cells=0
            for (k,e),v in d.items():
                if e not in enemies:continue
                byworld[k].append(np.mean([t[0] for t in v],axis=0))
                total+=sum(t[1] for t in v);cells+=len(v)
            if not byworld:continue
            vals=np.stack([np.mean(v,axis=0) for v in byworld.values()])
            z=vals.mean(0)
            boots=evaluate(weights(len(vals)),vals)
            lo,hi=interval(boots)
            dl,dh=interval(boots-boots[:,:1])
            for a,arm in enumerate(ARMS):
                row=dict(panel=n,target=target,bin=name,model=arm,worlds=len(vals),questions=sum(map(len,byworld.values())),folds=cells,pair_sides=total)
                for j,key in enumerate(['rank','hp','repeat','test_tie','group_abs','test_abs','fold_pick','within_fraction']):
                    row[key]=z[a,j]
                    if key in ['rank','hp','repeat'] and len(vals)>1:
                        row[key+'_lo']=lo[a,j];row[key+'_hi']=hi[a,j]
                        if key!='repeat':
                            row[key+'_gain']=z[a,j]-z[0,j]
                            row[key+'_gain_lo']=dl[a,j];row[key+'_gain_hi']=dh[a,j]
                out.append(row)
    return out
if __name__=='__main__':table('margins.csv',[r for n in [12,10,11] for r in run(n)])
