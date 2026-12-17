"""Independent absolute-error calculation via subtraction of fold disagreement.
Tables retain negative estimates. Model comparisons always use common worlds.
"""
from statistics13a import *

def slices(stage,enemy):
    scopes=dict(all=np.ones(len(stage),bool),Act1=stage<2,Act2=stage>=2)
    scopes.update({k:stage==i for i,k in enumerate(STAGES)})
    for name,mask in scopes.items():
        for target in ['both','elite','boss',*sorted(set(enemy[mask].ravel()))]:
            if target=='both':ii,jj=np.where(np.repeat(mask[:,None],2,axis=1))
            elif target in ['elite','boss']:
                ii=np.flatnonzero(mask);jj=np.full(len(ii),int(target=='boss'))
            else:ii,jj=np.where((enemy==target)&mask[:,None])
            yield name,target,ii,jj

def solve():
    items,w,y,p,dead=single()
    choice=p.mean(1).argmin(-1)
    play=y.mean((1,2))[np.arange(len(w))[:,None,None],choice].mean(-1)
    primary=combine(w,play[:,0]-play[:,1]).mean()
    assert abs(primary-read(verified(12,'primary.json'))['hp'])<1e-10
    stage=np.array([(x['act']-1)*2+x['slot'] for x in items])
    enemy=np.array([x['enemies'] for x in items])
    history=np.array([x['history'] for x in items])
    mid=y.mean(2)[:,:,None,None]
    half=np.diff(y,axis=2)[:,:,0,None,None]/2
    raw=p-mid
    full=corrected(p,mid,half)
    common=raw.mean(-1)**2-half.mean(-1)**2
    within=((raw-raw.mean(-1,keepdims=True))**2-(half-half.mean(-1,keepdims=True))**2).mean(-1)
    assert np.allclose(full.mean(-1),common+within)
    def hist(x):return np.take_along_axis(x,history[:,None,None,None,None],axis=-1)[...,0]
    z=np.stack((full.mean(-1),common,within,hist(full),raw.mean(-1),hist(raw),
                (raw**2).mean(-1),hist(raw)**2,p.mean(-1),hist(p)),axis=-1)
    # Row, foe, method, initialization plus seed mean, statistic.
    z=np.concatenate([z.mean(3,keepdims=True),z],axis=3)
    summary=[];detail=[];support=[]
    for name,target,ii,jj in slices(stage,enemy):
        grouped=combine(w[ii],z[ii,jj])
        n=len(grouped)
        obs=grouped.mean(0)
        boot=weights(n)
        avg=evaluate(boot,grouped[:,:,0,:4])
        bound=interval(avg)
        gains=interval(avg[:,[0]]-avg)
        rg=interval(avg[:,[-2]]-avg)
        base=dict(scope=name,target=target,worlds=n,menus=len(set(ii)),questions=len(ii))
        vals=combine(w[ii],np.stack([y[ii,jj].mean((1,2)),dead[ii,jj].mean((1,2)),
                          (dead[ii,jj]==1).all((1,2)),np.array([items[i]['cap'] for i in ii])],-1)).mean(0)
        support.append(dict(**base,observed=vals[0],dead=vals[1],all_dead=vals[2],cap=vals[3]))
        for arm,m in enumerate(ARMS):
            for r,init in enumerate(['mean',*INITS]):
                x=obs[arm,r]
                meta=dict(**base,model=m,init=init)
                for k,sample in [(0,'equal4'),(3,'history')]:
                    row=dict(**meta,sample=sample,mse=x[k],rmse=rmse(x[k]),bias=x[4+(k==3)],raw=x[6+(k==3)],
                         prediction=x[8+(k==3)],observation=x[8+(k==3)]-x[4+(k==3)],gain=obs[0,r,k]-x[k],
                         gain_resource=obs[-2,r,k]-x[k])
                    if k==0:row.update(common=x[1],local=x[2],common_gain=obs[0,r,1]-x[1],local_gain=obs[0,r,2]-x[2])
                    if r==0:
                        row.update(lo=bound[0,arm,k],hi=bound[1,arm,k],gain_lo=gains[0,arm,k],gain_hi=gains[1,arm,k],
                              resource_lo=rg[0,arm,k],resource_hi=rg[1,arm,k])
                        if k==0:
                            for h,f in [(1,'common'),(2,'local')]:
                                row[f+'_lo'],row[f+'_hi']=bound[:,arm,h]
                                row[f+'_gain_lo'],row[f+'_gain_hi']=gains[:,arm,h]
                        summary.append(row)
                    else:detail.append(row)
    check=compare(summary)
    table('absolute.csv',summary);table('initializations.csv',detail)
    table('coverage.csv',support)
    array('world_errors.npz',world=w,stage=stage,enemy=enemy,values=z[:,:, :,0,:],models=ARMS,
        fields=['mse','common','local','hist_mse','bias','hist_bias','raw','hist_raw','pred','hist_pred'])
    emit('replication.json',dict(primary=primary,worlds=len(set(w)),slots=len(items),state_rows=4*len(w),
        unique_states=len(set(t for x in items for t in x['endpoints'])),games=32*y.shape[0]*4,**check))
    print('independent squared errors',primary,check,flush=True)

def compare(results):
    index={(x['scope'],x['target'],x['model'],x['sample']):x for x in results}
    diff=[]
    for filename in ['strength','decomposition']:
        path=ROOT/'recomputed'/(filename+'.csv')
        assert sha(path)==sha(ROOT/'reference/results'/path.name)
        for row in rows(path):
            k=(row['scope'],row['target'],row['model'])
            eq=index[(*k,'equal4')]
            hh=index[(*k,'history')]
            if filename=='strength':
                want=dict(worlds=eq['worlds'],menus=eq['menus'],MSE=eq['mse'],MSE_lo=eq['lo'],MSE_hi=eq['hi'],
                   RMSE=eq['rmse'],bias=eq['bias'],V7_minus_MSE=eq['gain'],gain_lo=eq['gain_lo'],gain_hi=eq['gain_hi'],
                   raw16_MSE=eq['raw'],menu_mean_MSE=eq['common'],centered_MSE=eq['local'],history_MSE=hh['mse'])
            else:
                field={'background':'common','within':'local','historical':'mse'}[row['metric']]
                src=hh if field=='mse' else eq
                a='gain' if field=='mse' else field+'_gain'
                want=dict(MSE=src[field],gain=src[a],lo=src[a+'_lo'],hi=src[a+'_hi'])
            for name,v in want.items():
                if v is None:assert row[name]==''
                else:diff.append(abs(float(row[name])-v))
    assert max(diff)<5.01e-9
    return dict(values=len(diff),max_abs=max(diff))
if __name__=='__main__':tests();solve()
