"""Per-dispatched rates and whole-cluster bootstrap. Technical unknowns keep their denominator."""
from cd import *
from rp_freeze import ARMS6
from evidence import rules
from statistics import mean
import itertools
TAGS=(*FOCUS,'union')
def ratio(a,b):return a/b if b else None
def read_summary():
    data=read(Z/'evidence.json')
    ft=load(pin(Z/'features.json.gz'))
    visible=defaultdict(set);lookup={}
    for row in ft['data']:
        if not row['visible']:continue
        for tag in [row['tag'],'union']:
            for label in (['any','strict'] if row['state']=='strict' else ['any']):
                visible[row['unit'],tag,label].add(row['C'])
    for p in data['blocks']:
        for row in load(p)['rows']:
            key=row['unit'];assert key not in lookup
            if row['status']=='FULL':
                for tag in TAGS:
                    m=row['metrics'][tag]
                    vals=visible[key,tag,'strict']
                    assert vals.issubset(m['post'])
                    m.update(visible=int(bool(vals)),visible_C=len(vals),visible_any=int(bool(visible[key,tag,'any'])))
            lookup[key]=row
    return lookup
def splitpanels(lookup):
    lock=read(Z/'lock.json');plan=load(lock['dispatch']);panels={}
    ids=set(lock['A'])
    assert set(lookup)<={v['unit'] for v in plan}
    for arm in ARMS6:
        keys=[v['unit'] for v in plan if v['unit'] in ids and v['arm']==arm]
        assert len(keys)==lock['n'];panels['A_'+arm]=keys
    for k,seq in lock['B'].items():panels['B_'+k]=seq
    return {k:([lookup[u] for u in seq if u in lookup],len(seq)) for k,seq in panels.items()}
def classify(row,tag):
    if row['status']!='FULL':return 0,1
    c=row['metrics'][tag];return c['hit'],c['unknown']
def main_rates(label,seq,plan,tag):
    n=len(seq);ok=[x for x in seq if x['status']=='FULL'];m=len(ok)
    rows=[x['metrics'][tag] for x in ok];hit=[r for r in ok if r['metrics'][tag]['hit']]
    k=len(hit);u=sum(x['unknown'] for x in rows)+n-m
    def total(key):return sum(x[key] for x in rows)
    v=total('Cs');cost=sum(x['battle'] for x in seq)
    paid=sum(x['cpu']+x['proof_cpu'] for x in seq)
    h=len({x['h'] for x in hit})
    return dict(panel=label,tag=tag,planned=plan,unissued=plan-n,n=n,full=m,evaluable=n-u,fail=n-m,k=k,u=u,
         per1000=ratio(1000*k,n),per100=ratio(100*k,n),known_rate=ratio(k,n-u),max1000=ratio(1000*(k+u),n),
         distinct=h,distinct1000=ratio(1000*h,n),units=len({x['key'] for x in hit}),C=v,first=k,
         capped3=sum(min(3,x['Cs']) for x in rows),top_share=ratio(max((x['Cs'] for x in rows),default=0),v),
         strict=total('strict'),no_later_C=total('no_post'),previous_C_ends=total('prior_end'),ambiguous=total('ambiguity'),
         broad=total('broad'),broad_effect=total('broad_effect'),broad_C=total('broad_C'),
         visible=total('visible'),visible_C=total('visible_C'),visible_broad=total('visible_any'),
         native_cpu=cost,verified_cpu=paid,hit_core_hr=ratio(3600*k,cost),C_core_hr=ratio(3600*v,cost),
         unique_core_hr=ratio(3600*h,cost),verified_unique_hr=ratio(3600*h,paid),verified_C_hr=ratio(3600*v,paid),cpu_per_unique=ratio(paid,h))
def context(label,seq,plan):
    ok=[x for x in seq if x['status']=='FULL'];dead=[x for x in ok if not x['win']]
    stops=Counter(x.get('stop') or x['status'] for x in seq if x['status']!='FULL')
    def stat(r,k):return mean(x[k] for x in r) if r else None
    return dict(panel=label,plan=plan,assigned=len(seq),started=sum(x['started'] for x in seq),full=len(ok),failure=len(seq)-len(ok),
        stops=dict(stops),win=len(ok)-len(dead),death=len(dead),zero_C=sum(x['C']==0 for x in ok),
        C=sum(x['C'] for x in ok),mean_C=stat(ok,'C'),max_C=max((x['C'] for x in ok),default=0),
        mean_turn=stat(ok,'turns'),max_turn=max((x['turns'] for x in ok),default=0),mean_actions=stat(ok,'steps'),
        mean_end=stat(ok,'hp'),mean_entry=stat(ok,'entry'),death_turn=stat(dead,'turns'),
        deaths_by_turn=dict(Counter(x['turns'] for x in dead)),boss=dict(Counter(x['encounter'] for x in ok)),
        potions=sum(x['potions'] for x in ok),fairy=sum(x['fairy'] for x in ok),lizard=sum(x['lizard'] for x in ok),
        nested=sum(x['b'] for x in ok),roots=sum(x['calls'] for x in ok),builds=len({x['h'] for x in ok}),
        mean_size=stat(ok,'n'),positive_strength=sum(x['strength']>0 for x in ok),
        untagged=sum(not any(x['metrics'][k]['carry'] for k in rules()) for x in ok),
        unpaired=sum(not any(x['metrics'][k]['pair'] for k in rules()) for x in ok),
        unpaired_C=sum(x['C'] for x in ok if not any(x['metrics'][k]['pair'] for k in rules())))
