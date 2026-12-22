"""Batched proof search. A final prediction is always an explicit read-once expression."""
from inverse_net import *
from numeric_search import interp
@torch.inference_mode()
def solve_intervals(model,x,y,width=4):
    b,_,n=x.shape
    assert width<=256
    dev=x.device
    goal=y[:,None]
    lo=goal;hi=goal
    parent=torch.zeros((b,1),device=dev)
    used=torch.zeros((b,1),device=dev,dtype=torch.long)
    trail=torch.full((b,1,6),-1,device=dev,dtype=torch.long)
    result=trail[:,0].clone()
    best=torch.full((b,),-1.e10,device=dev)
    hits=torch.zeros((b,5),device=dev,dtype=torch.long)
    choices=hits.clone()
    row=torch.arange(b,device=dev)
    sel=row[:,None]
    A=len(ATOMS)
    for step in range(5):
        w=used.shape[1]
        ctx=x[:,None].expand(-1,w,-1,-1).flatten(0,1)
        base=lo.flatten(0,1);cap=hi.flatten(0,1)
        if step<4:
            logits,v,free,l,h,ok=model.rank(ctx,base,cap,used.flatten())
        else:
            v=model.atoms(ctx)
            free=used.flatten()[:,None].bitwise_and(model.bits)==0
        length=model.nb[used.flatten()][:,None]+model.cost
        feasible=free & (length<=6) & (parent.flatten()[:,None]>-1.e5)
        exact=(v>=base[:,None])&(v<=cap[:,None])
        match=exact.all(2)&feasible
        hits[:,step]=match.view(b,-1).sum(1)
        # Always prefer a complete fit, then fewest leaves, then cumulative prior.
        # If no solution, maximize empirical coverage over the current constraint.
        quality=torch.where(match,100.-length.float(),exact.float().mean(2))+(parent.flatten()[:,None].clamp(-100,0)*1e-5)
        quality=quality.masked_fill(~feasible,-1.e9).view(b,-1)
        score,j=quality.max(1)
        taken=trail[row,j//A].clone();taken[:,step]=FAN+j%A
        result=torch.where((score>best)[:,None],taken,result)
        best=score.maximum(best)
        if step==4:break
        legal=ok&(parent.flatten()[:,None]>-1.e5)
        choices[:,step]=legal.reshape(b,-1).sum(1)
        prob=logits.log_softmax(-1)+parent.flatten()[:,None]
        prob=prob.masked_fill(~legal,-1.e7).reshape(b,-1)
        parent,choice=prob.topk(width,1)
        src=choice//FAN;token=choice%FAN
        used=used[sel,src]|model.bits[token//4]
        trail=trail[sel,src];trail[:,:,step]=token
        lo=l.reshape(b,-1,n)[sel,choice];hi=h.reshape(b,-1,n)[sel,choice]
        # Dead rows will never be scored or extended, clamp for stable inference.
        lo=lo.masked_fill((parent<-1e5)[:,:,None],0)
        hi=hi.masked_fill((parent<-1e5)[:,:,None],0)
    return result,hits,choices,best
def peel_batch(model,x,y,width=4,device='cuda',memory=1500):
    b=max(1,min(len(x),memory//(width*x.shape[2])))
    parts=[]
    for i in range(0,len(x),b):
        a,b0=(torch.as_tensor(e[i:i+b],device=device) for e in (x,y))
        parts.append([v.cpu().numpy()for v in solve_intervals(model,a,b0,width)])
    return [np.concatenate(v,0)for v in zip(*parts)]
def peel_score(data,out,n,offset=64):
    c,pos,x,y=data
    path,hits,choices,best=out
    prog=[assemble(k)for k in path]
    values=np.stack([interp(w,v)for w,v in zip(prog,x)])
    exact=(values[:,:n]==y[:,:n]).all(1)
    assert np.array_equal(exact,(hits>0).any(1))and np.array_equal(exact,best>80.)
    right=values[:,offset:]==y[:,offset:]
    length=np.array([count(w)for w in prog])
    assert (length<=6).all()
    return dict(actions=path,hits=hits,choices=choices,support=exact,query_ok=right.all(1),num=right.sum(1),length=length,mae=np.abs(values[:,offset:]-y[:,offset:]).mean(1))
def test():
    seed_all(1828)
    data=evaluation(84032,2,4)
    c,p,x,y=data
    for k,d in [('learn','cpu'),('fixed','cpu'),('cohere','cuda'),('learn','cuda')]:
        model=Peel(k).eval().to(d)
        ans=peel_batch(model,x[:,:,:16],y[:,:16],4,d)
        result=peel_score(data,ans,16)
        print(k,d,len(c),sum(result['query_ok']),sum(result['support']))
    # Every generative parse can be peeled with the correct constraints.
    for i,(k,reg,idx,rep)in enumerate(c):
        e=dataforms(forms(k)[idx]);inp=all_atoms(x[i:i+1])[0]
        for tr in traces(e):
            l=y[i];h=l;visible=0
            for t in tr:
                q=relabel(t,p[i])
                a=q//4 if q<FAN else q-FAN
                assert not (BIT[a]&visible)
                visible|=BIT[a]
                if q<FAN:l,h=inverse(l,h,inp[a],q%4)
                else:assert ((l<=inp[a])&(h>=inp[a])).all()
    print('inverse test passed')
if __name__=='__main__':
    with job('inverse-search-test'):test()
