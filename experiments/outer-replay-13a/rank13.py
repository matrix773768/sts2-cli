"""Historical endpoints only, within concrete opponent and stage-window.
Pair-weighted estimates. Bootstrap redraws ORIGINAL WORLDS, multiplying endpoint multiplicities.
"""
from statistics13a import *
def pair_summary(data,wi,wj,tag,influences,initial,worlds_in_scope):
    if not len(wi):
        return [dict(**tag,model=m,worlds=0,pairs=0,scope_worlds=worlds_in_scope) for m in ARMS]
    assert np.all(wi!=wj)
    ids,inv=np.unique(np.r_[wi,wj],return_inverse=True)
    a,b=np.split(inv,2);n=len(ids)
    # Isolated worlds with no in-stratum comparisons are outside this stratum's denominator.
    z=weights(n)
    vals=data.mean(2)
    est=vals.mean(0)
    parts=[]
    for j in range(0,len(z),500):
        v=z[j:j+500]
        mult=v[:,a]*v[:,b]
        tot=mult.sum(1)
        valid=tot>0
        w=mult[valid]/tot[valid,None]
        parts.append(evaluate(w,vals))
    boot=np.concatenate(parts)
    bounds=interval(boot)
    delta=boot-boot[:,[0]]
    relative=interval(delta)
    res_gain=interval(boot-boot[:,[-2]])
    total=vals.sum(0)
    degree=np.bincount(inv,minlength=n)
    impact=np.zeros((n,*est.shape))
    np.add.at(impact,a,vals);np.add.at(impact,b,vals)
    out=[]
    for m,model in enumerate(ARMS):
        x=est[m];lower,upper=bounds[:,m];L,U=relative[:,m]
        base=dict(**tag,model=model,worlds=n,pairs=len(wi),scope_worlds=worlds_in_scope,valid_draws=len(boot))
        inf=[]
        for k,s in enumerate(ids):
            remaining=len(wi)-degree[k]
            drop=(total-impact[k])/remaining if remaining else None
            record=dict(**tag,model=model,seed=int(s),pairs=int(degree[k]),incident=impact[k,m,0]/degree[k])
            if remaining:
                d=drop[m,0]-drop[0,0]
                record.update(loo=drop[m,0],delta_without=d,impact=(x[0]-est[0,0])-d)
                inf.append(d)
            influences.append(record)
        out.append(dict(**base,rank=x[0],lo=lower[0],hi=upper[0],vs_V7=x[0]-est[0,0],gain_lo=L[0],gain_hi=U[0],
            vs_resource=x[0]-est[-2,0],resource_lo=res_gain[0,m,0],resource_hi=res_gain[1,m,0],
            repeat=x[1],repeat_lo=lower[1],repeat_hi=upper[1],observed_tie=x[2],prediction_tie=x[3],
            comparable=x[4],pair_MSE=x[5],mse_reduction=est[0,5]-x[5],reduction_lo=-U[5],reduction_hi=-L[5],
            signal=x[6],pick=x[7],pick_lo=lower[7],pick_hi=upper[7],
            loo_min=min(inf,default=None),loo_max=max(inf,default=None)))
        for r,seed in enumerate(INITS):
            p=data[:,m,r].mean(0)
            initial.append(dict(**tag,model=model,seed=seed,n=n,pairs=len(wi),rank=p[0],pred_tie=p[3],mse=p[5],pick=p[7]))
    return out

def run():
    items,w,y,p,_=single()
    stage=np.array([(v['act']-1)*2+v['slot'] for v in items])
    e=np.array([v['enemies'] for v in items])
    h=np.array([v['history'] for v in items])
    cap=np.array([v['cap'] for v in items])
    size=np.array([len(v['post_names']) for v in items])
    reskey=np.array([v['resource_hash'] for v in items])
    token=np.array([v['endpoints'][v['history']] for v in items])
    obs=y[np.arange(len(y)),:,:,h]
    pred=p[np.arange(len(y)),:,:,:,h]
    i,j=np.triu_indices(len(w),1)
    result=[];initial=[];influences=[]
    for k,kind in enumerate(['elite','boss']):
        valid=(w[i]!=w[j])&(stage[i]==stage[j])&(e[i,k]==e[j,k])
        a=i[valid];b=j[valid]
        diff=obs[a,k]-obs[b,k]
        val=diff.mean(1)[:,None,None]
        ax=pred[a,k]-pred[b,k]
        rep=signed(diff[:,0],diff[:,1])[:,None,None]
        scores=np.stack(np.broadcast_arrays(signed(ax,val),rep,val==0,ax==0,(ax!=0)&(val!=0),
                corrected(ax,val,(diff[:,0]-diff[:,1])[:,None,None]/2),
                (diff[:,0]*diff[:,1])[:,None,None],np.sign(ax)*val/2),axis=-1)
        same=token[a]==token[b]
        gap=abs(cap[a]-cap[b])
        sets=dict(all=gap>=0,cap_equal=gap==0,cap_within5=gap<=5,cap_diff=gap!=0,
                  cap_1to5=(gap>0)&(gap<=5),cap_over5=gap>5,exact_resource=(reskey[a]==reskey[b])&~same,
                  equal_cap_size=(gap==0)&(size[a]==size[b])&~same,distinct=~same)
        for s,name in enumerate([*STAGES,'pooled']):
            domain=(stage[a]==s) if s<4 else np.ones(len(a),bool)
            worlds=len(set(w[stage==s])) if s<4 else len(set(w))
            for group,mask in sets.items():
                sel=domain&mask
                tag=dict(stage=name,target=kind,subset=group)
                result.extend(pair_summary(scores[sel],w[a[sel]],w[b[sel]],tag,influences,initial,worlds))
            if s<4:
                for name_e in sorted(set(e[stage==s,k])):
                    sel=domain&(e[a,k]==name_e)
                    result.extend(pair_summary(scores[sel],w[a[sel]],w[b[sel]],
                        dict(stage=name,target=name_e,subset='all'),influences,initial,len(set(w[(stage==s)&(e[:,k]==name_e)]))))
            print(kind,name,len(result),flush=True)
    ref=ROOT/'recomputed/rank.csv'
    assert sha(ref)==sha(ROOT/'reference/results/rank.csv')
    diffs=[]
    for r in rows(ref):
        row,=[x for x in result if x['target']==r['target'] and x['stage']==r['stage'] and x['model']==r['model'] and x['subset']=='all']
        for k1,k2 in zip(('pairs','worlds','observed_tie','AB_agreement','rank16'),('pairs','worlds','observed_tie','repeat','rank')):
            diffs.append(abs(float(r[k1])-row[k2]))
    assert max(diffs)<5.01e-9
    table('rank.csv',result);table('rank_initializations.csv',initial)
    emit('rank_influence.json.gz',influences)
    emit('rank_check.json',dict(count=len(diffs),max_abs=max(diffs)))
if __name__=='__main__':run()
