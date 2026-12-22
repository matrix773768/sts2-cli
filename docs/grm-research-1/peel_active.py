"""Disagreement-guided interventions. Every candidate search sees only paid-for labeled observations."""
from peel_menu import *
from family_check import strict
from inverse_fit import load
POOL=192;NQUERY=128;DOSE=[4,8,16,32,64]
def dataset(seed,per,wide):
    book=strict()
    r=np.random.default_rng(seed)
    cases=[];pos=[]
    for k,num in ((3,3),(4,9),(5,wide),(6,wide)):
        names=[i for i in range(len(forms(k)))if k==6 or (book[k,i][0]==i and not book[k,i][1])]
        for t in sorted(r.choice(names,num,False).tolist()):
            for i in range(per):
                cases.append((k,t,i))
                pos.append(r.permutation(8)[:k].tolist())
    x=r.integers(0,8,(len(cases),8,POOL+NQUERY),dtype=np.int32)
    x[:,:,96:POOL]=r.choice(np.array([0,0,1,2,4,5,7,7],np.int32),(len(cases),8,96))
    x[:,:,POOL+64:]=r.integers(0,15,(len(cases),8,64),dtype=np.int32)
    for v in x:
        if np.unique(v,axis=1).shape[1]!=v.shape[1]:
            raise ValueError('new fixed seed needed before fitting')
    y=np.stack([exact(forms(k)[j],p,v)for (k,j,_),p,v in zip(cases,pos,x)])
    return cases,pos,x,y
def disagree(v,ok,merit,avail,count):
    # Dedup by outputs on the unlabelled pool. Priority for fitting explanations.
    seen=set();ids=[]
    for j in np.argsort(-merit):
        if merit[j]<-1.e8:continue
        data=v[j].tobytes()
        if data not in seen:
            ids.append(j);seen.add(data)
        if len(ids)>=18:break
    a,b=np.triu_indices(len(ids),1)
    p=v[ids];mass=np.where(ok[ids],1.,.12)
    sep=p[a]!=p[b];weights=mass[a]*mass[b]
    ans=[]
    for j in range(count):
        ig=weights@sep
        ig[~avail]=-1
        k=int(ig.argmax());ans.append(k);avail[k]=False
        weights*=np.where(sep[:,k],.25,1.)
    return ans
def choose(kind,avail,est,v,eq,merit,n,rng):
    if kind=='disagree':
        return np.array([disagree(v[i],eq[i],merit[i],avail[i].copy(),n)for i in range(len(avail))])
    if kind=='passive':criterion=np.broadcast_to(-np.arange(POOL,dtype=float),(len(v),POOL)).copy()
    elif kind=='boundary':
        criterion=rng.random(avail.shape);criterion[:,:96]-=2.
    elif kind=='mixed':criterion=rng.random(avail.shape)
    elif kind=='self':
        y=est.astype(float)
        criterion=np.abs(np.log1p(y)-np.median(np.log1p(y),axis=1)[:,None])+rng.random(avail.shape)*1e-4
    else:raise ValueError(kind)
    criterion[~avail]=-1.e8
    return np.argsort(-criterion,axis=1)[:,:n]
