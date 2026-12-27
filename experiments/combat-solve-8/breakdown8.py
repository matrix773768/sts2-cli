"""Matched subgroup descriptions. No impact on the primary estimand."""
from ctx8 import *
from collections import defaultdict,Counter
from statistics import mean,median
from fractions import Fraction as F
def group(rows,k,a):
    rs=[r for r in rows if r.get(k)and r.get(a)]
    def d(r):return r[k]['loss']-r[a]['loss']
    if not rs:
        return {n:''for n in ('pairs donors baseline new hp sum_gain grade positive same negative rescued lost both_alive both_gain '
             'base_dead new_dead base_used new_used base_discard new_discard best rank_best worst rank_worst max_wall_ratio').split()}
    gaps=list(map(d,rs));alive=[d(t)for t in rs if not t[k]['dead']and not t[a]['dead']]
    pk=[r['ratio']for r in rs if 'ratio'in r]
    def count(b,n):return sum(t[b][n]for t in rs)
    return dict(pairs=len(gaps),donors=len({r['donor']for r in rs}),baseline=count(k,'loss'),new=count(a,'loss'),hp=mean(gaps),
           sum_gain=sum(gaps),grade=sum(mean(gaps)>=threshold for threshold in (1,2,3)),positive=sum(z>0 for z in gaps),
           same=gaps.count(0),negative=sum(z<0 for z in gaps),rescued=sum(r[k]['dead']and not r[a]['dead']for r in rs),
           lost=sum(r[a]['dead']and not r[k]['dead']for r in rs),both_alive=len(alive),both_gain=mean(alive) if alive else'',
           base_dead=count(k,'dead'),new_dead=count(a,'dead'),base_used=count(k,'drink'),new_used=count(a,'drink'),
           base_discard=count(k,'discard'),new_discard=count(a,'discard'),best=max(gaps),rank_best=max(rs,key=d)['rank'],
           worst=min(gaps),rank_worst=min(rs,key=d)['rank'],max_wall_ratio=max(pk,default=''))
def groups(pool,label,a,arms):
    buckets=defaultdict(list)
    for r in pool:
        room=r['room'];lanes=r['lanes'];n='3+'if lanes>=3 else str(lanes)
        for kind,key in [('All','All'),('Room',room),('Area',r['area']),('Scope',room+(' S7'if r['old']else' new')),
                         ('Targets',room+' '+n),('Multiple',room+(' multi'if lanes>1 else' single')),
                         ('Reserved',room+(' yes'if r['held']else' no'))]:
            buckets[kind,key].append(r)
    for (kind,key),v in sorted(buckets.items()):
        for k in arms:
            yield dict(label=label,group=kind,name=key,room=v[0]['room']if len(set(r['room']for r in v))==1 else'All',
                       reference=k,n=len(v),**group(v,k,a))
def oneout(pool,a):
    normal=[r for r in pool if r['room']=='Normal'and r['common']]
    for groupname in 'rank area donor'.split():
        for key in sorted(set(r[groupname]for r in normal)):
            sub=[r for r in normal if r[groupname]!=key]
            yield dict(field=groupname,without=key,n=len(sub),**{k:mean(t[k]['loss']-t[a]['loss']for t in sub)for k in 'PW'})
def optics(x,a):
    rows=[r for r in x['items']if r['done']]
    hits=x['obs']
    mass=[1-int(t[5])/int(t[6])for t in hits]
    values=[r for r in rows if r.get('P')]
    return dict(label=x['label'],entries=len(rows),clocks=x['clock'],counts=x['counts'],boot=x['service_ns'],
          warm=x['prewarm_ns'],support=len(hits),not_simulated=sum(t[4]==0 for t in hits),mean_unseen=mean(mass)if mass else None,
          largest_unseen=max(mass,default=None),unseen_battles=len({t[0]for t in hits if not t[4]}),steps=sum(r[a]['steps']for r in rows),
          sides=sum(x['alternate'].values()),paired=len(values),repeated=sum(r['retest']for r in values),
          repeat_max=max((r['ratio2']for r in values if 'ratio2'in r),default=None),
          over_both=[r['rank']for r in values if r['ratio']>20 or r.get('ratio2',0)>20],
          anomalies=[r['rank']for r in values if not r['fast']],failed=x['failed'])
def run():
    main=read(Z/'study/valid-transfer.gz');extra=read(Z/'study/valid-balance.gz');a=main['arm']
    check=read(D/'CHECK.json');assert a==extra['arm']==check['arm']
    allrows=main['items']+extra['items']
    totals=list(groups([r for r in main['items']if r['common']],'common',a,'PW'))
    totals+=list(groups(main['items'],'transfer',a,'PW'))
    totals+=list(groups(extra['items'],'balance',a,'P'))
    totals+=list(groups(allrows,'paired',a,'P'))
    intervals=list(oneout(main['items'],a))
    for f in ('rank','area','donor'):
        print('without',f,[(k,min((t[k],t['without'])for t in intervals if t['field']==f))for k in 'PW'])
    for line in totals:
        if line['group']=='Room'and line['label']in ('common','paired'):
            print(line['label'],line['name'],line['reference'],line['pairs'],line['hp'],line['base_dead'],line['new_dead'],line['base_used'],line['new_used'])
    issues=[]
    for row in allrows:
        if row['fast'] and not row['retest']:continue
        t={k:row[k]for k in ('source','j','rank','area','fast','done','retest')}
        t['status']=' '.join(k+'='+v for k,v in row['status'].items())
        for arm in ('P',a):
            for field in ('wall','cpu'):
                t[arm+'_'+field]=row.get(arm,{}).get(field,'')
                t[arm+'_'+field+'2']=row.get('second',{}).get(arm,{}).get(field,'')
        t.update(ratio=row.get('ratio',''),ratio2=row.get('ratio2',''),stable=row.get('stable',''))
        issues.append(t)
    facts=[optics(x,a)for x in (main,extra)]
    csv8(D/'PAIRS-BY-GROUP.csv',totals)
    csv8(D/'SENSITIVITY.csv',intervals)
    if issues:csv8(D/'RETEST.csv',issues)
    save(D/'DIAGNOSTICS.json',facts)
    print('issues and repeats',len(issues),facts[1]['anomalies'][:12],timestamp())
if __name__=='__main__':run()
