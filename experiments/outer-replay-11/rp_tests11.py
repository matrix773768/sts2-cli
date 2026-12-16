"""Reference comparisons and corruption tests using only older development worlds."""
from readout11 import *
import rp11_reference as reference
import rules11
from copy import deepcopy

def validate(d,report,worlds):
    seeds=[w['seed'] for w in worlds if w['shared']]
    assert list(map(str,seeds))==report['world']
    assert list(map(list,map(rules11.lottery,seeds)))==[list(v) for v in report['designs']]
    rows={(t['scope'],t['method']+'-'+t['control']):t for t in d['paired']}
    detail=defaultdict(list)
    for t in d['worlds']:detail[t['scope'],t['method']+'-'+t['control']].append(t)
    checked=0
    for scope in ('separate','elite','boss','shared'):
        for name,w in report[scope].items():
            t=rows[scope,name]
            z=detail[scope,name]
            assert [q['seed'] for q in z]==seeds
            ours=[t[k] for k in ('delta','death_pp','lo','hi','AtoB','BtoA','add','res','disc','disc_add','disc_res')]
            exp=[w['gain_hp'],w['death_pp'],*w['ci95'],*w['directions'],*w['validation_add_residual'],
                 *w['discovery_total_add_residual']]
            np.testing.assert_allclose(ours,exp,rtol=0,atol=1.e-8)
            np.testing.assert_allclose([q['delta'] for q in z],w['by_world'],rtol=0,atol=1.e-8)
            checked+=1
    return checked

def exercises():
    rules11.test()
    pilot=setup('pilot')
    source=observe('PN')
    raw=arrays(source)
    assert len(raw)==8
    # Synthetic second four keys and fold, exclusively for code testing.
    rng=np.random.default_rng(110010)
    folds=[{k:np.concatenate([v,v[::-1]])[rng.permutation(8)] for k,v in raw.items()} for _ in range(2)]
    for v in folds[1].values():v[:]=v[:,::-1]
    data=deepcopy(pilot)
    pred=data['lock']['prediction']
    pred['methods']=rules11.fixed(pred)
    pred['extra']=dict(results=[dict(r,arm={'V7':'Abs','M999-N':'AbsQ'}[r['arm']],
        choices=model_options(r['values'][20:])) for r in pred['results'] if r['arm'] in ('V7','M999-N')])
    locks=[discover(m,pred['allocation']) for m in folds]
    worlds,_=prepare(data,folds,locks)
    ev=evaluate(worlds)
    d=stats(ev)
    checked=validate(d,reference.panel(npz_data(worlds)),worlds)
    assert checked==4*len(reference.contrasts)
    # Blinding: replacing B changes B choices and A->B payoff, leaves A choices intact.
    other={k:np.zeros_like(v) for k,v in folds[1].items()}
    altered=[discover(folds[0],pred['allocation']),discover(other,pred['allocation'])]
    assert locks[0]==altered[0] and locks[1]!=altered[1]
    new,_=prepare(data,[folds[0],other],altered)
    changed=evaluate(new)
    for w,r in ev['shared'].items():
        assert r['M8'][0,0]!=changed['shared'][w]['M8'][0,0]==0
    # One missing enemy eliminates its world in the primary but not all available queries.
    broken=dict(folds[1])
    k=next(iter(broken))
    del broken[k]
    remaining,cov=prepare(data,[folds[0],broken],locks)
    assert sum(v['eligible'] for v in cov)==7 and len(npz_data(remaining)['world'])==3
    bad=deepcopy(source);bad['blocks'][0]['shards'].pop()
    try:arrays(bad)
    except AssertionError:pass
    else:raise AssertionError('unproved path admitted')
    bad['blocks'][0]['audit']['ok']=False
    assert len(arrays(bad))==7
    # A prefix-only quarantine can never affect a leaf table.
    x=np.zeros((8,64));q=np.ones((8,20));q[:,2:4]=2;q[:,4]=0
    g=greedy(x,q)
    assert g['index']==[0] and g['split'][0]==.125 and g['split'][16]==.03125
    assert len(set(t['method'] for t in d['methods']))>20
    from stats11 import regression
    t=regression([1,1,2,2],[11,16,20,25],[0,2,1,3])
    assert t['slope']==2
    assert regression([1,1],[10,10],[0,2])['invalid']==10000
    assert regression([1,1],[10,15],[0,2],[3,4])['slope'] is None
    return dict(checked=checked,designs=1180,pilot=4,missing_world=True,permutation=True,greedy_ties=True,
                status='synthetic labels for tests only')
if __name__=='__main__':
    gc.disable()
    gate(100000000,False)
    v=exercises()
    put('checks.json',v)
    print(v,flush=True)
