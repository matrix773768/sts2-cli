"""Bounded continuation with pre-clip diagnostic batches from the true trajectory."""
from back121 import *
def check():
    cfg=read(W/'training.json')
    for k,h in cfg['code'].items():assert digest(E/(k+'.py'))==h,k
    for k,h in cfg['sources'].items():assert digest(W/k)==h,k
    assert cfg['steps']==STEPS and cfg['lr']==LR
    return cfg
def loadmodel(arm,seed=120,step=STEPS):
    m=parent(seed,arm not in ('C','F'))
    if arm!='F':
        m.load_state_dict(torch.load(BASE/f'models/{arm}{seed}/{step}.pt',map_location='cpu',weights_only=True))
    return m.eval()
def train(arm,seed,data):
    start=guard();cfg=read(W/'training.json')
    path=BASE/f'models/{arm}{seed}'
    assert digest(F/f'models/KB_{seed}_full/value.pt')==cfg['parents'][str(seed)]
    t=time.monotonic();m,opt=build(seed,arm);rs=rngs(seed)
    init=[x.detach().clone()for x in m.parameters()]
    snaps={};steps=[];diag=[];testcost=0.
    for j in range(STEPS+1):
        if j and arm=='M' and seed==120 and len(diag)<2:
            tick=time.monotonic()
            solo=execute(m,opt,data,seed,j,'joint',rs,'only')
            peak=float(np.max(np.abs(solo['g']*solo['w'])))
            save(BASE/f'back/check_{j}.gz',dict(step=j,peak=peak,terms=solo['partial'],request=solo['req']))
            if peak>1.01e-5:
                diag.append(j)
                after=diagnostic(m,opt,data,seed,j,'joint',rs)

            testcost+=time.monotonic()-tick
        if j:
            step=update(m,opt,data,seed,j,rs)
            assert (step['p4']is None)==(arm=='N')
            steps.append(step)
            if j in diag:assert after==tensor_digest(m.parameters())
        if j in (0,1,60,120,240):
            guard()
            p=path/f'{j}.pt';put(p,state(m))
            snaps[j]=dict(hash=digest(p),parameters=tensor_digest(m.parameters()),delta={
                 k:float((a.detach()-b).norm()) for (k,a),b in zip(m.named_parameters(),init)})
    assert arm!='M'or seed!=120 or len(diag)==2
    wall=time.monotonic()-t
    cold=loadmodel(arm,seed)
    assert tensor_digest(cold.parameters())==tensor_digest(m.parameters())
    save(path/'train.gz',dict(arm=arm,seed=seed,start=start,end=guard(),wall=wall,checks=testcost,diagnostics=diag,
        snapshots=snaps,steps=steps,lock=digest(W/'training.json')))
    print(arm,seed,wall,testcost,diag,steps[-1]['loss'],flush=True)
if __name__=='__main__':
    cfg=check()
    for arm in (sys.argv[1] if len(sys.argv)>1 else 'MNC'):
        data=Sources(arm)
        for seed in ([int(sys.argv[2])]if len(sys.argv)>2 else cfg['seeds']):train(arm,seed,data)
        del data
