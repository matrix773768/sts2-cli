"""V7 controls for retrodiction. Check original lock, current scores, and the two decision rules."""
from base13 import *
def run(n):
    z=read(verified(n,'held.json.gz'))['lock']['prediction']
    for j,seed in enumerate(INITS):
        assert z['fingerprints'][str(seed)]==sha(res(9)/f'weights-{seed}.npz')
        assert z['nets'][str(seed)]['V7']==read(OUT/'scoring.json')['models']['V7'][j]
    lookup={(r['id'],e):(i,k) for i,r in enumerate(read(OUT/f'inputs{n}.json.gz')) for k,e in enumerate(r['enemies'])}
    a=load(OUT/f'scores{n}.npz')['prediction']
    diff=Counter();mx=0
    for r in z['results']:
        if r['arm']!='V7' or not r['id'].endswith('d3'):continue
        i,k=lookup[r['id'],r['enemy']]
        q=a[i,k,0,INITS.index(int(r['run']))]
        # RP10 also appended 256 depth-four entries for two sources.
        assert len(r['values']) in (84,340)
        ref=np.array(r['values'][:84])
        mx=max(mx,np.abs(q-ref).max())
        x=choose(q);y=choose(ref)
        for mode,d in [('G','D1'),('X','D3')]:
            assert y[mode]==index(r['picks']['3'][d]['path'])
        for mode in x:diff[mode]+=int(x[mode]!=y[mode])
        diff['comparisons']+=1
    assert diff['comparisons']==3*len(lookup) and mx<.001
    return dict(panel=n,model='V7',max_abs=mx,**diff)
if __name__=='__main__':
    records=[run(n) for n in [10,11]]
    table('compatibility.csv',records)
    print(records)
