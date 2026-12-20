"""Prospective allocation. Historical scores and outcomes never reach the sampling functions."""
from sources import *
from fractions import Fraction
def groups(prefix,phase):
    return load(W/f'refs/{prefix}-{phase}.gz')
def public(r):return load(W/'public'/r['path'])
def bosses(pilot):
    pairs=defaultdict(dict)
    rcs=groups('pilot','takeover') if pilot else groups('roster','confirm')
    ids=None if pilot else index()
    for r in rcs:
        s,k=r['seed'],r['arm']
        if ids is not None and s not in ids:continue
        z=public(r)
        if '2' not in z['entries']:continue
        e=z['entries']['2']
        if ids is not None:
            entry=ids[s][k]
            assert r['path']==entry['path'] and all(e[f]==entry[f] for f in ('prefix','fingerprint','step','enemy'))
        pairs[s][k]=dict(rc=r,**e)
    by=defaultdict(list);out=[]
    for s,pair in sorted(pairs.items()):
        if len(pair)!=2:continue
        boss=pair['L']['enemy']
        assert pair['P']['enemy']==boss
        v=dict(world=s,boss=boss,arms=pair)
        if any(a['toad'] for a in pair.values()):out.append(v)
        else:by[boss].append(v)
    pop={k:len(a) for k,a in sorted(by.items())}
    if not pilot:assert sum(pop.values())==945 and len(out)==74 and len(ids)==1019
    for k in pop:rng('boss',pilot,k).shuffle(by[k])
    return dict(pop=pop,exclude=out,order=dict(by))
def apportion(pop,n):
    a={k:Fraction(v*n,sum(pop.values())) for k,v in pop.items()}
    m={k:int(v) for k,v in a.items()}
    for k in sorted(pop,key=lambda k:(m[k]-a[k],k))[:n-sum(m.values())]:m[k]+=1
    return m
def assigned(pop,n):
    m=apportion(pop,n)
    return sorted(((k,i) for k in pop for i in range(m[k])),key=lambda v:((v[1]+.5)/m[v[0]],v[0]))
def roots(pilot):
    if pilot:refs=groups('pilot','probe')
    else:refs=[r for phase in ['panel','regret','diagnostic','dev'] for r in groups('roster',phase)]
    assert len({r['seed'] for r in refs})==len(refs)
    assert not set(r['seed'] for r in refs).intersection(index())
    pool=defaultdict(list)
    skips=Counter()
    for r in refs:
        z=public(r)
        for name in STAGES:
            v=[x for x in z['menus'] if x['stage']==name and not x['toad']]
            skips['toad_menus']+=sum(x['stage']==name and x['toad'] for x in z['menus'])
            if not v:
                skips['missing_'+name]+=1
                continue
            x=rng('root',r['seed'],name).choice(v)
            pool[name].append(dict(rc=r,start=x))
    for k in STAGES:rng('roots',pilot,k).shuffle(pool[k])
    return pool,skips
def root_order(pilot,n):
    pool,skips=roots(pilot)
    available={k:len(v) for k,v in pool.items()}
    seq=defaultdict(list);used=set()
    assert n%2==0
    for j in range(n):
        for name in sorted(STAGES,key=lambda k:(available[k],k)):
            while pool[name]:
                v=pool[name].pop()
                if v['rc']['seed'] not in used:break
            else:raise RuntimeError((j,name,available))
            used.add(v['rc']['seed'])
            h=[1,3,2,4,5,6,7,8][(j//2)%8] if j%2==0 else None
            seq[name].append(dict(**v,horizon='fixed' if h else 'end',requested=h,ix=j,stage=name))
    return dict(available=available,skips=skips,seq=seq)
def donor_pool(pilot):
    refs=groups('pilot' if pilot else 'donor','training')
    if not pilot:
        previous={r['seed'] for r in groups('pilot','training')}
        refs=[r for r in refs if r['seed'] not in previous]
    pool=defaultdict(list)
    for rc in refs:
        z=public(rc)
        for i,x in enumerate(z['menus']):
            if x['stage'] not in STAGES:continue
            n=sum(y['act']==x['act'] for y in z['menus'][i+1:])
            pool[x['stage'],x['region']].append((rc['seed'],x['t'],n,str(x['act']) in z['entries'],i,rc['path']))
    return pool
def assign_donors(roots,m,pilot):
    # Allocate full windows and fixed h=1,3 before the ambitious long windows.
    # Random within the closest eligible public progress band. No seed reused if feasible.
    used=set();pool=donor_pool(pilot)
    result={}
    for r in sorted(roots,key=lambda r:((r['requested'] or 0)>3,-(r['requested'] or 0),r['ix'],r['stage'])):
        x=r['start'];h=r['requested']
        candidates=pool[x['stage'],x['region']]
        gen=rng('supply',r['rc']['seed'])
        arr=[a for a in candidates if a[1]>=x['t'] and (h or a[3])]
        gen.shuffle(arr)
        if h:
            # Lower h only for actual support, including constraints at late roots.
            h=next((v for v in range(h,0,-1) if len({a[0] for a in arr if a[2]>=v})>=m),1)
            arr=[a for a in arr if a[2]>=h]
        if not arr:
            # Nearest earlier anchor with non-decreasing first supplied menu.
            for a in candidates:
                if h and a[2]<h or not h and not a[3]:continue
                q=load(W/'public'/a[-1])['menus']
                if not a[2] or q[a[4]+1]['t']>=x['t']:arr.append(a)
            gen.shuffle(arr)
        choices={}
        for a in sorted(arr,key=lambda a:abs(a[1]-x['t'])):choices.setdefault(a[0],a)
        pop=list(choices.values())
        assert pop,(x,h)
        fresh=[a for a in pop if a[0] not in used]
        best=fresh[:m] if len(fresh)>=m else pop[:m]
        while len(best)<m:best.append(gen.choice(pop))
        records=[]
        for s,t,n,hit,i,path in best:
            assert s!=r['rc']['seed'] and (h or hit)
            records.append(dict(seed=s,path=path,anchor=i,t=t,count=n,h=h or n,reuse=s in used,arrived=hit))
            used.add(s)
        result[r['id']]=dict(suffix=records,available=len(pop),h=h)
    return result
def prepare(mode):
    pilot=mode=='pilot-frame'
    b=bosses(pilot)
    g=root_order(pilot,8 if pilot else 128)
    save(W/(mode+'.gz'),dict(B=b,G=g))
    print(b['pop'],len(b['exclude']),g['available'],g['skips'],stamp())
if __name__=='__main__':supervise(prepare)
