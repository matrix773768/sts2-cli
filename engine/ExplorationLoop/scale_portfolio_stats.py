"""Equal-encounter inference for paired closed-policy conditional outcomes."""
from collections import Counter
from itertools import combinations
import numpy as np

from scale_portfolio_paths import DOSES, NAMES
from pilot_portfolio_analyze import choice_ranks, scalar

REPLICATES=8192
PAIRS=tuple(combinations(range(len(NAMES)),2))
ADAPT_Z=2.2414
ADAPT_MARGIN=.25


class Design:
    """Bootstrap source roots within encounter; fixed equal encounter weights."""

    def __init__(self,roots,n=REPLICATES,seed=15202):
        assert len({r["seed"] for r in roots})==len(roots)
        groups={e:np.array([i for i,r in enumerate(roots) if r["encounter"]==e])
                for e in sorted({r["encounter"] for r in roots})}
        self.groups=groups
        self.weights=np.empty(len(roots))
        self.resampled=np.empty((n,len(roots)))
        self.counts={}
        rng=np.random.default_rng(seed)
        for e,ix in groups.items():
            size=len(ix)
            count=rng.multinomial(size,np.full(size,1/size),size=n)
            weight=1/(len(groups)*size)
            self.weights[ix]=weight
            self.counts[e]=count
            self.resampled[:,ix]=weight*count

    def mean(self,root):
        return self.weights@root

    def draws(self,root):
        return self.resampled@root

    def summary(self,root):
        return bounds(self.mean(root),self.draws(root))


def bounds(point,draws):
    good=np.isfinite(draws)
    ci=np.quantile(draws[good],[.025,.975]).tolist() if np.any(good) else None
    return dict(mean=scalar(point),ci95=ci)


def performance(h,jb,potions,entry,design):
    diff=(h-jb).mean(axis=1)
    wins=(h>0)
    baseline=(jb>0)
    out=dict(gain=design.summary(diff),loss=float(design.mean(entry-h.mean(axis=1))),
             win_rate=float(design.mean(wins.mean(axis=1))),deaths=int((~wins).sum()),
             rescued=int((wins&~baseline).sum()),new_deaths=int((~wins&baseline).sum()),routes=int(h.size))
    if potions is not None:
        out["potions"]=float(design.mean(potions.mean(axis=1)))
    return out


def take(h,picked,fold):
    return h[np.arange(len(h)),picked,fold]


def adaptive(h):
    """Consider prefixes in order; later scores never affect an earlier stop."""
    n=len(h)
    folds=h.transpose(0,2,1,3).reshape(2*n,h.shape[1],h.shape[-1])
    pending=np.arange(2*n)
    size=np.empty(2*n,dtype=int)
    choice=np.empty(2*n,dtype=int)
    for k in (32,64,100):
        prefix=folds[pending,:,:k]
        leader=prefix.mean(axis=-1).argmax(axis=1)
        if k==100:
            stop=np.ones(len(pending),dtype=bool)
        else:
            values=prefix[np.arange(len(pending)),leader]
            contrast=prefix-values[:,None,:]
            ceiling=contrast.mean(axis=-1)+ADAPT_Z*contrast.std(axis=-1,ddof=1)/np.sqrt(k)
            stop=np.max(ceiling,axis=1)<=ADAPT_MARGIN
        size[pending[stop]]=k
        choice[pending[stop]]=leader[stop]
        pending=pending[~stop]
    return choice.reshape(n,2),size.reshape(n,2)


def agreement(means,design):
    maxima=means.argmax(axis=1)
    corr=np.full(len(means),np.nan)
    for i,(a,b) in enumerate(means.transpose(0,2,1)):
        x=choice_ranks(a)
        y=choice_ranks(b)
        if np.ptp(x) and np.ptp(y):
            corr[i]=np.corrcoef(x,y)[0,1]
    good=np.isfinite(corr)
    matches=maxima[:,0]==maxima[:,1]
    return dict(same=int(matches.sum()),roots=int(len(matches)),match=float(design.mean(matches)),
                spearman=scalar(design.mean(np.nan_to_num(corr))/design.mean(good)) if np.any(good) else None,
                ranking_roots=int(good.sum()))


def signal(means,design):
    diffs=np.stack([means[:,i]-means[:,j] for i,j in PAIRS],axis=1)
    a,b=diffs[:,:,0],diffs[:,:,1]
    q=a*b
    noise=.5*(a-b)**2
    sign_valid=(a!=0)&(b!=0)
    sign_agree=sign_valid&(np.sign(a)==np.sign(b))
    def summarize(qv,nv,valid,agree):
        noise_scalar,signal_scalar=design.mean(nv),design.mean(qv)
        return dict(real_hp2=design.summary(qv),noise_hp2=design.summary(nv),
                    snr=scalar(signal_scalar/noise_scalar) if noise_scalar>0 else None,
                    repeat_rmse=float(np.sqrt(2*noise_scalar)),
                    sign_agreement=float(design.mean(agree)/design.mean(valid)) if design.mean(valid)>0 else None)
    out=summarize(q.mean(axis=1),noise.mean(axis=1),sign_valid.mean(axis=1),sign_agree.mean(axis=1))
    out.update(nonzero_pairs=int(sign_valid.sum()),pairs=int(a.size),**agreement(means,design))
    out["models"]={}
    for k,(i,j) in enumerate(PAIRS):
        out["models"][NAMES[i]+"|"+NAMES[j]]=summarize(q[:,k],noise[:,k],sign_valid[:,k],sign_agree[:,k])
    return out,diffs


