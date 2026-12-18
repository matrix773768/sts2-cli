"""Cross-check Git tables against the independent event reader. Recompute paired resamples from scratch."""
from cd import *
import math
def decode(k):
    data=obj(L/(k+'.json.gz'))
    return [dict(zip(data['columns'],r,strict=True)) for r in data['rows']]
def rows(k):
    with (L/(k+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def same(v,r):
    assert (v=='' and r is None) or math.isclose(float(v),r,rel_tol=1e-10,abs_tol=1e-9),(v,r)
def interval(vector,seed):
    rng=np.random.default_rng(seed);size=len(vector)
    if not size:return [None,None]
    a=np.array(vector);out=[]
    for _ in range(100):
        ix=rng.integers(size,size=(100,size))
        out.extend(a[ix].sum(axis=1))
    return (np.percentile(out,[2.5,97.5])*1000/size).tolist()
def main():
    safe(True);p=Z/'checks.json.gz';q=obj(p)
    b=decode('battles');ev=decode('events')
    assert q['events']==sig(ev) and len(b)==len(q['units'])
    lock=read(Z/'lock.json');a=set(lock['A']);B=lock['B']
    panel=defaultdict(list);groups=defaultdict(dict);donors={};known=set()
    tags=(*FOCUS,'union');assigned=defaultdict(dict)
    positives=defaultdict(set);amb=set()
    for e in ev:
        for k in (e['tag'],'union'):
            if e['state']=='strict':positives[e['unit'],k].update(e['post'])
            elif e['state']=='unknown' and e['post']:amb.add((e['unit'],k))
    for x,(t,post,d,h,c,pc,w,proof) in zip(b,q['units'],strict=True):
        uid=t['unit'];arm=t['arm'];key=t['i']
        assert x['unit']==uid and x['packet']==proof and x['cpu']==c and x['proof_cpu']==pc and x['battle']==w
        assert x['key']==key and x['arm']==arm
        assert x['h']==h and post==x['union_post'] and x['A']==int(uid in a)
        assert x['B']==[k for k in B if uid in B[k]]
        if post!=None:known.add(uid)
        if uid in a:
            panel['A_'+arm].append(uid);groups[arm][key]=uid
            if arm in FOUR and d:
                if key in donors:assert d==donors[key]
                donors[key]=d
        for name in x['B']:panel['B_'+name].append(uid)
        for k in tags:
            value=positives[uid,k]
            assigned[uid][k]=(int(bool(value)),int(post is None or (not value and (uid,k) in amb)),len(value))
        if post!=None:assert set(post)==positives[uid,'union']
    data={r['unit']:r for r in b};assert len(data)==len(b)
    assert all(len(groups[g])==lock['n'] for g in groups)
    raw=read(Z/'tables.json')
    assert all(set(x)==set(panel[k]) and len(x)==len(panel[k]) for k,x in raw['panels'].items())
    rates=rows('rates')
    for r in rates:
        tag=r['tag'];ids=panel[r['panel']];n=len(ids)
        k,u,nc=map(sum,zip(*(assigned[i][tag] for i in ids)))
        h=len({data[i]['h'] for i in ids if assigned[i][tag][0]})
        cpu=sum(data[i]['cpu']+data[i]['proof_cpu'] for i in ids);w=sum(data[i]['battle'] for i in ids)
        for name,v in dict(k=k,u=u,C=nc,n=n,full=len(known&set(ids)),per1000=k*1000/n,max1000=(k+u)*1000/n,
                           known_rate=k/(n-u) if n>u else None,distinct=h,verified_cpu=cpu,native_cpu=w,
                           verified_unique_hr=h*3600/cpu,hit_core_hr=k*3600/w,C_core_hr=nc*3600/w).items():same(r[name],v)
    for r in rows('counts'):
        ids=panel[r['panel']];ready=[data[i] for i in ids if i in known]
        for key,value in dict(assigned=len(ids),full=len(ready),win=sum(x['win'] for x in ready),
                         death=sum(x['hp']==0 for x in ready),C=sum(x['C'] for x in ready),
                         zero_C=sum(x['C']==0 for x in ready),nested=sum(x['b'] for x in ready)).items():same(r[key],value)
    complete=[k for k in sorted(groups['open'],key=lambda k:digest('sensitivity',k)) if all(groups[g][k] in known for g in FOUR)]
    used=set();separate=[]
    for k in complete:
        if not used.intersection(donors[k]):
            used.update(donors[k]);separate.append(k)
    assert read(L/'overlap.json')['ids']==separate
    pairs=rows('pairs')
    for r in pairs:
        tag=r['tag'];left,right=r['pair'].split('-');scope=r['scope']
        keys={'complete':complete,'disjoint':separate}.get(scope,sorted(groups[left]))
        d=[];both=[];lo=hi=0;aa=bb=ab=0
        for key in keys:
            l,u,_=assigned[groups[left][key]][tag];v,t,_=assigned[groups[right][key]][tag]
            d.append(l-v);lo+=l-v-t;hi+=l+u-v;aa+=l;bb+=v;ab+=l*v
            if u+t==0:both.append(l-v)
        seed=int(r['seed']);assert seed==int(digest('paired',scope)[:12],16)
        n=len(keys)
        low,high=interval(d,seed);kl,kh=interval(both,seed)
        for k,v in dict(n=n,x=aa,y=bb,both=ab,x_only=aa-ab,y_only=bb-ab,lo=low,hi=high,
                       known_n=len(both),known_lo=kl,known_hi=kh,known_delta=1000*sum(both)/len(both),
                       delta=1000*sum(d)/n,worst=1000*lo/n,best=1000*hi/n).items():same(r[k],v)
    hit=[x for x in b if x['union_hit']];c=sum(x['union_Cs'] for x in hit)
    cost=dict(native=sum(x['battle'] for x in b),first_pass=sum(x['cpu'] for x in b),
              verification_inclusive=sum(x['cpu']+x['proof_cpu'] for x in b),
              rejections=sum(x['initial_cpu'] for x in read(Z/'effective.json')['changes']))
    assert len(hit)==sum(bool(positives[i,'union']) for i in data)
    result=dict(verified=True,tables=pin(Z/'tables.json'),independent=pin(p),n=len(b),full=len(known),hit=len(hit),
        unique=len({x['h'] for x in hit}),builds=len({x['h'] for x in b if x['unit'] in known}),C=c,events=len(ev),
        checks=q['counts'],issues=q['issues'],cells=len(rates),contrasts=len(pairs),replicates=10000,cost=cost)
    emit('review.json',result);print(result,flush=True)
if __name__=='__main__':main()
