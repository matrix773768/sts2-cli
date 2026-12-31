"""Recover the sign of resource-informed decisions, not just the value RMSE."""
from centre import *
import link_report
LENGTH=(1,2,4,8,12,18,66)
def best(mat,k):
    j=np.argmax(mat < mat.min(axis=-1,keepdims=True)+1e-8,axis=-1)
    return np.where(mat[:,k]<mat.min(axis=-1)+1.e-8,k,j)
def analyse(a,arms):
    states,idx=cases(a)
    adjust=[]
    for m in arms:
        path=locations(a,m);meta=read(path.with_suffix('.ok'))
        assert digest(path)==meta['sha']and digest(link_menu.BASE/f'D21-{a}.gz')==meta['reference']
        adjust.append(np.load(path,mmap_mode='r'))
    begin=0
    modes=['raw']+[tag+'_'+key for tag in arms for key in ('first','hand','all')]
    labels=[(m,str(n))for n in LENGTH for m in modes]+[(m,t)for t in ('screen','confirm')for m in modes]+[('D21','quote'),('D21','full'),('T','actual'),('menu','optimal')]
    records=collections.defaultdict(lambda:np.zeros((len(labels),6)))
    raw=load_q(a);err=np.zeros((len(modes),8))
    detail={};terms=[]
    for j,seed,(_,_,lst,_)in raw:
        z,s,d,V,opt,menu=states[j]
        w,opts,proposal,visits=idx[j];k=opts.index(w)
        assert opts==[o[0]for o in lst]
        t=np.array([float(menu[u][1]-V)for u in opts])
        q=np.array([v[2]for v in lst]);r=np.array([v[3]for v in lst])
        costs=np.array([v[4]for v in lst])
        end=begin+len(opts)
        adj=np.concatenate([np.zeros_like(costs)[...,None]]+[p[begin:end]for p in adjust],axis=2)
        begin=end
        v=costs[None]-adj.transpose(2,0,1)
        # Values can be negative. No nonnegative truncation or early stopping.
        c=v.cumsum(axis=2)
        sel=[best(c[:,:,n-1]/n,k)for n in LENGTH]
        gain=v[:,k:k+1,:]-v
        b=gain[:,:,:18];h=gain[:,:,18:]
        first=b.mean(axis=2)-.9*(.45+.48*b.std(axis=2,ddof=1)/18**.5)
        first[:,k]=0
        select=first.argmax(axis=1)
        test=h.mean(axis=2)+.1*first-(.45+.48*h.std(axis=2,ddof=1)/48**.5)
        mask=np.arange(len(modes))
        guarded=np.where(test[mask,select]>0,select,k)
        pick=np.concatenate(sel+[select,guarded,best(np.stack((q,r)),k),[k,int(t.argmin())]])
        regret=t[pick];diff=t[k]-regret
        score=np.column_stack([regret,diff,np.maximum(diff,0),np.maximum(-diff,0),pick!=k,abs(diff)>1e-8])
        for master,num in visits:records[master]+=score
        # Sum over actual occurrence counts. Compare to the exact expectation under the very same D21 continuation.
        true=r[k]-r
        noise=gain.mean(axis=2)-true
        variability=gain.var(axis=2,ddof=1).sum(axis=1)
        rows=np.column_stack([np.full(len(modes),len(opts)-1),noise.sum(axis=1),abs(noise).sum(axis=1),
            (noise**2).sum(axis=1),variability,((b.mean(axis=2)-true)**2).sum(axis=1),
            (v<0).sum(axis=(1,2)),np.full(len(modes),len(opts)*66)])
        err+=rows*len(visits)
        if 'D21'in arms:
            m=labels.index(('D21_all','18'));l=labels.index(('D21','quote'))
            if abs(regret[l]-regret[m])>1.e-8:
                for sign,key in ((1,'better'),(-1,'worse')):
                    val=sign*(regret[l]-regret[m])
                    if val>detail.get(key,{}).get('size',0):
                        detail[key]=dict(a=a,j=j,case=key,size=val,master=visits[0][0],turn=z+1,
                           state=str(s[0]),hand=op.hand(s[1]),bag=op.hand(s[2]),T=op.show(op.word(w)),
                           quote=op.show(op.word(opts[pick[l]])),controlled=op.show(op.word(opts[pick[m]])),Q_T=t[k],
                           Q_quote=regret[l],Q_controlled=regret[m],D21_margin=q[pick[l]]-q[pick[m]],
                           exact_roll=r[pick[l]]-r[pick[m]],pilot=b[modes.index('D21_all'),pick[m]].mean()-b[modes.index('D21_all'),pick[l]].mean())
    assert all(begin==len(t)for t in adjust)and len(records)==360
    for m,(n,bias,mae,mse,var,mse18,neg,quotes)in zip(modes,err,strict=True):
        terms.append(dict(a=a,mode=m,pairs=n,bias=bias/n,mae=mae/n,rmse=(mse/n)**.5,var=var/n,
            pilot=(mse18/n)**.5,negative=neg,values=quotes))
    return labels,records,terms,list(detail.values())
