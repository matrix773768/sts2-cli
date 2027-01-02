"""Focused mutation controls on the same adapter and trained parameters, never on game runs."""
from arena13 import *
from cache13 import batches
import copy
from wire13 import perturb
@torch.inference_mode()
def challenge():
    src,a=boot();load_net(['H0','H16'])
    bs=[];neg={};results=Counter()
    for *_,b,y in batches('pilot'):
        if len(b['bag'])>=4 and dl.single(b)[2][-1]>=2 and len(b['enemies'])>=2:
            bs.append(b)
            if len(bs)>=24:break
    assert len(bs)==24
    q=a.engines['H16'];empty=a.engines['H0']
    first=q.prices(bs,None,1);log=q.log[0]
    again=q.prices(bs,None,2)
    assert again==first and q.log[1][4]==0
    q.reset()
    same=q.prices([dict(b,bag=b['bag'][::-1]) for b in bs],None,1)
    assert first==same and log==q.log[0]
    for tag in ['D','y','owner','later_history','real_order','key']:
        altered=dict(bs[0]);altered[tag]=[9]
        try:q.prices([altered],None,1)
        except AssertionError:neg[tag]='unknown field'
        else:raise AssertionError('extra field '+tag)
    old=dl.banks
    def deny(*args):raise AssertionError('sampling during H0')
    try:
        dl.banks=deny
        zero=empty.prices(bs,None,1)
    finally:dl.banks=old
    assert not empty.counts['hands'] and log[3] and empty.log[0][3]is None
    assert max(abs(x-y)for x,y in zip(zero,first))>.0003
    neg['cross_arm']=max(abs(x-y)for x,y in zip(zero,first))
    f=Frame(bs,True);x=f.args(list(range(24)),16,domain=13007);m=q.m
    out=m(x,inspect=True);ctx=m.base(x)
    def reject(k,ref,wrong):
        assert ref.shape==wrong.shape and torch.isfinite(wrong).all()
        diff=(ref-wrong).abs().max().item();assert diff>.0003,k
        neg[k]=diff
    expected=torch.tensor([b['hp']for b in bs])-out['y']
    torch.testing.assert_close(torch.tensor(first),expected,atol=.0003,rtol=2e-5)
    # Valid shapes, incorrect data dependencies. The invariant must flag each.
    h=x['hands'];h2=perturb(h);w=out['weights']
    z=out['z'];r,v=m.branch(ctx,z)
    obs=[]
    hook=m.read.kv.register_forward_pre_hook(lambda layer,args:obs.append(args[0].data_ptr()))
    def rerun(t):return m.read(ctx[3],t)
    rr=rerun(z)
    assert obs.pop()==z.data_ptr() and torch.equal(rr,r)
    aligned=ctx[-1][torch.arange(len(h))[:,None,None],h[:,:,:4]]
    bypass=torch.nn.functional.pad(aligned,(0,8))
    reject('one_card_slots',r,rerun(bypass))
    assert obs.pop()!=z.data_ptr()
    hook.remove()
    reject('branch_summary_in_residual',out['y'],out['y']+h2.float().mean((1,2)))
    reject('mix_branches',z,m.encode(ctx,h,w,True))
    reject('double_weight',out['y'],m.price(ctx,v,w*w))
    reject('read_different_hand',r,m.read(ctx[3],z.roll(1,1)))
    # T1..4 remain while the bespoke duration, attack and trigger rows disappear.
    reject('time_only',r,m(x,mode='off',inspect=True)['r'])
    eq=copy.deepcopy(bs)
    for b in eq:b['powers'].append(['Mayhem',1])
    blocked=Frame(eq,True)
    assert all(reason!='ok'for reason in blocked.reasons)
    p=blocked.args(list(range(24)),16,domain=13007)
    assert not p['hands'].any() and not p['valid'].any()
    u,v=m(p);assert torch.equal(u,v)
    reject('fake_five',p['hands'].float(),h.float())
    fake=x['hands'].clone()
    fake[:,:,0]=0
    nu=m(dict(x,hands=fake),locked=z,inspect=True)
    assert torch.equal(nu['y'],out['y']) and torch.equal(nu['r'],r)
    print(neg,flush=True)
    freeze('challenge',n=len(bs),public=log[1],samples=log[3],before=first,zero=zero,negatives=neg,
           code=code('arena13.py','fault13.py'))
