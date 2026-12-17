"""Small read-only regression checks, including a deliberately false equivalence."""
from descendants13 import *
from statistics13a import tests
def run():
    tests()
    meta=read(OUT/'inputs11.json.gz')
    legacy=load(verified(11,'panel.npz'))
    row=meta[0]
    y=np.stack([legacy['loss'],legacy['dead']],-1).swapaxes(3,4)
    i=list(map(int,legacy['world'])).index(row['seed'])
    p=load(OUT/'scores11.npz')['prediction'][0]
    s,c,agg,h=inspect_root(row,y[i],p)
    assert sum(h.values())==2016 and np.isfinite(s['paths']['local']).all()
    # Average squared pair contrast is 2*n/(n-1) times centered squared error.
    np.testing.assert_allclose(s['all']['gap_mse'],s['paths']['local']*128/63,atol=1e-10)
    assert np.all(s['all']['rank'][:,-1]==.5)
    for n in (12,10,11):
        if not (OUT/f'observed{n}.npz').is_file():continue
        item=read(OUT/f'inputs{n}.json.gz')
        z=load(OUT/f'observed{n}.npz')
        v=load(OUT/f'scores{n}.npz')['prediction']
        for k,t in enumerate(item):
            ids=np.array(t['endpoints'])
            left,right=np.triu_indices(64,1)
            dup=(ids[left]==ids[right])
            if not np.any(dup):continue
            # Compare identified pairs directly, including classes larger than two.
            x=z['loss'][k].astype(float)
            expected=np.max(abs(x[:,:,left[dup]]-x[:,:,right[dup]]))
            agg=inspect_root(t,np.stack([x,z['dead'][k]],-1),v[k])[2]
            assert agg['max_same_key_loss_spread']==expected
    try:topology(dict(row,endpoints=['same']*64))
    except AssertionError:pass
    else:raise ValueError('false equivalence passed')
    # Exact synthetic alternatives. Zero error, all informative pairs ranked perfectly.
    loss=np.broadcast_to(np.arange(64).reshape(1,1,-1,1),(2,2,64,8))
    guess=np.broadcast_to(np.r_[np.ones(20),np.arange(64)],(2,7,3,84)).copy()
    aux=defaultdict(list)
    p,c,_,_=inspect_root(row,np.stack([loss,np.zeros_like(loss)],-1),guess)
    assert np.all(p['all']['rank']==1) and np.all(c['X']['uniform_hp']==31.5)
    assert np.all(p['all']['gap_mse']==0)
    collect(11,[row],'all',[p],'distance',aux)
    assert len(aux['distance'])==42 and all(r['rank_lo'] is None for r in aux['distance'])
    print('arithmetic, contrast, orientation, ties, false identity, singleton CI passed')
if __name__=='__main__':run()