def run_report(group):
    bundle=read(DOC/('LOCK-CENTRE-'+group.upper()+'.json'))['plan']
    cells=bundle['cells'];arms=bundle['arms']
    key='CENTRE-'+group.upper()
    seeds=sorted(validate()['seeds'])
    boot=np.random.default_rng(757649).multinomial(360,np.ones(360)/360,B)/360
    boot=np.vstack((np.ones(360)/360,boot))
    terms=[];fail=[];allcost=[];per=[];summary=[];counters=[]
    for a in cells:
        labels,tab,work,cases0=analyse(a,arms)
        x=np.stack([tab[s]for s in seeds])
        terms+=work;fail+=cases0;allcost.append(x)
        for (m,t),v in zip(labels,x.mean(axis=0),strict=True):
            per.append(dict(a=a,m=m,n=t,**dict(zip(('R','net','fix','harm','changed','effective'),v))))
        print(group,a,[(m,t,round(x[:,l,0].mean(),4))for l,(m,t)in enumerate(labels)if (m,t)in [('D21_all','18'),('D21','quote'),('raw','18')]],flush=True)
    stacked=np.stack(allcost)
    p=C/(key+'.npy')
    if not p.exists():
        with p.open('xb')as f:np.save(f,stacked)
    assert np.array_equal(np.load(p),stacked)
    z=stacked.mean(axis=0)
    for (m,t),raw0 in zip(labels,z.transpose(1,0,2),strict=True):
        item=dict(m=m,n=t,cells=len(cells))
        for k,u in zip(('R','net','fix','harm','changed','effective'),raw0.T,strict=True):
            ci(item,k,boot@u)
        summary.append(item)
        if (m,t)in [('D21_all','18'),('D21_all','1'),('D21','quote'),('D21','full'),('raw','18'),('raw','confirm'),('F00_all','18')]:
            print(m,t,*[round(item[k],4)for k in ('R','R_lo','R_hi','net','fix','harm')])
    target=labels.index(('D21_all','18'))
    for l,(m,t)in enumerate(labels):
        if target==l:continue
        contrast=dict(base=m,n=t)
        d=stacked[:,:,l,0]-stacked[:,:,target,0]
        ci(contrast,'gain',boot@d.mean(axis=0))
        avg=d.mean(axis=1)
        contrast.update(best=cells[avg.argmax()],top=avg.max(),worst=cells[avg.argmin()],bottom=avg.min(),
            positive=sum(avg>0),drop=(avg.sum()-avg.max())/(len(avg)-1))
        counters.append(contrast)
    for label,x in [('CELLS',per),('TOTAL',summary),('OVER',counters),('ERROR',terms),('CASES',fail)]:
        save(DOC/(key+'-'+label+'.csv'),x)
if __name__=='__main__':
    if sys.argv[1].isdigit():
        a=int(sys.argv[1]);q=analyse(a,['D21']);print(q[2][-1])
    else:run_report(sys.argv[1])