def acquire(net,x,ask,width,kind,device,rseed,path):
    assert x.shape[2]==POOL
    ids=np.arange(len(x))[:,None];idx=np.tile(np.arange(4),(len(x),1))
    r=np.random.default_rng(rseed)
    available=np.ones((len(x),POOL),bool)
    y0=None;bank=None;results=[];times=[]
    for n in DOSE:
        start=time.perf_counter()
        new=idx[:,0 if y0 is None else y0.shape[1]:]
        assert available[ids,new].all()
        available[ids,new]=False
        q=ask(new)
        y0=q if y0 is None else np.hstack((y0,q))
        assert idx.shape==y0.shape==(len(x),n)
        observed=x[ids,:,idx].transpose(0,2,1)
        path0,hits,choices,best,hyp,prior=gather(net,observed,y0,width,device)
        dt=time.perf_counter()-start
        # Always retain current winner and all considered alternatives.
        nowpaths=np.concatenate([path0[:,None],hyp],axis=1)
        nowpriors=np.concatenate([best[:,None]+.001,prior],axis=1)
        vals=multiple(nowpaths,x)
        est=vals[:,0].copy()
        assert np.array_equal((est[ids,idx]==y0).all(1),hits.sum(1)>0)
        if bank is not None:
            oldpaths,oldv,prev=bank
            nowpaths=np.concatenate([nowpaths,oldpaths],1)
            vals=np.concatenate([vals,oldv],1)
            nowpriors=np.concatenate([nowpriors,prev],1)
        fitted=np.take_along_axis(vals,idx[:,None],2)==y0[:,None]
        accept=fitted.all(2)&(nowpriors>-1.e8)
        merit=np.where(accept,nowpriors,2*fitted.mean(-1)-1)
        merit[nowpriors<=-1.e8]=-1.e9
        # Old hypotheses can only override a cold failure with a complete fit.
        bestid=np.where((best>80)|(~accept.any(1)),0,merit.argmax(1))
        warm=nowpaths[ids[:,0],bestid]
        retained=merit.argsort(1)[:,-32:]
        bank=(nowpaths[ids,retained].copy(),vals[ids,retained].copy(),nowpriors[ids,retained].copy())
        destination=path/(str(n)+'.npz')
        z=dict(support=idx.copy(),observed=y0.copy(),action=path0,warm=warm,menu=hyp.astype(np.int16),exact=hits.sum(1),accepted=accept.any(1),valid=choices.sum(1),selection=bestid,edge=(idx>=96).sum(1),nonzero=(y0>0).sum(1))
        if n<DOSE[-1]:
            nextids=choose(kind,available,est,vals,accept,merit,n,r)
            idx=np.concatenate([idx,nextids],1)
        if destination.exists():
            old=get_np(destination)
            assert all(np.array_equal(old[k],v)for k,v in z.items())
        else:save_np(destination,**z)
        results.append(z)
        times.append(dict(n=n,seconds=time.perf_counter()-start,search=dt,digest=fh(destination),health=safety()))
        print(now(),kind,n,'sealed choices',round(times[-1]['seconds'],2),flush=True)
        if left()<8400 or (X/'PAUSE').exists():return None,None
    return results,times
def execute(alg,seed,step,mode,rseed,per,wide,width,device):
    cases,pos,x,y=dataset(rseed,per,wide)
    net=load(alg,seed,step,device)
    path=D/'active-interval'/f'{alg}-{seed}-{step}-{mode}-{rseed}-{per}-{wide}-{width}'
    put(path/'data.json',dict(seed=seed,step=step,method=alg,mode=mode,rseed=rseed,per=per,wide=wide,width=width,device=device,source=fh('peel_active.py'),tool=fh('peel_menu.py'),cases=cases,pos=pos,x=sha(x.tobytes()),y=sha(y.tobytes())))
    if (path/'done.json').exists():return
    issued=np.zeros((len(cases),POOL),bool)
    ids=np.arange(len(cases))[:,None]
    def ask(q):
        assert 0<=q.min() and q.max()<POOL and not issued[ids,q].any()
        issued[ids,q]=True
        return y[ids,q].copy()
    results,times=acquire(net,x[:,:,:POOL].copy(),ask,width,mode,device,rseed,path)
    if not results:return
    assert (issued.sum(1)==64).all()
    U=x[:,:,POOL:];T=y[:,POOL:]
    log=[];metrics={}
    for u in results:
        n=u['support'].shape[1]
        cold=multiple(u['action'][:,None],U)[:,0]
        warm=multiple(u['warm'][:,None],U)[:,0]
        menu=multiple(u['menu'].astype(np.int64),U)
        metrics[str(n)]=dict(self_ok=(cold==T).all(1).tolist(),normal=(cold[:,:64]==T[:,:64]).all(1).tolist(),wide=(cold[:,64:]==T[:,64:]).all(1).tolist(),memory=(warm==T).all(1).tolist(),available=(menu==T[:,None]).all(2).any(1).tolist())
        log.append((n,sum(metrics[str(n)]['self_ok']),sum(metrics[str(n)]['memory']),sum(metrics[str(n)]['available'])))
    print(now(),path.name,len(cases),log,flush=True)
    put(path/'done.json',dict(times=times,metrics=metrics,summary=log))
if __name__=='__main__':
    alg,seed,step,rseed,per,wide,width,device=sys.argv[1:9]
    seed_all(175801)
    for mode in sys.argv[9:]:
        if left()<8400 or (X/'PAUSE').exists():break
        with job('peel-active-'+alg+'-'+seed+'-'+rseed+'-'+mode):
            execute(alg,int(seed),int(step),mode,int(rseed),int(per),int(wide),int(width),device)
