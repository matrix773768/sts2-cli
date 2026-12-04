"""Coverage of observed remaining-hand actions by proposed unordered plans on held-out worlds."""
from study import *
from collections import Counter

def measure(folder,names):
    rows=[]
    for path in sorted((DATA/folder/"dev").glob("*.gz")):
        pack=load(path)
        for world in pack["worlds"]:
            local=world["rows"]
            if not local:continue
            rng=np.random.default_rng(world["world"])
            for idx in sorted(rng.choice(len(local),min(8,len(local)),replace=False)):
                r=local[idx]
                board=dict(g=r[4],c=[pack["cards"][i] for i in r[5]],e=[pack["enemies"][i] for i in r[6]],legal=r[11])
                rows.append((world["world"],r[0],board,r[9],r[10]))
    assert rows
    results={}
    for name in names:
        org=Organizer(MODEL/(name+".pt"));counts=Counter();beg=time.perf_counter()
        for wid,step,board,orders,targets in rows:
            hand={i for i,c in enumerate(board["c"]) if c[3]==0}
            truth={i for i in hand if orders[i]>=0}
            plans=org(board,{})["plans"]
            sets=[p for p in plans if set(p["sub"])==truth]
            target=[p for p in sets if all(targets[i]<0 or bool(t) and t[0]==targets[i] for i,t in zip(p["sub"],p["targets"]))]
            good=any(all(orders[a]<orders[b] for a,b,w in p["edges"]) for p in target)
            counts.update(rows=1,set_hit=bool(sets),set_and_target=bool(target),set_target_order=good,nonempty=bool(truth),multi=len(truth)>1,
                          multi_hit=len(truth)>1 and good,proposals=len(plans),targeted=any(targets[i]>=0 for i in truth))
        results[name]=dict(counts=counts,seconds=time.perf_counter()-beg)
    dump(OUT/(folder+"-actor-coverage-"+names[-1]+".json"),dict(worlds=len({r[0] for r in rows}),rows=len(rows),models=results,
        population="up to eight uniform physical decisions per dev world, seed=source world; only currently held identities; top target and nonconflicting learned edges; before native budgeting"))

if __name__=="__main__":measure(sys.argv[1],sys.argv[2].split(","))