def components(diffs,design):
    """Cross-batch G/B/W with cross-root U-statistics within each encounter."""
    if any(len(ix)<2 for ix in design.groups.values()):
        return dict(reason="a represented encounter has fewer than two independent complete roots")
    a,b=diffs[:,:,0],diffs[:,:,1]
    q=a*b
    m=[]
    qboot=[]
    mboot=[]
    a_mean=[]
    b_mean=[]
    a_boot=[]
    b_boot=[]
    for e,ix in design.groups.items():
        x,y,z=a[ix],b[ix],q[ix]
        n=len(ix)
        xsum,ysum=x.sum(axis=0),y.sum(axis=0)
        m.append((xsum*ysum-z.sum(axis=0))/(n*(n-1)))
        a_mean.append(xsum/n)
        b_mean.append(ysum/n)
        c=design.counts[e]
        xb,yb=c@x,c@y
        count_sq=c*c
        # Exclude every bootstrap duplicate of the same source identity.
        denominator=n*n-count_sq.sum(axis=1)
        numerator=xb*yb-count_sq@z
        mboot.append(np.divide(numerator,denominator[:,None],out=np.full_like(numerator,np.nan),
                               where=denominator[:,None]>0))
        a_boot.append(xb/n)
        b_boot.append(yb/n)
        qboot.append((c@z)/n)
    count=len(design.groups)

    def values(me,xa,ya,total):
        xa,ya=np.stack(xa),np.stack(ya)
        within=np.mean(me,axis=0)
        cross=xa.sum(axis=0)*ya.sum(axis=0)-(xa*ya).sum(axis=0)
        global_sq=(within*count+cross)/(count*count)
        return dict(Q=total,G=global_sq,B=within-global_sq,W=total-within)
    point=values(m,a_mean,b_mean,design.mean(q))
    draws=values(mboot,a_boot,b_boot,np.mean(qboot,axis=0))
    assert np.max(np.abs(point["Q"]-point["G"]-point["B"]-point["W"]))<1e-10
    assert np.nanmax(np.abs(draws["Q"]-draws["G"]-draws["B"]-draws["W"]))<1e-10
    out={c:bounds(np.mean(x),draws[c].mean(axis=1)) for c,x in point.items()}
    out["component_contrasts"]={f"{a}-{b}":bounds(np.mean(point[a]-point[b]),(draws[a]-draws[b]).mean(axis=1))
                                for a,b in (("W","B"),("W","G"),("B","G"))}
    out["models"]={NAMES[i]+"|"+NAMES[j]:{c:bounds(x[k],draws[c][:,k]) for c,x in point.items()}
                   for k,(i,j) in enumerate(PAIRS)}
    out["valid_bootstrap"]=int(np.isfinite(draws["G"][:,0]).sum())
    out["encounter_means"]={e:{NAMES[i]+"|"+NAMES[j]:[float(a_mean[k][p]),float(b_mean[k][p]),float(m[k][p])]
                              for p,(i,j) in enumerate(PAIRS)}
                           for k,e in enumerate(design.groups)}
    return out


def root_cost(cost,size):
    """Measured prefix cost from both source folds, with proof batch costs amortized."""
    use=np.arange(cost.shape[-1])[None,None,None,:]<size[:,None,:,None]
    return np.where(use,cost,0.).sum(axis=(1,2,3))


