from model import torch,F,ActionMemory
from deploy import save,OUT

def check():
    torch.manual_seed(60241)
    def error(a,b):return float((a-b).abs().max().detach())
    k,v,q=[torch.randn(shape,dtype=torch.float64,requires_grad=True) for shape in [(13,4,8),(13,4,8),(9,4,8)]]
    linear=torch.einsum("ahk,nhk,nhv->ahv",q,k,v)/13**.5
    matrix=torch.einsum("nhv,nhk->hvk",v,k)/13**.5
    actual=torch.einsum("hvk,ahk->ahv",matrix,q)
    probe=torch.randn_like(actual)
    ga=torch.autograd.grad((linear*probe).sum(),(q,k,v),retain_graph=True)
    gb=torch.autograd.grad((actual*probe).sum(),(q,k,v))
    key=F.normalize(torch.randn_like(q),dim=-1); value=torch.randn_like(q)
    before=torch.einsum("hij,ahj->ahi",matrix,key)
    written=matrix[None]+(value-before)[...,None]*key[:,:,None,:]
    other=q.detach()-key*(q.detach()*key).sum(-1,keepdim=True)
    stats=dict(read=error(actual,linear),grad=[error(a,b) for a,b in zip(ga,gb)],
       overwrite=error(torch.einsum("ahij,ahj->ahi",written,key),value),
       orthogonal=error(torch.einsum("ahij,ahj->ahi",written,other),torch.einsum("hij,ahj->ahi",matrix,other)))
    assert max(stats["grad"]+[stats["read"],stats["overwrite"],stats["orthogonal"]])<1e-11
    tests={}
    torch.manual_seed(23)
    ent=torch.randn(5,64); ent[1]=ent[0]
    cand=torch.randn(7,32);owners=torch.tensor([0,0,0,1,1]);ao=torch.tensor([0,0,0,0,1,1,2])
    src=torch.tensor([0,1,2,-1,3,4,-1]); tgt=torch.tensor([2,2,0,-1,4,3,-1])
    mask=torch.ones(5,dtype=torch.bool)
    for arm in ("R1","R2","R3"):
        net=ActionMemory(arm)
        torch.nn.init.normal_(net.output.weight,std=.1)
        def run(e=ent,c=cand,ow=owners,a=ao,s=src,t=tgt,m=mask):return net(e,c,ow,a,s,t,m,3)
        y=run()
        order=torch.tensor([1,0,2,4,3])
        new=torch.tensor([1,0,2,4,3,5])
        remap=lambda x:torch.where(x<0,-1,new[x])
        entity=error(run(e=ent[order],ow=owners[order],s=remap(src),t=remap(tgt)),y)
        ap=torch.tensor([2,0,1,3,5,4,6])
        action=error(run(c=cand[ap],a=ao[ap],s=src[ap],t=tgt[ap]),y[ap])
        changed=ent.clone();changed[3:]+=100
        batch=error(run(e=changed)[:4],y[:4])
        changed=cand.clone();changed[0]+=1
        private=error(run(c=changed)[1:],y[1:])
        assert y.isfinite().all() and max(entity,action,batch,private)<2e-6
        tests[arm]=dict(entity=entity,action=action,batch=batch,candidate=private,empty=bool(y[-1].isfinite().all()))
        if arm=="R3":
            ro=ActionMemory("R2");ro.load_state_dict({k:v for k,v in net.state_dict().items() if not k.startswith("write.")})
            net.writing=False
            tests[arm]["write_disabled"]=error(run(),ro(ent,cand,owners,ao,src,tgt,mask,3))
            assert tests[arm]["write_disabled"]==0
    save(OUT/"algebra.json",dict(double=stats,ragged=tests))
if __name__=="__main__":check()
