"""Throughput probe with the exact optimization kernels, training split only."""
from rp_units7 import *
if __name__=='__main__':
    gate(500000000)
    device=setup()
    print(device,torch.__version__,flush=True)
    a=atlas()
    tr,ix,y,_,_=training(['base'],device,True)
    b=Batch7(tr,a,device)
    nets=init_models(device,check_transfer()[0])
    opts={k:torch.optim.AdamW(v.parameters(),lr=.00035,foreach=True) for k,v in nets.items()}
    for v in nets.values():
        checks(v,tr[0][0],a,device)
    ix=ix[:128]
    y=y[:128]
    sync(device)
    start=perf_counter()
    for j in range(72):
        if j==8:
            sync(device)
            start=perf_counter()
        features=b.get(ix)
        for a,net in nets.items():
            opt=opts[a]
            opt.zero_grad(set_to_none=True)
            t=losses(net(*features),y,a!='plain')[0]
            t.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),2.,foreach=True)
            opt.step()
    sync(device)
    secs=perf_counter()-start
    print(put5(DES/f'speed-{device}.json',dict(seconds=secs,version=str(torch.__version__),
        n=len(ix),timed_steps=64,arms=4,wall_estimate=secs*32)))
    print('seconds',secs,'extrapolate',secs*32)
