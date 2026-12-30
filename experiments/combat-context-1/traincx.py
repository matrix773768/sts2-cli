"""Two paired initializations, common design and optimizer. Small CPU models only."""
from envcx import *
import numpy as np
import torch
from torch import nn
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
def fit(tag,job):
    verify()
    data=get('data/train.json')
    assert data['hash']==digest(OUT/'data/train.npz')
    a=np.load(OUT/'data/train.npz')
    X=torch.from_numpy(a['x']);Y=torch.from_numpy(a['y'])
    scopes={'V1':33,'V2':38,'V3':51,'V4':62,'V4D':68}
    if job=='sweep':scopes={'V4D':68,'noaux':68,'V3':51,'nomap':51}
    models=[]
    for seed in [3701,6419]:
        for name,n in scopes.items():
            t=time.perf_counter()
            torch.manual_seed(seed)
            model=nn.Sequential(nn.Linear(68,48),nn.ReLU(),nn.Linear(48,24),nn.ReLU(),nn.Linear(24,2))
            opt=torch.optim.AdamW(model.parameters(),lr=.0035,weight_decay=.02)
            rng=torch.Generator().manual_seed(seed+4)
            x=X.clone();x[:,n:]=0.
            if name=='nomap':
                x[:,38:45]=0.;x[:,46:49]=0.
            delta,skip,rel,w,first,count,rank=Y.T
            if name=='V1':skip=torch.zeros_like(delta)
            state=(delta-skip)/10.;adv=rel/10.
            wa=w*(1.-first)/(count-1.).clamp(min=1)
            ws=w*first
            steps=1250
            for step in range(steps):
                if step in (750,1100):opt.param_groups[0]['lr']*=.35
                idx=torch.randint(len(X),(768,),generator=rng)
                u,h=model(x[idx]).unbind(1)
                loss=nn.functional.smooth_l1_loss
                price=(ws[idx]*loss(u,state[idx],reduction='none',beta=.19)).sum()/ws[idx].sum().clamp(min=.01)
                action=(wa[idx]*loss(h,adv[idx],reduction='none',beta=.38)).sum()/wa[idx].sum().clamp(min=.01)
                objective=price+(.0 if name=='noaux'else .18)*action
                opt.zero_grad(set_to_none=True);objective.backward();opt.step()
            weights=[u.detach().numpy().tolist()for u in model.parameters()]
            meta=dict(name=name,n=n,seed=seed,steps=steps,params=sum(t.numel()for t in model.parameters()),
                      seconds=time.perf_counter()-t,weights=weights)
            info(name,seed,round(meta['seconds'],3))
            models.append(meta)
    info(save('model/'+tag+'.json',dict(at=now(),data=data,torch=str(torch.__version__),models=models)))
if __name__=='__main__':fit(*sys.argv[1:])
