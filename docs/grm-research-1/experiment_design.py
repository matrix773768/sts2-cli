"""Development only. Fixed input pools and output-blind query acquisition."""
from numeric_eval import *
from dataclasses import dataclass
DOSES=(4,8,16,32,64)
NPOOL=192
TEST=128
def experimental_data(seed=719510,per=6,num=16,scale='normal'):
    # New identities not used for the main exam, pretraining, numeric_eval or quick criterion.
    c,p,X,Y=evaluation(seed,per,num,n=NPOOL,queries=TEST)
    assert len(X)==len(c)
    rng=np.random.default_rng(17493+seed)
    # pool 0:96 random, 96:192 mix of boundaries and interior.
    for lo,hi in [(96,192),(256,320)]:
        X[:,:,lo:hi]=rng.choice([0,0,1,2,4,5,7,7],X[:,:,lo:hi].shape)
    if scale=='wide':
        X[:,:,192:256]=rng.integers(0,15,X[:,:,192:256].shape)
    for i,((k,split,form,rep),pos) in enumerate(zip(c,p)):
        f=forms(k)[form]
        Y[i]=exact(f,pos,X[i])
        assert Y[i,197]==independent(f,pos,X[i,:,197])
    return c,p,X,Y
@dataclass
class Menu:
    actions:np.ndarray
    found:np.ndarray
    paths:np.ndarray
    error:np.ndarray
    prior:np.ndarray
    exacts:np.ndarray
