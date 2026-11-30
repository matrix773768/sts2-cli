"""Frozen campfire census, exact rare-win intervals, replay and serialization microbenchmark."""
import io
import json
import math
import random
import re
import statistics
import time
from collections import Counter
from confirm import HERE,RUN,MODELS,WORLD,TMP,load_runner,job,save,read,torch,digest
from train import Runner


def upper(n,k,tail):
    # Solve P(X <= k)=tail for the upper limit; win discordances are sparse.
    if k==n:return 1.
    lo,hi=0.,1.
    for _ in range(64):
        p=(lo+hi)/2
        mass=(1-p)**n
        cdf=mass
        for i in range(k):
            mass*=((n-i)/(i+1))*(p/(1-p))
            cdf+=mass
        if cdf>tail:lo=p
        else:hi=p
    return (lo+hi)/2


def win_interval(a,b):
    loss=sum(x['status']=='Victory' and y['status']!='Victory' for x,y in zip(a,b))
    gain=sum(x['status']!='Victory' and y['status']=='Victory' for x,y in zip(a,b))
    n=len(a)
    def limits(k):return (upper(n,k-1,.9875) if k else 0.,upper(n,k,.0125))
    gl,gh=limits(gain);ll,lh=limits(loss)
    return dict(loss=loss,gain=gain,estimate=(gain-loss)/n,ci=[gl-lh,gh-ll])


def main():
    selection=json.loads((HERE/'selection.json').read_bytes())
    camp={}
    for p in (MODELS['20M'],RUN/selection['candidate'],RUN/'latest.pt'):
        r,cp=load_runner(p)
        detail=[]
        u=cp['state']['update']
        old=read(HERE/f'dev-{u}.gz')
        for first in range(0,32,4):
            rows,_=r.collect([dict(job(53_000_000+i,i,mode='greedy'),contract='repair',audit=True) for i in range(first,first+4)])
            for idx,x in enumerate(rows,first):
                assert x['actions']==old[idx]['actions'] and x['end']==old[idx]['end']
                choices=Counter()
                for step in x['audit']:
                    action=step['legal'][step['chosen']]
                    if action.startswith('RestOption'):
                        native=int(re.search(r'idx: (\d+)',action)[1])
                        action=step['before']['rest_options'][native].split()[0]
                    else:action=action.split()[0]
                    choices[action]+=1
                detail.append(dict(seed=x['seed'],recorded=len(x['audit']),all_rest=x['counts'].get('RestSite',0),
                                   masked=x['masked'],choices=choices))
        camp[u]=detail
    intervals={}; wins=[]
    native=Runner(WORLD/'fw1-build/target/release/fw1.exe',TMP/'native-replay',1)
    native.weights=load_runner(RUN/selection['candidate'])[0].weights
    for mode in ('greedy','stochastic'):
        groups={k:read(HERE/f'fresh-{k}-{mode}.gz') for k in ('FW2','FW3','FW4B')}
        intervals[mode]={b+'-minus-'+a:win_interval(groups[a],groups[b]) for a,b in [('FW3','FW4B'),('FW2','FW4B'),('FW2','FW3')]}
        for r in groups['FW4B']:
            if r['status']!='Victory':continue
            replay=native.collect([dict(r['job'],prefix=r['actions'])])[0][0]
            assert replay['status']=='Victory' and replay['end']==r['end'] and not replay['actions']
            wins.append(dict(mode=mode,seed=r['seed'],rng=r['rng'],actions=len(r['actions']),status=replay['status']))
    paths=[MODELS['20M'],MODELS['final'],*sorted(RUN.glob('*.pt'))]
    loaded=[torch.load(p,weights_only=False,map_location='cpu') for p in paths]
    timings=[[] for p in paths]
    indexes=list(range(len(paths)))
    rand=random.Random(41253)
    for round_no in range(6):
        rand.shuffle(indexes)
        for i in indexes:
            buffer=io.BytesIO()
            start=time.perf_counter()
            torch.save(loaded[i],buffer)
            elapsed=time.perf_counter()-start
            if round_no:timings[i].append(elapsed)
            buffer.close()
    save('diagnostics.json',dict(camp=camp,replayed=wins,native_sha=digest(native.exe),paired_win_intervals=intervals,
        serialization=[dict(path=f'{p.parent.name}/{p.name}',bytes=p.stat().st_size,
            elapsed_s=t,median_s=statistics.median(t)) for p,t in zip(paths,timings)]))


if __name__=='__main__':main()
