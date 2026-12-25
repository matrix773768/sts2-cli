"""Construct continuation-decision examples from the SAME fit-only, on-queue Width labels.
No roots or teacher visits are added. Timestamps measure native transitions, never private RNG."""
from nbase import *
from fitlock import Z
from concurrent.futures import ProcessPoolExecutor
RATES=[96,128,160,192,224,256,320,384,512,768,1024,1536,2048,2816]
def one(args):
    tag,part,jobs=args
    rows=[];counts=Counter()
    for rank,h,n,_,_ in jobs:
        f=Z/tag/'labels'/str(rank//128)/f'{rank}.gz';assert fh(f)==h
        for offset,r in enumerate(read(f)):
            counts['total']+=1
            if r.get('step')is None:counts['null']+=1;continue
            size=r['stats']['steps']
            if size<=96:counts['unaffected']+=1;continue
            log=r['teacher']
            # If even the first sweep exceeds 96, don't impute any at-96 features for fitting.
            if not log or log[0][0]>96:counts['long_start']+=1;continue
            counts['fit' if rank%7 else 'monitor']+=1
            observation=log[0][2][8:16]
            pops={tuple(p):t for t,p,x in log}
            assert all(x[8:16]==observation for t,p,x in log)
            targets=r['targets'];chosen=r['choice']
            def when(a):
                for k in range(len(a),1,-1):
                    if tuple(a[:k])in pops:
                        return pops[tuple(a[:k])]+1+len(a)-k
                # Non-deferred lines finish before the first deferred alternative pops.
                return log[0][0]
            events=[when(x[0])for x in targets]
            assert all(0<v<=size for v in events)
            assert events==sorted(events),[rank,offset,events[:18]]
            at96=[x for x,v in zip(targets,events)if v<=96]
            obs_terminal=[x for x in at96 if x[1]!='C']
            obs_C=[x[3]for x in at96 if x[1]=='C']
            feats=observation+[len(at96),len(obs_terminal),sum(x[1]=='win'for x in at96),
                   max(obs_C,default=0)-min(obs_C,default=0),max(obs_C,default=observation[-1])-observation[-1],
                   min(obs_C,default=observation[-1])-observation[-1]]
            # Approximate value of spending more. The choice, C scores and end times
            # are supervision only, and can never be used as stopping-time inputs.
            choice=events[chosen]if chosen is not None else 0
            best=max((x[2]for x in targets if x[1]=='C'and x[2]is not None),default=None)
            win=min((v for x,v in zip(targets,events) if x[1]=='win'),default=0)
            hp=max((x[3]for x,v in zip(targets,events)if x[1]=='win'),default=0)
            near=min((v for x,v in zip(targets,events)if best is not None and x[1]=='C'and x[2]>=best-.5),default=0)
            def features(rate):
                capture=0.
                if best is not None:
                    val=max((x[2]for x,v in zip(targets,events)if x[1]=='C'and v<=rate),default=best-6)
                    capture=max(0.,1.-(best-val)/6)
                hit=max((x[3]for x,v in zip(targets,events)if x[1]=='win'and v<=rate),default=0)
                points=int(0<choice<=rate)+.4*int(0<near<=rate)+1.3*int(0<win<=rate)+.3*int(hit>0 and hit==hp)+.4*capture
                return round(points,6)
            rows.append([rank,offset,r['ref'],size,feats,[features(v)for v in RATES],choice,near,win])
    return part,rows,counts
def materialize(slots=2):
    root=Z/'stopping';chunks=[];docs={}
    assert not root.exists()
    for tag in ('t0','t1'):
        p=Z/tag;v=read(p/'complete.gz')
        assert fh(p/'contract.json')==v['contract']and read(p/'packed.json')['source']==fh(p/'complete.gz')
        docs[tag]=fh(p/'complete.gz');l=v['ledger']
        for i in range(0,len(l),112):chunks.append((tag,len(chunks),l[i:i+112]))
    totals=Counter();leaders=[];corpus=read(Z/'fit.gz')
    with ProcessPoolExecutor(int(slots))as pool:
        for k,rows,c in pool.map(one,chunks):
            assert k==len(leaders)
            for rank,j,identity,*_ in rows:
                assert identity==sig(corpus[2*rank+j])
            totals.update(c);leaders.append(put(root/f'{k}.gz',rows))
    assert totals['total']==14336
    put(root/'labels.json',dict(teacher=docs,shards=leaders,counts=totals,rates=RATES,implementation=fh(Path(__file__))))
    print(totals)
if __name__=='__main__':materialize(*sys.argv[1:])
