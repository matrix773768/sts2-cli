"""Read-only property checks, performed on the engineering partition before lock."""
from planner_or import *
from route_ref import frontier,test
from itertools import product
def exercise():
    test()
    # ID is deliberately neither in [0,1] nor equal to its slot.
    for a,h in [(1,76),(2,75)]:
        for d in [-1,0,1]:
            p={'act':a,'hp':h+d,'max':100}
            opts=[dict(id=1,projection=dict(hp=99)),dict(id=2,projection=dict(hp=h+d))]
            assert matched(p,opts,[None]*3,0,1)[0]==(1 if d<0 else 2)
            assert matched(p,opts,[None]*4,0,1)[0]==1
            assert matched(dict(p,hp=100),opts,[None]*3,0,1)[0]==1
    assert recover(52,86)==79/86 and recover(86,86)==1
    assert np.all(terminal(2,86)==1) and hp.min()>0
    for x in product([.001,.09,.61,1.],[0,.4,2],[10.,104.,182.],[.8,1.,1.08]):
        idx,mass=split(*x)
        assert np.all(mass>=0) and abs(mass.sum()-1)<1e-10
        for i,arr in enumerate([hp,pot,cash,rate]):
            assert abs(mass@arr[idx]-np.clip(x[i],min(GRID[i]),max(GRID[i])))<1e-8
    graph={0:('Elite',[1,2]),1:('RestSite',[2,3]),2:('Elite',[4]),3:('RestSite',[4]),4:('Boss',[])}
    def paths(i):
        kind,n=graph[i]
        if not n:return [(0,0)]
        return [(e+(kind=='Elite'),c+(kind=='RestSite')) for j in n for e,c in paths(j)]
    assert set(frontier(graph,[0])[0])=={(2,1),(1,2)}
    # Tiny public map with both pre- and post-elite forks, consecutive elites and two camps.
    for b in (1.8,1.,.75):
        xx={}
        for i,(k,ch) in graph.items():
            opts=[]
            for q in range(2 if k=='RestSite' else 1):
                z=.13 if k=='Boss' else .28 if k=='Elite' else .43+q*.05
                opts.append(kernel([[0,1],[1,0]],[[z,.5],[z,.25]]))
            xx[i]=(ch,opts)
        def exact(i,s):
            vals=[]
            for ids,pr in xx[i][1]:
                v=sum(w*(max(exact(j,y) for j in xx[i][0]) if xx[i][0] else [1.,.61][y])
                      for y,w in zip(ids[s],pr[s]))
                vals.append(v*sum(pr[s])**(b-1))
            return max(vals)
        assert np.allclose(solve(xx,[0,1],[1.,.61],b)[0],[[exact(i,s) for s in range(2)] for i in (0,1)])
        zero=kernel([[0]],[[0.]])
        assert solve({1:([],[zero])},[1],[1.],b)[0][0,0]==0.
    instance=Planner('updated')
    pools=instance.pools
    dist=pools.sequence('Hive','Elite',('ENTOMANCER_ELITE','DECIMILLIPEDE_ELITE'))
    assert dist[0]==(('INFESTED_PRISMS_ELITE',1.),) and len(dist[1])==2
    assert 'SLITHERING_STRANGLER_NORMAL' not in dict(pools.sequence('Overgrowth','Normal',('SLIMES_WEAK',))[0])
    # First nontrivial decisions from independent pre-lock tapes. No outcomes passed to decide.
    tally=Counter()
    for seed in load(U/'reservation.json')['roles']['pilot'][:4]:
        doc=load(U/'pilot'/f'{seed}-V2.gz')
        w=doc['world']
        qs={u['step']:u for u in doc['query']}
        for x in w['rows']:
            t=x['step'];d=x['ov']
            if t not in qs or len(d['candidates'])<2:continue
            q=dict(public=x['ov_pre'],step=t,decision=d,nodes=w['maps'][x['pre']['map']],
                   mask=x['mask'],legal=x['menu'],boss=qs[t]['boss'],after=False,
                   seen=[[f['floor'],f['room'],f['enc']] for f in w['settled'] if f['entry_step']<t])
            k=(d['kind'],x['ov_pre']['act'])
            if tally[k]>=2:continue
            instance.begin()
            chosen=instance.decide('V2',q)
            assert chosen[0] in [v['id'] for v in d['candidates']]
            assert chosen==instance.decide('V2',dict(q,seed=98765,unseen='future perturbation',draw=[7,8]))
            instance.begin()
            assert chosen==instance.decide('V2',q)
            tally[k]+=1
    assert tally[('route',1)]
    return {str(k):v for k,v in tally.items()}
if __name__=='__main__':print(exercise())
