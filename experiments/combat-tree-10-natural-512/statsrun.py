"""All-start paired endpoints. No policy code or variable entry selection."""
from playrun import locked,slot
from corerun import *
import numpy as np
import math
PAIRS=('TP','PL','TL')
ENDPOINTS=('clear','pass1','reach2','reach1')
def exact(a,b):
    n=a+b
    return min(1.,2*sum(math.comb(n,k)for k in range(min(a,b)+1))/2**n)
def binary(diff,samples,arm,base,k):
    a=diff[:,arm,k];b=diff[:,base,k]
    delta=(a-b).astype(np.int32)
    n=len(a);up=int((delta>0).sum());down=int((delta<0).sum())
    lo,hi=np.percentile(delta[samples].mean(1),[2.5,97.5])
    return dict(n=n,A=int(a.sum()),B=int(b.sum()),both=int((a*b).sum()),only_A=up,only_B=down,
                neither=int(((1-a)*(1-b)).sum()),delta=float(delta.mean()),lo=float(lo),hi=float(hi),exact=exact(up,down))
def observed(m,x):
    w=x['world'];s=w['settled'];entries=w['ov_fights'];full=bool(x['valid'])
    clear=int(full and x['status']=='Boss2Clear')
    assert clear==bool(w['act2_milestones']['boss2'])
    if full:assert x['status']in ('Boss2Clear','Death') and len(s)==len(entries)
    z=dict(valid=int(full),status=x['status'],clear=clear,pass1=int(bool(w['act2_milestones']['boss1'])),
           fights=len(s),moves=sum(len(v['actions'])for v in s),drinks=sum(v['potions']for v in s),
           steps=w['steps'],start_hp=s[0]['entry'],first_hp=s[0]['hp'],first_drinks=s[0]['potions'],
           elapsed_ns=x['elapsed_ns'])
    for j in (1,2):
        hits=[i for i,e in enumerate(entries)if e['room']=='Boss'and e['entry']['act']==j]
        z['reach'+str(j)]=int(bool(hits))
        z['boss'+str(j)]=entries[hits[0]]['enc']if hits else ''
        z['in'+str(j)]=s[hits[0]]['entry']if hits and hits[0]<len(s)else None
        if full:
            assert len(hits)<=1
            assert (z['pass1']if j==1 else clear)==bool(hits and s[hits[0]]['win'])
    assert clear<=z['reach2']<=z['pass1']<=z['reach1']
    if m in 'PT':
        rows=x['fights'][:len(s)]
        z['wall_ns']=x['wall'];z['proof_ns']=x['proof_ns']
        z['dispatch_ns']=sum(r['dispatch_ns']for r in rows)
        z['policy_ns']=sum(r['result']['whole']for r in rows)
        z['v30']=sum(r['result'].get('backend')=='v30'for r in rows)
        z['native']=sum(r['result'].get('backend')=='native'for r in rows)
        if m=='T':assert z['native']+z['v30']==len(s)
    return z
def divergence(x,y):
    a=x['world'];b=y['world'];c=a['tape'];d=b['tape']
    i=next((i for i,(i1,i2)in enumerate(zip(c,d))if i1!=i2),min(len(c),len(d)))
    if i==min(len(c),len(d)):
        if x['valid'] and y['valid']:assert c==d and a['ov_end']==b['ov_end']
        return 'identical'if c==d else 'open'
    def battle(w):
        for j,s in enumerate(w['settled']):
            n=s['entry_step']
            if n<=i<n+len(s['actions']):return j,n,s['enc'],s['room'],s['entry']
    h=battle(a)
    if x['valid']and y['valid']:
        assert h is not None and h==battle(b),(i,h,battle(b))
        assert a['ov_fights'][h[0]]==b['ov_fights'][h[0]]
    return str(h[0]+1)if h else 'open'
def load(suite):
    token=locked();check=Counter();pairs=[];long=[];raw_times=defaultdict(list)
    roster=get('registry.json')['worlds']['paired'if suite=='paired'else'trial']
    arms='PTL'if suite=='paired'else'PT'
    for i,case in enumerate(roster):
        receipt=get(f'audit/{suite}/{i:04}.json')
        assert receipt['seed']==case['seed'] and receipt['i']==i
        if suite=='paired':assert receipt['token']==token
        p=dict(i=i,donor=sha(case['master'].encode())[:16]);runs={}
        for m in arms:
            f=slot(suite if m!='L'else'separate',m,i)
            h=receipt['arms'][m]
            assert digest(OUT/f)==h['sha']
            row=get(f);x=runs[m]=row['result']
            assert row['donor']==p['donor']and row['i']==i and row['arm']==m
            assert h['end']==sha(raw(x['world']['ov_end']))and h['status']==x['status']
            check.update({m+'_'+k:t for k,t in h['counts'].items()})
            z=observed(m,x)
            p.update({m+'_'+k:v for k,v in z.items()})
            if m in 'PT':
                for r in x['fights'][:z['fights']]:
                    v=r['result'];ms=v['whole']/1e6
                    raw_times[m].append(ms)
                    if m=='T':raw_times[v['backend']].append(ms)
        for a,b in PAIRS:
            if b in arms:
                p[a+b+'_first_change']=divergence(runs[a],runs[b])
                assert p[a+'_start_hp']==p[b+'_start_hp']
        pairs.append(p)
    assert len(set(x['donor']for x in pairs))==len(pairs)
    return pairs,check,raw_times,arms
