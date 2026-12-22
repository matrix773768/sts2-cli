"""Instrument the identical inverse search with a support-only menu of possible responses."""
from inverse_net import *
from numeric_search import interp
@torch.inference_mode()
def with_menu(model,x,y,width=4,cap_keep=12):
    bags=[];relevance=[]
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
        # Alternatives never affect the order or validity of the beam.
        merit=quality
        scores,rank=merit.topk(cap_keep,1)
        candidate=trail[sel,rank//A].clone();candidate[:,:,step]=FAN+rank%A
        candidate=torch.where((scores>-1.e8)[:,:,None],candidate,result[:,None])
        bags.append(candidate);relevance.append(scores)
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
    return result,hits,choices,best,torch.cat(bags,1),torch.cat(relevance,1)
def gather(model,x,y,width=4,device='cpu'):
    b=max(1,min(len(x),1300//(width*x.shape[2])))
    parts=[]
    for i in range(0,len(x),b):
        a,b0=(torch.as_tensor(e[i:i+b],device=device)for e in (x,y))
        parts.append([v.cpu().numpy()for v in with_menu(model,a,b0,width)])
    return [np.concatenate(v,0)for v in zip(*parts)]
def multiple(scripts,x):
    # Evaluate complete formulas on unlabelled inputs. Validity of each program checked separately.
    result=[]
    for i in range(0,len(x),16):
        v=all_atoms(x[i:i+16])
        code=scripts[i:i+16].copy()
        ids=np.arange(len(v))[:,None]
        out=np.zeros((*code.shape[:2],x.shape[2]),np.int32)
        for h in range(5,-1,-1):
            t=code[:,:,h]
            atom=np.where(t>=FAN,t-FAN,t.clip(min=0)//4)
            a=v[ids,atom]
            op=t[:,:,None]%4
            w=np.where(op==0,a+out,np.where(op==1,a*out,np.where(op==2,(a-out).clip(min=0),(out-a).clip(min=0))))
            out=np.where(t[:,:,None]<0,out,np.where(t[:,:,None]>=FAN,a,w))
        result.append(out)
    return np.concatenate(result,axis=0)
def pilot():
    import inverse_fit as bw
    seed_all(77087)
    model=bw.load('learn',40133,32768,'cpu')
    data=evaluation(476165,4,6)
    cases,pos,x,y=data
    t=time.perf_counter()
    signals=gather(model,x[:,:,:16],y[:,:16],4)
    dt=time.perf_counter()-t
    obs=bw.peel_batch(model,x[:,:,:16],y[:,:16],4,'cpu',1300)
    assert all(np.array_equal(a,b)for a,b in zip(obs,signals))
    actions,hit,masks,scores,bags,merit=signals
    z=multiple(bags,x)
    for i in range(len(cases)):
        for j in range(len(bags[i])):
            assert np.array_equal(z[i,j],interp(assemble(bags[i,j]),x[i]))
            if merit[i,j]>-1e8:assert np.array_equal(z[i,j,:16],y[i,:16])==(merit[i,j]>80)
    cert=dict(seed=476165,instances=len(cases),rate=len(cases)/dt,seconds=dt,checked=z.size,original=fh('inverse_search.py'),tool=fh('peel_menu.py'))
    print(put('peel-menu-check.json',cert),cert)
if __name__=='__main__':
    with job('peel-menu-check'):pilot()
