"""Freeze both seeds before admitting a new confirmation donor or review case."""
from co import *
from rp_arena_co import variants
def main():
    safe()
    a=plan()
    for k,h in a['sources'].items():assert sha(D1/k)==h,k
    for v in a['pins']:open_pin(v)
    folder=Z/'train'
    fit,redo=[read(folder/name) for name in ('fit.json','frozen.json')]
    assert fit['models']==redo['models'] and not fit['repeat'] and redo['repeat']
    assert fit['steps']==redo['steps']==a['steps'] and fit['admission']==redo['admission']==pin(folder/'admitted.json.gz')
    assert load(redo['admission'])['n']==a['n']
    for seed,p in zip(a['training_seed'],fit['models'],strict=True):
        m=load(p);assert m['seed']==seed and m['steps']==a['steps'] and m['W']==WEIGHT['hash']
        assert m['hash']==sig([m['actor'],m['head']]) and len(m['trace'])==a['steps']
        for ref,stamp in m['chain']:open_pin(ref)
    assert not any((Z/k).exists() for k in ('confirm','whole','cases'))
    print(put(Z/'final.json',dict(time=now().isoformat(),training=pin(folder/'frozen.json'),fit=pin(folder/'fit.json'),
        recipe=pin(Z/'lock.json'),arms=variants('confirm'),binary=read(Z/'build.json')['binary'],
        first=TRAIN[0],rosters={k:sig(v) for k,v in ids().items()})))
if __name__=='__main__':main()
