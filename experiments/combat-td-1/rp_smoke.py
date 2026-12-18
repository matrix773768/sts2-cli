"""Test real W encoder rows, masked T fields, hidden changes and one isolated training step."""
from dataset import *
from temporal import materialize
from library import digest
from targets import returns,tests
from rp_train import setup,cold
from audit_c import PublicRows
import torch
sys.path.insert(0,str(REPO/'engine/TemporalValueV2'))
from temporal_scoring import public_payload
from condition_features import condition_key
def examples(v):
    picked=set()
    for i,f in enumerate(v.fights):
        if not f['n'] or v.label('split',f['split'])=='retired-dev':continue
        k=(int(f['act']),int(f['enc']),int(f['policy']))
        if k not in picked:
            picked.add(k);yield int(f['off'])+int(f['n'])-1
def inspect(v):
    counts=Counter()
    for r in examples(v):
        cache=PublicRows()
        b,deck=v.public(r)
        p=v.points[r];f=v.fights[p['battle']];act=int(f['act'])
        hist=v.history(r)
        assert hist[-1][0]==b and len(hist)==r-f['off']+2
        assert digest([b,deck])==p['obs'].tobytes().hex()
        rows=cache.encode(b,[cache.card(c) for c in deck],orjson.dumps(deck))
        live=np.asarray(cache.table,dtype=np.float32)[rows]
        a=p['ptr'];end=a+p['len']
        assert np.array_equal(live,v.table[v.indices[a:end]])
        assert b==public_payload(b)
        t=materialize(hist,act)
        # Change latent draws while respecting pinned cards. Only the public bag histogram is supplied.
        latent=[i for i,(c,n) in enumerate(b['bag']) for _ in range(n)]
        if latent!=latent[::-1]:counts['reordered']+=1
        for h in (latent,latent[::-1]):
            bag=Counter(h)
            obs=dict(b,bag=[[c,bag[i]] for i,(c,_) in enumerate(b['bag'])],
                     hidden_draw=h,rng_key=999,seed=1,final=0,policy='bad',
                     enemies=[dict(e,hidden_move='impossible',ai_rng=-4) for e in b['enemies']])
            pure=public_payload(obs)
            assert pure==b and materialize(hist[:-1]+[(pure,hist[-1][1])],act)==t
            assert [condition_key(e) for e in pure['enemies']]==[condition_key(e) for e in b['enemies']]
            assert np.array_equal(rows,cache.encode(pure,[cache.card(c) for c in deck],orjson.dumps(deck)))
        for e,x in zip(b['enemies'],t['enemies'],strict=True):
            assert (e['attack'] is None or e['attack']==[x['preview'],x['hits']])
            assert all(m is None for m in x['future']) and x['base'] is None
            assert not x['mask']['trigger'] and x['shown']==e['visible_intents']
        counts[f'act{act}']+=1
        counts['pinned']+=int(bool(b['top'] or b['bottom']))
    assert counts['act2'] and counts['act3'] and counts['reordered']
    return counts
def step(path,device='cuda'):
    tests();module=setup()
    v=Dataset(path,True)
    checks=inspect(v)
    rng=np.random.default_rng(22122001);model=cold(module,read(POLICY)['b40']).to(device)
    ids=np.r_[tuple(v.draw(rng,80,2,k,td=True) for k in TIERS)]
    args,truth=v.torch_batch(ids,device)
    p=v.points[ids]
    assert np.array_equal((p['h']-p['y']),truth.cpu().numpy())
    for i in np.unique(p['battle']):
        x=v.points[v.chain(i)]
        to=np.r_[np.arange(1,len(x)),-1]
        assert np.array_equal(returns(x['h'],x['y'],to,np.zeros(len(x)),1),x['h']-x['y'])
    opt=torch.optim.AdamW(model.parameters(),lr=.00035,weight_decay=.01)
    model.train()
    loss=(model(*args)-truth).square().mean()/64
    assert torch.isfinite(loss)
    loss.backward()
    grad=torch.nn.utils.clip_grad_norm_(model.parameters(),10,error_if_nonfinite=True)
    opt.step()
    assert all(torch.isfinite(t).all() for t in model.parameters())
    return dict(catalog=pin(path),tests=checks,batch=len(ids),loss=loss.item(),grad=grad.item(),lambda1=True,
                device=str(device),identity='W40 ephemeral, 1 step, no published weights',at=now().isoformat())
if __name__=='__main__':
    tag=sys.argv[1];r=step(VIEW/(tag+'.json'));print(r,flush=True)
    put(X/'accept'/f'smoke-{tag}-{time.time_ns()}.json',r)
