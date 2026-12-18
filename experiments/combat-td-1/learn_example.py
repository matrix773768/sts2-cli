"""Reference in-memory W40 optimizer. Run from the checkout with the pinned CUDA interpreter."""
import argparse
from dataset import *
from rp_train import setup,cold,torch
from targets import returns,tests

def exercise(steps=1,policy='P0',device='cuda',all_sources=False):
    if not 1<=steps<=8:raise ValueError('training smoke accepts 1..8 steps')
    release=VIEW/'release.json'
    assert read(RES/'verified.json')['catalog']==pin(release)
    assert read(release)['code']==sha(HERE/'dataset.py')
    assert sha(POLICY)==META['policy']
    tests()
    net=setup()
    torch.manual_seed(SEEDS[0])
    data=Dataset(release,verify=True)
    rng=np.random.default_rng(SEEDS[0])
    model=cold(net,read(POLICY)['b40']).to(device).train()
    opt=torch.optim.AdamW(model.parameters(),lr=.00035,weight_decay=.01)
    sources=None if all_sources else (('fresh',) if policy=='P0' else ('pairtrials',))
    for i in range(steps):
        rr=np.concatenate([data.draw(rng,80,2,k,policy=policy,partition='train',
                                      td=True,sources=sources) for k in TIERS])
        args,y=data.torch_batch(rr,device)
        for battle in np.unique(data.points['battle'][rr]):
            p=data.points[data.chain(battle)]
            n=np.r_[np.arange(1,len(p)),-1]
            assert np.array_equal(returns(p['h'],p['y'],n,np.zeros(len(n)),1),p['h']-p['y'])
        opt.zero_grad(set_to_none=True)
        loss=(model(*args)-y).square().mean()/64
        assert torch.isfinite(loss)
        loss.backward()
        grad=torch.nn.utils.clip_grad_norm_(model.parameters(),10,error_if_nonfinite=True)
        opt.step()
        print(policy,i+1,len(rr),loss.item(),grad.item(),sig(rr.tolist()))
    assert all(torch.isfinite(t).all() for t in model.parameters())

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--steps',type=int,default=1)
    parser.add_argument('--policy',choices=['P0','P1-MC','P1-TD'],default='P0')
    parser.add_argument('--device',choices=['cuda'],default='cuda')
    parser.add_argument('--all-sources',action='store_true',help='include secondary routes within that policy')
    exercise(**vars(parser.parse_args()))