def summaries(rows,arms):
    lock=get('freeze.json')
    ix=np.random.default_rng(lock['seed']).integers(len(rows),size=(lock['draws'],len(rows)))
    dense=np.array([[[r[m+'_'+field]for field in ENDPOINTS]for m in arms]for r in rows],dtype=np.int32)
    agg=[];more={}
    for a,b in PAIRS:
        if b not in arms:continue
        n=len(rows)
        keep=[r for r in rows if r[a+'_valid']and r[b+'_valid']]
        aa=sum(1-r[a+'_valid']for r in rows);bb=sum(1-r[b+'_valid']for r in rows)
        for j,k in enumerate(ENDPOINTS):
            pair=binary(dense,ix,arms.index(a),arms.index(b),j)
            assert pair['A']-pair['B']==pair['only_A']-pair['only_B']
            agg.append(dict(A_minus_B=a+b,measure=k,**pair))
            if k=='clear':primary=pair
        assert len(keep)>0
        def gap(r):return r[a+'_clear']-r[b+'_clear']
        split={}
        for ra,rb in [(1,1),(1,0),(0,1),(0,0)]:
            part=[r for r in keep if (r[a+'_reach2'],r[b+'_reach2'])==(ra,rb)]
            split[str(ra)+str(rb)]=dict(n=len(part),up=sum(gap(r)>0 for r in part),
                down=sum(gap(r)<0 for r in part),A=sum(r[a+'_clear']for r in part),B=sum(r[b+'_clear']for r in part))
        common=[r for r in keep if r[a+'_reach2']and r[b+'_reach2']]
        d=np.array([r[a+'_first_hp']-r[b+'_first_hp']for r in rows])
        more[a+b]=dict(full=len(keep),full_gap=sum(map(gap,keep))/len(keep),
            missing=[aa,bb],range=[primary['delta']-bb/n,primary['delta']+aa/n],reach=split,
            same_boss=sum(r[a+'_boss2']==r[b+'_boss2']for r in common),
            both_entry=sum(r[a+'_in2']-r[b+'_in2']for r in common)/max(1,len(common)),
            first_hp=float(d.mean()),first_ci=list(map(float,np.percentile(d[ix].mean(1),[2.5,97.5]))),
            first_pot=sum(r[a+'_first_drinks']-r[b+'_first_drinks']for r in rows)/n,
            first_change=Counter(r[a+b+'_first_change']for r in rows),
            halves=[sum(map(gap,rr))for rr in (rows[:n//2],rows[n//2:])])
    return agg,more
def describe(values):
    return dict(n=len(values),mean=float(np.mean(values)),p50=float(np.median(values)),p95=float(np.percentile(values,95)),max=float(max(values)))
def run(suite):
    rows,check,times,arms=load(suite)
    agg,splits=summaries(rows,arms)
    summary=dict(pair=agg,details=splits,checks=check,timing_ms={k:describe(v)for k,v in times.items()},arms={})
    for m in arms:
        a=summary['arms'][m]={}
        for k in ('valid','fights','steps','moves','drinks','v30','native','dispatch_ns','policy_ns','proof_ns','wall_ns','elapsed_ns'):
            name=m+'_'+k
            if name in rows[0]:a[k]=sum(r[name]for r in rows)
        a['elapsed_s']=describe([r[m+'_elapsed_ns']/1e9 for r in rows])
        a['first_hp']=sum(r[m+'_first_hp']for r in rows)/len(rows)
        a['status']=Counter(r[m+'_status']for r in rows)
        if m!='L':
            assert check[m+'_verified_battles']==a['fights']
    info('checks',check,'endpoints',agg[::4])
    if suite=='paired':
        assert len(rows)==512 and arms=='PTL'
        save('totals.json',summary);report('PAIRS.csv',rows);report('DIFFERENCES.csv',agg)
if __name__=='__main__':run(sys.argv[1])