def funnel(label,ok,tag):
    rows=[x['metrics'][tag] for x in ok]
    data={k:sum(x[k] for x in rows) for k in ('carry','pair','hand','draw','legal','manual','auto','generated','permanent_play',
           'both_hand','both_draw','both_legal','both_manual','both_permanent','both_legal_deck')}
    if tag in FOCUS:
        for reason in ('not_both_in_hand','not_both_legal','not_both_played','both_used_no_link','no_later_C','hit','unresolved'):
            data[reason]=sum(r['loss']==reason for r in rows)
        for reason in ('absent','no_root','barrier','dual','candidate'):
            data['unused_'+reason]=sum(r.get('unused')==reason for r in rows)
    return dict(panel=label,tag=tag,full=len(rows),**data)
def route_totals(label,ok,tag):
    raw=[o for r in ok for o in r['opps'] if tag=='union' or tag in o['tags']]
    by=defaultdict(list)
    for c in raw:by[c['unit'],c['step']].append(c)
    def collapse(groups,unit):
        g=list(groups)
        def any_count(fn):return sum(any(fn(r) for r in block) for block in g)
        a=dict(panel=label,tag=tag,unit=unit,n=len(g))
        for k in ('missing','barrier','absent','inadmissible','one_side','actor_only','deployed'):
            a[k]=any_count(lambda x:x['status']==k)
        for k in ('appears','eligible','scored','dual','actor_use','top_use','top_diff','used','now','delayed','never','first_legal'):
            a[k]=any_count(lambda x:x[k])
        a['deployed_used']=any_count(lambda r:r['status']=='deployed' and r['used'])
        a['actor_only_used']=any_count(lambda r:r['status']=='actor_only' and r['used'])
        a['quote']=any_count(lambda r:r['quote']!=None);a['applied']=any_count(lambda r:r['override'])
        a['first_never']=any_count(lambda r:r['first_legal'] and r['never'])
        return a
    return [collapse(([r] for r in raw),'card_level'),collapse(by.values(),'physical_step')]
def interval(d,seed):
    if not len(d):return None,None
    g=np.random.default_rng(seed);vals=np.asarray(d,dtype=np.int8)
    counts=np.concatenate([vals[g.integers(0,len(d),(250,len(d)))].mean(axis=1) for i in range(40)])
    lo,hi=np.quantile(counts,[.025,.975])
    return float(lo*1000),float(hi*1000)
def contrast(tag,l,r,ids,scope):
    diff=[];known=[];pos=neg=both=aonly=bonly=0;low=high=0
    for uid in ids:
        x,a=classify(l[uid],tag);y,b=classify(r[uid],tag)
        diff.append(x-y);low+=x-y-b;high+=x+a-y
        pos+=x;neg+=y;both+=x*y;aonly+=x*(1-y);bonly+=y*(1-x)
        if not (a or b):known.append(x-y)
    seed=int(digest('paired',scope)[:12],16)
    lo,hi=interval(diff,seed)
    kl,kh=interval(known,seed)
    return dict(tag=tag,scope=scope,n=len(ids),x=pos,y=neg,both=both,x_only=aonly,y_only=bonly,
        delta=ratio(sum(diff)*1000,len(diff)),worst=ratio(low*1000,len(diff)),best=ratio(high*1000,len(diff)),lo=lo,hi=hi,
        known_n=len(known),known_delta=ratio(sum(known)*1000,len(known)),known_lo=kl,known_hi=kh,
        rare=int(aonly+bonly<10),seed=seed)
def comparisons(panels):
    summaries=[];order=[];seen=set();separate=[]
    by={a:{r['key']:r for r in panels['A_'+a][0]} for a in ARMS6}
    keys=set.intersection(*(set(by[k]) for k in FOUR))
    donors=Counter();shared=0;many=0
    for key in sorted(keys,key=lambda k:digest('sensitivity',k)):
        q=[by[a][key] for a in FOUR]
        if not all(x['status']=='FULL' for x in q):continue
        assert all(x['donors']==q[0]['donors'] for x in q)
        order.append(key);src=set(q[0]['donors']);donors.update(src)
        if src.intersection(by['original']):shared+=1
        if seen.isdisjoint(src):separate.append(key);seen.update(src)
    for l,r in [('open','plain'),('persistent','iid')]:
        for scope,ids in [('issued',sorted(set(by[l])&set(by[r]))),('complete',order),('disjoint',separate)]:
            for tag in TAGS:summaries.append(dict(pair=l+'-'+r,**contrast(tag,by[l],by[r],ids,scope)))
    for tag in TAGS:
        summaries.append(dict(pair='natural-original',**contrast(tag,by['natural'],by['original'],
            sorted(set(by['natural'])&set(by['original'])),'ancestors')))
    overlap=dict(complete=len(order),disjoint=len(separate),unique_donors=len(donors),group_donor_memberships=sum(donors.values()),
        reused=sum(v>1 for v in donors.values()),max_reuse=max(donors.values(),default=0),with_natural=shared,
        natural_donors=len(set(donors)&set(by['original'])),ids=separate)
    return summaries,overlap