def evaluate(h,p,cost,roots,plan,detail=False):
    n=len(roots)
    if not n:
        return dict(roots=0),[]
    des=Design(roots)
    entry=np.array([r["hp"] for r in roots])
    jb=h[:,0].reshape(n,-1)
    hist=NAMES.index(plan["historical_global"])
    fixed=h[:,hist].reshape(n,-1)
    mapped_i=np.array([NAMES.index(plan["historical_five_map"][r["encounter"]]) for r in roots])
    mapped=h[np.arange(n),mapped_i].reshape(n,-1)
    mapped_p=p[np.arange(n),mapped_i].reshape(n,-1)
    oracle=h.max(axis=1).reshape(n,-1)
    full_mask=np.array([plan["historical_full_map"].get(r["encounter"]) in NAMES for r in roots])
    result=dict(roots=n,encounters=list(des.groups),
                fixed={name:performance(h[:,i].reshape(n,-1),jb,p[:,i].reshape(n,-1),entry,des)
                       for i,name in enumerate(NAMES)},
                encounter=performance(mapped,jb,mapped_p,entry,des),
                oracle=performance(oracle,jb,None,entry,des),
                full_history_covered=int(full_mask.sum()))
    if np.any(full_mask):
        ix=np.flatnonzero(full_mask)
        t=NAMES.index
        model=np.array([t(plan["historical_full_map"][roots[i]["encounter"]]) for i in ix])
        result["full_history_supported"]=performance(h[ix,model].reshape(len(ix),-1),jb[ix],
                p[ix,model].reshape(len(ix),-1),entry[ix],Design([roots[i] for i in ix]))
    scores={}
    choices={}
    sizes={}
    for k in DOSES:
        scores[k]=h[:,:,:,:k].mean(axis=-1)
        choices[k]=scores[k].argmax(axis=1)
        sizes[k]=np.full((n,2),k)
    choices["adaptive"],sizes["adaptive"]=adaptive(h)
    result["doses"]={}
    selected={}
    oracle_diff=(oracle-jb).mean(axis=1)
    oracle_gain=result["oracle"]["gain"]
    has_fraction=oracle_gain["mean"]>=.25 and oracle_gain["ci95"][0]>0
    for k,choice in choices.items():
        va,vb=take(h,choice[:,1],0),take(h,choice[:,0],1)
        pa,pb=take(p,choice[:,1],0),take(p,choice[:,0],1)
        epoch=np.concatenate((va,vb),axis=1)
        selected[k]=epoch
        dose=dict(A_to_B=performance(vb,h[:,0,1],pb,entry,des),B_to_A=performance(va,h[:,0,0],pa,entry,des),
                  symmetric=performance(epoch,jb,np.concatenate((pa,pb),axis=1),entry,des),
                  vs_history=des.summary((epoch-fixed).mean(axis=1)),vs_encounter=des.summary((epoch-mapped).mean(axis=1)),
                  picks={"A":dict(Counter(NAMES[i] for i in choice[:,0])),
                         "B":dict(Counter(NAMES[i] for i in choice[:,1]))},
                  dose_mean=float(des.mean(sizes[k].mean(axis=1))),
                  dose_counts=dict(Counter(str(i) for i in sizes[k].ravel())),
                  selection_worker_s=float(root_cost(cost,sizes[k]).sum()),
                  changed_from_K100=int((choice!=choices[100]).sum()))
        if k!="adaptive":
            dose["stability"]=agreement(scores[k],des)
            score=scores[k][np.arange(n)[:,None],choice,np.arange(2)[None,:]]-scores[k][:,0]
            dose["within_fold_optimism"]=des.summary(score.mean(axis=1)-(epoch-jb).mean(axis=1))
        else:
            dose["stability"]=dict(roots=n,same=int((choice[:,0]==choice[:,1]).sum()))
        if has_fraction:
            gain=(epoch-jb).mean(axis=1)
            denom=des.draws(oracle_diff)
            rate=np.divide(des.draws(gain),denom,out=np.full_like(denom,np.nan),where=denom>0)
            dose["oracle_fraction"]=bounds(des.mean(gain)/oracle_gain["mean"],rate)
        result["doses"][str(k)]=dose
    result["direct"]={}
    for k,m in ((100,32),(100,64),(64,32),("adaptive",100)):
        x,y=selected[k],selected[m]
        v=(x-y).reshape(n,2,-1).mean(axis=2)
        changed=(choices[k]!=choices[m])[:,::-1]
        denominator=des.mean(changed.mean(axis=1))
        result["direct"][f"{k}-{m}"]=dict(gain=des.summary(v.mean(axis=1)),
             changed=int(changed.sum()),folds=int(changed.size),
             gain_on_discordant=scalar(des.mean((v*changed).mean(axis=1))/denominator) if denominator>0 else None,
             lost_at_least_one_hp=int(((v <= -1)&changed).sum()),
             death_flips=dict(rescued=int(((x>0)&(y==0)).sum()),added=int(((x==0)&(y>0)).sum())))
    details=[]
    if detail:
        for r,item in enumerate(roots):
            details.append(dict(id=item["id"],seed=item["seed"],encounter=item["encounter"],room=item["room"],
                  policy_mean={name:scores[100][r,j].tolist() for j,name in enumerate(NAMES)},
                  death_rate={name:(h[r,j]==0).mean(axis=-1).tolist() for j,name in enumerate(NAMES)},
                  chosen={str(k):[NAMES[j] for j in v[r]] for k,v in choices.items()},
                  adaptive_dose=sizes["adaptive"][r].tolist(),entry=item["hp"],
                  gains={str(k):float((x[r]-jb[r]).mean()) for k,x in selected.items()}))
    for k in (32,100):
        result[f"K{k}_signal"],delta=signal(scores[k],des)
        if detail:
            result[f"K{k}_components"]=components(delta,des)
    return result,details
