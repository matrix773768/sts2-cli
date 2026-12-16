"""Protocol boundary tests, feature isolation, two moments, mask and cache. No labels from held worlds."""
from rp_train8 import *
from rp_pilot8 import contrast
from metrics8 import direction
from risk8 import losses,public8
def check_units():
    setup()
    rules=fast(TEST)['rules']
    nets,source=models(rules,'cpu')
    reg=atlas8()
    subjects=prior(SEVENTH/'engineering/sources.json.gz')
    values={}
    for region,(_,u,_) in subjects.items():
        s=assemble(u,[0])
        original=sig(s)
        state=public8(s,'H')
        assert state['hp']==state['cap']==999 and state['ascension']==10
        n=public8(s,'N')
        assert n['hp']==n['cap']==s['max']
        assert state==public8(dict(s,deck=s['deck'][::-1],hp=1,max=36,instances=[],history=2,seed=123),'H')
        assert n==public8(dict(s,hp=1),'N') and sig(s)==original
        for name,net in nets.items():
            high=name in HIGH_ARMS
            pack=Batch8([(state if high else n,e) for e in ALL[region]],reg,'cpu',high)
            assert pack.encoded==1 and len(pack.items)==6
            with torch.inference_mode():
                ix=torch.arange(6)
                raw=net(*pack.get(ix))
                cached=pack.many(net,ix)
                assert torch.allclose(raw,cached,atol=2e-5,rtol=1e-5)
                v=estimate(name,cached,pack.h,40.)
                assert torch.isfinite(v).all() and (v[:,1]>=0).all()
                values[name+region]=float((raw-cached).abs().max())
    for x in (-11,0,37,999):
        m,q,v=moment(torch.tensor([[x/100.,.5]]))
        assert abs(float(m*100)-x)<1e-4 and float(v)>0 and abs(float(q-m*m-v))<1e-5
    example=dict(a=0,k=0,key='1',actor=2,won=1,start=80,z=None,end=82,net=-2)
    a=targets(example,dict(example,start=999,end=0,won=0,net=999))
    assert a==[0,80,82,0.,0,999]
    y=torch.tensor([a],dtype=torch.float32)
    raw=torch.tensor([[0.,-.1,-1.,1.]])
    loss=losses(raw,y[:,:5])[0]
    y[:,3]=1
    assert losses(raw,y[:,:5])[0]==loss
    assert contrast([1]*4,list(range(4)))['top']==0 and direction([1]*4,[1,2,3,4])==.5
    assert contrast([0,1,2,3],[0,1,2,3])['top']==1.5
    # For N2, change the high label only. For H, change the N end point only.
    for a in ('N2','V999'):
        example=torch.tensor([[0.,80.,72.,0.,0.,0.]])
        value=objective(a,raw[:,:2],example,64.,.01)
        example[:,5 if a=='N2' else 2]=97.
        assert value==objective(a,raw[:,:2],example,64.,.01)
    print(put5(DES/'units-plus.json',dict(encoder=source,cache=values,negative=True,mask=True,extremes=True)))
if __name__=='__main__':check_units()