@torch.inference_mode()
def frontier(model,x,y,width=4,depth=5,keep=16):
    b,d,n=x.shape;device=x.device
    assert d==SIZE and width<=TYPES and depth<SIZE
    index=torch.as_tensor(ix,device=device)
    rows=torch.arange(b,device=device);top=rows[:,None]
    path0=torch.full((b,1,depth),-1,dtype=torch.long,device=device)
    state=x[:,None];valid=torch.ones((b,1,d),device=device,dtype=torch.bool)
    score=torch.zeros((b,1),device=device)
    best=torch.full((b,),-1e6,device=device);solved=torch.zeros(b,device=device,dtype=torch.bool)
    picked=torch.full_like(path0[:,0],-1)
    matched=torch.zeros(b,device=device,dtype=torch.long)
    paths=[];errs=[];prob=[];counts=[]
    for i in range(depth):
        w=state.shape[1]
        target=y[:,None].expand(-1,w,-1)
        logits,values,closeness=model(state.flatten(0,1),target.flatten(0,1),valid.flatten(0,1))
        z=(logits.log_softmax(-1).view(b,w,TYPES)+score[:,:,None]).flatten(1)
        quality=closeness.reshape(b,w*TYPES)
        exact=quality==1.
        all_hits=exact.any(1)
        decision=torch.where(all_hits[:,None],z.masked_fill(~exact,-1e20),quality+z*1e-7)
        choice=decision.argmax(1)
        qual=quality[rows,choice]
        take=(qual>best)&~solved
        selected=path0[rows,choice//TYPES].clone();selected[:,i]=choice%TYPES
        picked=torch.where(take[:,None],selected,picked)
        best=torch.where(take,qual,best)
        matched=torch.where(all_hits&~solved,i+1,matched)
        solved|=all_hits
        # Retain support-consistent and nearly consistent alternative completions.
        rank_score=quality+z*1e-5
        pool=rank_score.topk(keep,1)[1]
        z0=path0[top,pool//TYPES].clone();z0[:,:,i]=pool%TYPES
        paths.append(z0);errs.append(1-quality[top,pool]);prob.append(z[top,pool]);counts.append(exact.sum(1,keepdim=True))
        if i+1==depth:break
        score,idx=torch.topk(z,width,dim=1,sorted=True)
        src=idx//TYPES;action=idx%TYPES
        state=state[top,src];valid=valid[top,src];path0=path0[top,src]
        path0[:,:,i]=action
        aa,cc=index[action][:,:,:2].unbind(2);rr=torch.arange(width,device=device)[None]
        state[top,rr,aa]=values.reshape(b,w*TYPES,n)[top,idx]
        valid[top,rr,cc]=False
    return (picked,matched,*[torch.cat(z,1) for z in (paths,errs,prob,counts)])
def batched_menu(model,x,y,width=4,device='cuda',keep=16,cells=4800):
    b=max(1,min(len(x),cells//(width*x.shape[2])))
    results=[]
    for i in range(0,len(x),b):
        data=[torch.as_tensor(a[i:i+b],device=device)for a in (x,y)]
        results.append([v.cpu().numpy()for v in frontier(model,*data,width,keep=keep)])
    return Menu(*[np.concatenate(v,0)for v in zip(*results)])
def many_values(paths,X,tile=12):
    b,m,d=paths.shape
    assert len(X)==b and X.shape[1]==SIZE
    preds=[]
    for j in range(0,b,tile):
        path0=paths[j:j+tile].reshape(-1,d)
        val=np.repeat(X[j:j+tile],m,0)
        last=np.zeros((len(val),val.shape[-1]),val.dtype)
        for h in range(d):
            ix2=np.nonzero(path0[:,h]>=0)[0]
            a,c,t=ix[path0[ix2,h]].T
            left=val[ix2,a];right=val[ix2,c]
            out=np.where(t[:,None]==0,left+right,np.where(t[:,None]==1,left*right,np.where(t[:,None]==2,(left-right).clip(min=0),(right-left).clip(min=0))))
            last[ix2]=out;val[ix2,a]=out
        preds.append(last.reshape(-1,m,val.shape[-1]))
    return np.concatenate(preds,0)
def separation(pred,error,score,avail,ask):
    # A version of query by committee. One vote per distinct vector on the unlabeled pool.
    key=np.lexsort((-score,error))
    different={}
    for j in key:
        if error[j]>1.e5:continue
        token=pred[j].tobytes()
        if token not in different:different[token]=j
        if len(different)==14:break
    ids=np.array(list(different.values()))
    p=pred[ids]
    weight=np.exp(-np.minimum((error[ids]-error[ids[0]])*12,8))
    a,b=np.triu_indices(len(p),1)
    distinguish=p[a]!=p[b]
    mass=weight[a]*weight[b]
    selected=[]
    for _ in range(ask):
        value=(mass@distinguish)/max(mass.sum(),1.e-20)
        value[~avail]=-1
        k=int(np.argmax(value))
        selected.append(k);avail[k]=False
        mass*=np.where(distinguish[:,k],.25,1.)
    return selected
def next_batch(kind,n,indices,menu,features,seed):
    b=len(indices)
    available=np.ones((b,NPOOL),bool)
    available[np.arange(b)[:,None],indices]=False
    ask=min(64,n*2)-n;assert ask>0
    r=np.random.default_rng(seed+n)
    if kind=='passive':res=np.broadcast_to(np.arange(n,n+ask),(b,ask))
    elif kind in ('boundary','mixed'):
        idx=r.random(available.shape)
        if kind=='boundary':idx[:,:96]=2
        idx[~available]=3
        res=np.argsort(idx,axis=1)[:,:ask]
    elif kind=='committee':
        y=many_values(menu.paths,features)
        res=np.array([separation(y[i],menu.error[i],menu.prior[i],available[i].copy(),ask)for i in range(b)])
    else:raise ValueError(kind)
    assert available[np.arange(b)[:,None],res].all()
    out=np.concatenate([indices,res],axis=1)
    assert not (np.diff(np.sort(out,axis=1),axis=1)==0).any()
    return out
def acquire(mode,net,x,ask,width,seed,offset=0,device='cuda'):
    assert x.shape[1:]==(SIZE,NPOOL)
    a=np.arange(len(x))[:,None];idx=np.broadcast_to(np.arange(4),(len(x),4)).copy()
    seen=None;blocks=[];notes=[]
    for n in DOSES:
        t=time.perf_counter()
        q=idx[:,0 if seen is None else seen.shape[1]:]
        label=ask(q)
        seen=label if seen is None else np.concatenate([seen,label],1)
        assert idx.shape==seen.shape==(len(x),n)
        m=batched_menu(net,x[a,:,idx].transpose(0,2,1),seen,width,device=device)
        dt=time.perf_counter()-t
        blocks.append((idx,seen,m))
        if n<DOSES[-1]:idx=next_batch(mode,n,idx,m,x,seed)
        notes.append(dict(n=n,offset=offset,elapsed=time.perf_counter()-t,search=dt,health=safety()))
    return blocks,notes
def run_active(name,model,mode,seed=719510,per=6,num=16,width=4,scale='normal',device='cuda'):
    start=time.perf_counter()
    c,pos,x,y=experimental_data(seed,per,num,scale)
    tag=f'{name}-{seed}-{per}-{num}-{width}-{scale}-{mode}'
    out=D/'acquire'/tag
    put(out/'info.json',dict(seed=seed,mode=mode,per=per,num=num,scale=scale,identity=name,cases=c,pos=pos,width=width,code=fh('experiment_design.py'),features=sha(x.tobytes()),answers=sha(y.tobytes())))
    if (out/'done.json').exists():return
    a=np.arange(len(c))[:,None]
    used=np.zeros_like(y[:,:NPOOL],np.bool_)
    def give(q):
        assert 0<=q.min() and q.max()<NPOOL and not used[a,q].any()
        used[a,q]=True
        return y[a,q].copy()
    steps,logs=acquire(mode,model,x[:,:,:NPOOL],give,width,seed,device=device)
    assert np.all(used.sum(1)==64)
    # Only after all choices are fixed are the independent query targets scored.
    checks=[];proof={}
    for idx,seen,m in steps:
        n=idx.shape[1]
        pred=many_values(m.actions[:,None,:],x)[:,0]
        variants=many_values(m.paths,x[:,:,NPOOL:])
        assert ((pred[a,idx]==seen).all(1)==(m.found>0)).all()
        good=(pred[:,NPOOL:]==y[:,NPOOL:])
        true_candidate=(variants==y[:,None,NPOOL:]).all(2)
        candidate_fits=(m.error==0)
        metrics=dict(normal=good[:,:64].all(1),boundary=good[:,64:].all(1),correct=good.all(1),num=good.sum(1),support=m.found,observations=(seen!=0).sum(1),boundary_asked=(idx>=96).sum(1),fit_count=m.exacts.sum(1),full_fit=(candidate_fits&true_candidate).any(1),listed=true_candidate.any(1))
        u=out/(str(n)+'.npz')
        if u.exists():assert np.array_equal(get_np(u)['action'],m.actions)
        else:save_np(u,action=m.actions,index=idx,seen=seen,alternatives=m.paths.astype(np.int16),quality=m.error,logp=m.prior,exact_count=m.exacts,**metrics)
        proof[n]=fh(u)
        checks.append([n,*[int(metrics[k].sum())for k in ('correct','normal','boundary','listed','full_fit')]])
    put(out/'done.json',dict(logs=logs,n=len(c),proof=proof,checks=checks,elapsed=time.perf_counter()-start))
    print(now(),tag,len(c),checks,round(time.perf_counter()-start,2),flush=True)
def test():
    seed_all(973)
    net=Guide('profile')
    c,p,x,y=experimental_data(per=2,num=2)
    rx,ry=x[:,:,:8],y[:,:8]
    z=batched_menu(net,rx,ry,4,'cpu')
    act,hit,fit=score_batch(net,rx,ry,4,5,'cpu')
    assert np.array_equal(z.actions,act)and np.array_equal(hit,z.found)
    out=many_values(z.paths,x)
    for i in range(len(c)):
        for j,a in enumerate(z.paths[i]):
            ok=interp(decode(a),x[i])
            assert np.array_equal(ok,out[i,j])
            assert bool(z.error[i,j]==0)==np.array_equal(ok[:8],ry[i])
    for m in ('passive','mixed','boundary','committee'):
        run_active('testonly',net,m,123456,1,1,4,'normal','cpu')
if __name__=='__main__':
    if sys.argv[1]=='test':
        with job('query-test'):test()
    else:
        method,seed,step,width,s,per,num,scale=sys.argv[1:9]
        seed_all(973)
        model=get(method,int(seed),int(step),'cuda')
        for mode in sys.argv[9:]:
            if left()<7200 or (X/'PAUSE').exists():break
            name=method+'_'+seed+'_'+step
            with job('query-'+name+'-'+s+'-'+width+'-'+mode):run_active(name,model,mode,int(s),int(per),int(num),int(width),scale)
