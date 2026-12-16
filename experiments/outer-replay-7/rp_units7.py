"""Small overfit and typed unit tests. No dev or confirm partition access."""
from rp_train7 import *
from time import perf_counter

def boundary_tests():
    # Mixed: h=40, p=1/4, surviving loss is -4 or 12. mu=13, variance=291.
    t=torch.tensor([[math.log(1/3),.2,math.log(math.expm1(.16)),0.],
        [100.,.6,-5.,0.],[-100.,-.1,-90.,0.]],dtype=torch.float64)
    x=units(t,torch.tensor([40.,29.,10.],dtype=torch.float64))
    np.testing.assert_allclose(x[:,1].numpy(),[13.,29.,-2.],atol=1e-8)
    np.testing.assert_allclose(x[:,2].square().numpy(),[291.,0.,0.],atol=1e-8)
    np.testing.assert_allclose(x[0,4:].numpy(),[4.,80.],atol=1e-8)
    fixtures=[
        [[1,32,0,.25,1],[1,1,0,0,0]],
        [[0,8,14,1,1],[0,30,22,1,1]],
        [[0,1,39,1,1],[1,6,0,0,0]]]
    for i,f in enumerate(fixtures):
        pred=torch.zeros(2,4,requires_grad=True)
        target=torch.tensor(f,dtype=torch.float32)
        total,pieces=losses(pred,target,True)
        total.backward()
        assert torch.isfinite(pred.grad).all()
        if i==0:
            assert torch.all(pred.grad[:,1:3]==0) and pred.grad[1,3]==0 and pred.grad[0,3]!=0
        if i==1: assert pred.grad[0,1]>0 and pred.grad[1,1]<0
        if i==2: assert pred.grad[0,1]>0 and torch.all(pred.grad[1,1:]==0)
    assert progress('TEST_SUBJECT_BOSS',[['TestSubject',111,111]],[['TestSubject',212,212]],False)['stage']==1
    assert abs(progress('TEST_SUBJECT_BOSS',[['TestSubject',111,111]],[['TestSubject',300,313]],False)['z']-336/636)<1.e-8
    return x.tolist()

def checks(net,s,atlas,device):
    net.eval()
    names=list(atlas)
    x=Batch7([(s,e) for e in names],atlas,device)
    assert x.encoded==1
    single=predict(net,x,1)
    many=predict(net,x)
    with torch.inference_mode():
        assert np.allclose(single,many,rtol=1.e-4,atol=5.e-5)
        values=units(x.many(net,list(range(len(names)))),x.h).cpu().numpy()
        assert np.allclose(single,values,rtol=1.e-4,atol=5.e-5)
        changes=[dict(s,hp=1 if s['hp']!=1 else s['cap']),dict(s,fairy=[[0,'FairyInABottle']]*2),
                 dict(s,relics=s['relics']+[['LizardTail',1,False]])]
        b=Batch7([(c,names[0]) for c in [s]+changes],atlas,device)
        assert b.encoded==4
        joint=predict(net,b)
        for i,c in enumerate([s]+changes):
            r=predict(net,Batch7([(c,names[0])],atlas,device))
            np.testing.assert_allclose(r[0],joint[i],rtol=1e-4,atol=1e-4)
    return dict(batch=float(np.max(abs(single-many))),cached=float(np.max(abs(single-values))))

def smoke():
    gate(300000000)
    device=setup()
    tests=boundary_tests()
    a=atlas()
    tr,ix,y,g,ref=training(['base'],device,True)
    assert len(tr)>4
    init,mapping=check_transfer()
    nets=init_models(device,init)
    eq={k:checks(n,tr[0][0],a,device) for k,n in nets.items()}
    u=next(list_problems(['train']))
    s=u['start']
    secret=deepcopy(s)
    secret.update(instances=['private'],seed=7,boss='future',floor=-7,path='x',rng=8,
                  future_rewards=['future'],rank=4,wins=781,deck=s['deck'][::-1])
    assert inputs(s,'full')==inputs(secret,'full')
    net=nets['progress']
    test=Evaluator(net,a,device)
    assert test.evaluate(s,{},list(a))==test.evaluate(secret,{},list(a))
    # Memorize independent feature rows, without inconsistent duplicate outcomes.
    idx=list(dict.fromkeys(ix.cpu().numpy().tolist()))[:20]
    first=[ix.cpu().tolist().index(i) for i in idx]
    x=Batch7(tr,a,device)
    opt=torch.optim.AdamW(net.parameters(),lr=.001)
    features=x.get(idx)
    target=y[first]
    def loss():
        return losses(net(*features),target)[0]
    net.train()
    first=float(loss().detach())
    start=perf_counter()
    for i in range(192):
        opt.zero_grad(set_to_none=True)
        loss().backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),2.)
        opt.step()
    final=float(loss().detach())
    assert final<first*.35,(first,final)
    print('overfit',len(idx),first,final,device,perf_counter()-start,flush=True)
    print(put5(DES/'smoke.json',dict(device=device,eq=eq,tests=tests,mapping=mapping,
        overfit=[first,final],steps=192,public='state allowlist and hidden replacements',group=sorted(g))))
if __name__=='__main__':
    smoke()
