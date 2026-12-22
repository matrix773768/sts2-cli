"""Batched bottom-up search. Only the numeric support gets into search()."""
from guide import *
TYPES=len(ACTIONS)
@torch.inference_mode()
def search(model,x,y,width=4,depth=5,stream=False):
    b,d,n=x.shape;device=x.device
    assert d==SIZE and width<=TYPES and depth<SIZE
    index=torch.as_tensor(ix,device=device)
    rows=torch.arange(b,device=device)
    path=torch.full((b,1,depth),-1,dtype=torch.long,device=device)
    state=x[:,None];valid=torch.ones((b,1,d),device=device,dtype=torch.bool)
    score=torch.zeros((b,1),device=device)
    best=torch.full((b,),-1e6,device=device);solved=torch.zeros(b,device=device,dtype=torch.bool)
    picked=torch.full_like(path[:,0],-1)
    matched_at=torch.zeros(b,device=device,dtype=torch.long)
    for i in range(depth):
        w=state.shape[1]
        target=y[:,None].expand(-1,w,-1)
        # Ranking has no view of future query inputs, target expression length or solution.
        logits,values,closeness=model(state.flatten(0,1),target.flatten(0,1),valid.flatten(0,1))
        z=(logits.log_softmax(-1).view(b,w,TYPES)+score[:,:,None]).flatten(1)
        quality=closeness.reshape(b,w*TYPES)
        exact=quality==1.
        # Evaluate all legal one-step extensions on support for both guide and baselines.
        all_hits=exact.any(1)
        decision=torch.where(all_hits[:,None],z.masked_fill(~exact,-1e20),quality+z*1e-7)
        choice=decision.argmax(1)
        qual=quality[rows,choice]
        take=(qual>best)&~solved
        selected=path[rows,choice//TYPES].clone()
        selected[:,i]=choice%TYPES
        picked=torch.where(take[:,None],selected,picked)
        best=torch.where(take,qual,best)
        matched_at=torch.where(all_hits&~solved,i+1,matched_at)
        solved|=all_hits
        if i+1==depth:break
        score,idx=torch.topk(z,width,dim=1,sorted=True)
        src=idx//TYPES;action=idx%TYPES
        top=rows[:,None]
        state=state[top,src];valid=valid[top,src];path=path[top,src]
        path[:,:,i]=action
        aa,cc=index[action][:,:,:2].unbind(2)
        rr=torch.arange(width,device=device)[None]
        state[top,rr,aa]=values.reshape(b,w*TYPES,n)[top,idx]
        valid[top,rr,cc]=False
    return picked,matched_at,best

def decode(path):
    M=list(range(SIZE));last=None
    for t in path:
        if t<0:break
        a,b,f=ACTIONS[int(t)]
        assert M[a] is not None and M[b] is not None
        last=(f,M[a],M[b]) if f<3 else (2,M[b],M[a])
        M[a]=last;M[b]=None
    assert last is not None
    return last
def interp(expr,x):
    if isinstance(expr,int):return x[expr]
    t,l,r=expr
    u=interp(l,x);v=interp(r,x)
    if t==0:return u+v
    if t==1:return u*v
    return (u-v).clip(min=0)
def score_batch(model,x,y,width=4,depth=5,device='cuda',cells=4800):
    b=max(1,min(len(x),cells//(width*x.shape[2])))
    parts=[]
    for i in range(0,len(x),b):
        data=[torch.as_tensor(a[i:i+b],device=device)for a in (x,y)]
        parts.append([v.cpu().numpy()for v in search(model,*data,width,depth)])
    return [np.concatenate(v,0)for v in zip(*parts)]
def stats(probe,actions,exact_at,obs,offset):
    case,pos,x,y=probe
    acc=[];hits=[];scores=[]
    for i,path in enumerate(actions):
        expr=decode(path);pred=interp(expr,x[i])
        assert np.array_equal(pred[:obs],y[i,:obs])==bool(exact_at[i])
        hit=pred[offset:]==y[i,offset:]
        hits.append(int(hit.sum()));acc.append(hit.all())
        scores.append(np.abs(pred[offset:]-y[i,offset:]).mean())
    return np.array(acc),np.array(hits),np.array(scores)
def test():
    seed_all(1193)
    z=evaluation(28107,2,4)
    c,_,x,y=z
    for g in ('correlation','profile'):
        m=Guide(g)
        for device in ['cpu','cuda']:
            t=time.time();m.to(device).eval()
            acts,hits,q=score_batch(m,x[:,:,:16],y[:,:16],4,5,device)
            acc,n,d=stats(z,acts,hits,16,64)
            print(g,device,len(c),acc.mean(),(hits>0).mean(),round(time.time()-t,2))
    print(torch.cuda.max_memory_allocated())
if __name__=='__main__':
    with job('search-test'):test()
