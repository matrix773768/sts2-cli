"""Why a hand-price control can work poorly on candidate DIFFERENCES."""
from variance_read import *
def moments(x,y):
    a=x-x.mean(axis=0);b=y-y.mean(axis=0)
    return np.stack([np.sum(a*a,axis=0),np.sum(a*b,axis=0),np.sum(b*b,axis=0)])/float(len(a)-1)
def summary(u,n,extras):
    xx,xy,yy=np.sum(u,axis=1)/n
    slope=xy/yy if yy>1e-10 else 0.
    return dict(extras,n=n,var=xx,cov=xy,control=yy,coef=slope,
        ratio=(xx-2*xy+yy)/xx if xx else 1.,ideal=1-slope*xy/xx if xx else 1.)
def main():
    bins=collections.defaultdict(list);records=[];sums=[];dual=[]
    for j,g in enumerate(data('recheck/early.gz')['cases']):
        h,z=item(j,g)
        if z is None:continue
        y=data('variance/'+str(j)+'.gz')['result']
        p=point(y,g['at'])['resource']
        own=z['raw'];x=np.zeros(own.shape+(4,));missing=present=fees=linked=0
        for pos,(ix,base,table)in enumerate(p['alloc']):
            k=g['ix'].index(ix)
            for i,rows0 in enumerate(table):
                for u,(turn,side,gaps)in enumerate(rows0):
                    q=np.asarray(side,dtype=float);f=q[0,1]-q[:,1].mean()
                    missing+=int(gaps>0);present+=1
                    fees+=int(gaps==0 and np.ptp(q[:,1])>0);linked+=int(gaps>0 and np.ptp(q[:,1])>0)
                    x[i,k,0 if gaps else 1]+=f
                    x[i,k,2 if turn<2 else 3]+=f
        np.testing.assert_allclose(x[:,:,0]+x[:,:,1],own-z['own'],atol=1e-7)
        np.testing.assert_allclose(x[:,:,2]+x[:,:,3],own-z['own'],atol=1e-7)
        dual.append(dict(j=j,cell=g['r']['cell'],i=g['r']['i'],n=present,gap=missing,priced_different=fees,
            fallback_different=linked))
        c={m:own-z[m]for m in ('own','fixed','flat','pooled','first_own','hp')}
        for i,m in enumerate(('missing','complete','near','far')):c[m]=x[:,:,i]
        for m,f in c.items():
            for mode in ('single','paired'):
                for n in (24,96):
                    val=lambda a:a[:n]if mode=='single'else learn.hp(a[:n])[:,1:]
                    v=moments(val(own),val(f))
                    bins[n,m,mode].append((g['r']['i'],v))
                    records.append(summary(v,v.shape[1],dict(j=j,cell=g['r']['cell'],i=g['r']['i'],length=n,m=m,mode=mode)))
    for (n,m,mode),z in bins.items():
        combined=np.hstack([v for _,v in z])
        item0=summary(combined,combined.shape[1],dict(length=n,m=m,mode=mode))
        residual=0.
        for i in sorted(set(r for r,v in z)):
            test=np.hstack([v for t,v in z if t==i]).sum(axis=1)
            train=combined.sum(axis=1)-test
            beta=train[1]/train[2]if train[2]>1e-8 else 0.
            residual+=test[0]-2*beta*test[1]+beta*beta*test[2]
        item0.update(held=residual/combined[0].sum());sums.append(item0)
        if n==96 and m in ('own','complete','missing','near','far'):
            print(m,mode,*[round(item0[k],4)for k in ('var','cov','control','coef','ratio','held')])
    print({k:sum(t[k]for t in dual)for k in list(dual[0])[3:]})
    save(DOC/'V-COMPONENTS.csv',sums);save(DOC/'V-GAPS.csv',dual)
    save(W/'variance-roles.csv',records)
if __name__=='__main__':main()
