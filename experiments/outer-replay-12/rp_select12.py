"""No observations are inputs. Match source quotas and derive nested fixed-key budgets."""
from domain12 import *
from rp_native12 import *
from rp_recover12 import LIB
from collections import defaultdict,deque
from math import ceil

HELD=JOB/'design/unscored.json.gz'
def rank(label,z):return sig(['rp12-sampling',label,z])
def world_round(values,label):
    buckets=defaultdict(list)
    for v in values:buckets[v['seed']].append(v)
    stack=sorted(buckets,key=lambda s:rank(label,s))
    for r in range(max([len(v) for v in buckets.values()]+[0])):
        yield from (buckets[s][r] for s in stack if r<len(buckets[s]))
def stratum(v):
    return (v['act'],v['region'],(v['floor']-1)//4)
def source_name(v):
    return 'old' if v['tag'].startswith('rp') else v['tag']
def allocate_tiers(rows):
    # Balance elite/boss within source x region/act x four-floor band, rotate odd remainders.
    blocks=defaultdict(list)
    for x in rows:blocks[(source_name(x),*stratum(x))].append(x)
    j=0
    for k in sorted(blocks,key=lambda q:rank('classes',q)):
        for v in sorted(blocks[k],key=lambda q:rank('type',q['id'])):
            v['enemy']=tier(v,j%2,'rp12-class')
            v['n']=1
            j+=1
def exact_quarter(mix):
    bag=defaultdict(list)
    for z in mix:bag[source_name(z),z['act'],z['enemy'].endswith('_BOSS')].append(z)
    n=len(mix)//4
    assert n*4==len(mix)
    count={k:len(a)//4 for k,a in bag.items()}
    order=sorted(bag,key=lambda k:(-(len(bag[k])%4),rank('remainders',k)))
    for k in order[:n-sum(count.values())]:count[k]+=1
    return [v for k in order for v in sorted(bag[k],key=lambda x:rank('K4',x['id']))[:count[k]]]
def unique(items,prior=()):
    used=set(prior)
    for v in items:
        if v['input'] not in used:
            yield v
            used.add(v['input'])
def selections(natural,other,T):
    assert T%20==0
    ceiling=max(ceil(T*.01),ceil(T*2/len({x['seed'] for x in natural+other})))
    per_world=Counter()
    n=[]
    for x in natural:
        if per_world[x['seed']]<ceiling:
            per_world[x['seed']]+=1
            n.append(x)
        if len(n)==T:break
    if len(n)<T:return
    shared=sorted(n,key=lambda x:rank('shared',x['id']))[:T//2]
    public={x['input'] for x in n}
    share={x['id'] for x in shared}
    desired=Counter(stratum(x) for x in n if x['id'] not in share)
    quota={'old':T//5,'main-h':T*3//20,'main-hot':T*3//20}
    selected=shared.copy()
    used=Counter(x['seed'] for x in selected)
    limit=max(ceil(T*.01),ceil(T*2/len({x['seed'] for x in natural+other})))
    worlds=defaultdict(lambda:defaultdict(lambda:defaultdict(deque)))
    for v in other:
        if v['input'] not in public:
            worlds[source_name(v)][v['seed']][v['line']].append(v)
    order={k:sorted(worlds[k],key=lambda s:rank('fill'+k,s)) for k in quota}
    taken=Counter()
    counts=Counter()
    def add(src,n):
        start=taken[src]
        if n<=0:return
        while True:
            moved=False
            for s in order[src]:
                if used[s]>=limit:continue
                b=worlds[src][s]
                def eligible(l):
                    while b[l] and b[l][0]['input'] in public:b[l].popleft()
                    return b[l]
                live=[l for l in b if eligible(l)]
                if not live:continue
                # Choose the least represented lineage first. Prefer common support, then hash.
                depth=min(counts[src,s,l] for l in live)
                if depth>=max(1,ceil(quota[src]/max(len(order[src]),1)/min(4,len(b)))):continue
                l=min((l for l in live if counts[src,s,l]==depth),key=lambda l:(
                   -int(desired[stratum(b[l][0])]>0),rank('line-order',[src,s,l])))
                x=b[l].popleft()
                counts[src,s,l]+=1
                desired[stratum(x)]-=1
                used[s]+=1
                public.add(x['input']);selected.append(x)
                taken[src]+=1
                moved=True
                if taken[src]-start==n:return
            if not moved:return
    for k in quota:add(k,quota[k])
    original=dict(taken)
    add('old',T-len(selected))
    gap=(T-len(selected))//2
    if gap:
        keep=len(selected)
        add('main-h',gap)
        half=len(selected)-keep
        add('main-hot',half)
        actual=len(selected)-keep-half
        selected=selected[:keep+actual]+selected[keep+half:]
    missing=T-len(selected)
    if missing:
        allocation=Counter(x['seed'] for x in selected)
        for x in n:
            if x['id'] not in share and allocation[x['seed']]<limit:
                selected.append(x);allocation[x['seed']]+=1
                if len(selected)==T:break
        if len(selected)<T:return
    assert len(selected)==len({x['input'] for x in selected})==T
    assert max(Counter(x['seed'] for x in selected).values())<=limit
    return n,selected,dict(goal=quota,first=original,actual=Counter(map(source_name,selected)),natural_fill=missing,world_max=limit)
def registry():
    rule=read(RULE)
    assert not (JOB/'samples/K1').exists()
    panels=['train','old','main-breed','dev','held']
    refs=[pin(roster(g)) for g in panels]
    natural=list(unique(world_round([unit(u) for u in candidates('train')],'N')))
    trial={u['keys']['input'] for u in candidates('restore')}
    other=[unit(u) for g in ['old','main-breed'] for u in candidates(g) if u['keys']['input'] not in trial]
    dev=list(unique(world_round([unit(u) for u in candidates('dev')],'D')))[:rule['dev']]
    for t in rule['prefixes']:
        v=selections(natural,other,t)
        if v and len(dev)>=min(rule['dev'],max(40,min(640,t//30))):break
    else:raise RuntimeError('insufficient training origins')
    n,m,report=v
    combo=list({x['id']:x for x in n+m}.values())
    assert len({x['input'] for x in combo})==len(combo)
    allocate_tiers(combo);allocate_tiers(dev)
    four=exact_quarter(m) if rule['k4'] else []
    def ids(r):return [x['id'] for x in r]
    sets=dict(natural=ids(n),mix=ids(m),k4=ids(four),dev=ids(dev))
    assert set(sets['k4'])<=set(sets['mix']) and len(four) in (0,t//4)
    row=dict(t=t,goal=rule['T'],prefixes=rule['prefixes'],rule=pin(RULE),library=refs,quota=report,sets=sets,
             distinct=len(combo),overlap=2*t-len(combo),support=len(natural),global_candidates=len(other))
    print('mix',t,report,flush=True)
    if not DOSE.exists():put5(DOSE,row)
    assert read(DOSE)==row
    prior=['PN','PO']
    for g,values in [('K1',combo),('K3',[dict(v,n=3) for v in four]),('dev',[dict(v,n=4) for v in dev])]:
        if not values:continue
        questions=sorted(values,key=lambda v:(v['tag'],v['seed'],v['id']))
        if not files(g).exists():freeze(g,questions,prior,[pin(DOSE),pin(RULE)],dict(T=t))
        assert fast(files(g))['questions']==questions
        prior.append(g)
    if not HELD.exists():
        # Adjacent early/late positions see exactly the same assigned enemy from each tier.
        held=[]
        for u in candidates('held'):
            x=unit(u)
            enemies=[min(ALL[u['region']][i:i+3],key=lambda e:rank('held',[x['seed'],e])) for i in (0,3)]
            held.append(dict(x,enemies=enemies,n=8))
        transfer=[]
        if rule['count']['transfer']:
            from rp_transfer12 import transfer_panel
            transfer=transfer_panel()
        put5(HELD,dict(held=held,transfer=transfer,rule=pin(RULE),prior=prior,source=pin(roster('held')),at=now().isoformat()))
    print('held',len(fast(HELD)['held']),'transfer',len(fast(HELD)['transfer']),flush=True)
if __name__=='__main__':
    gate()
    registry()
