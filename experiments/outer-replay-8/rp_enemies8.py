"""Enemy composition and CPU accounting from the verified main-fit rows only."""
from domain8 import *
from rp_register7 import fast
from metrics7 import write_csv,groups
from collections import Counter
import math
OUT=HERE/'results'
def enemy_rows(corpus,idx):
    raw=[(n,h) for b in corpus['data']['train'] for n,h in zip(b['N'],b['H'],strict=True)]
    assert len(raw)==len(idx)
    denom=sum(t['H']**2 for t in idx)
    all_uses=sum(t['uses'] for t in idx)
    for (e,),g in sorted(groups(idx,['enemy']).items()):
        v=[raw[t['row']] for t in g]
        assert all(n['key']==h['key']==r['key'] for r,(n,h) in zip(g,v))
        yield dict(enemy=e,region=g[0]['region'],n=len(v),worlds=len(set(t['seed'] for t in g)),
            states=len(set(t['state'] for t in g)),models_share=len(v)/len(raw),
            update_share=sum(t['uses'] for t in g)/all_uses,
            deaths_H=sum(1-h['won'] for n,h in v),deaths_N=sum(1-n['won'] for n,h in v),
            mean_H=sum(h['net'] for n,h in v)/len(v),mean_N=sum(n['net'] for n,h in v)/len(v),
            q_share=sum(t['H']**2 for t in g)/denom,
            play_H=sum(h['play'] for n,h in v),proof_H=sum(h['verify'] for n,h in v),
            prior_play_N=sum(n['play'] for n,h in v),prior_proof_N=sum(n['verify'] for n,h in v))
if __name__=='__main__':
    values=list(enemy_rows(fast(OUT/'corpus.json.gz'),fast(OUT/'index.json.gz')))
    assert math.isclose(sum(v['q_share'] for v in values),1.)
    assert len(values)==24
    write_csv(OUT/'training_enemies.csv',values)
    print(len(values),sum(v['deaths_H'] for v in values))
