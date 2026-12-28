"""Donor-cluster paired analysis. Gains are baseline minus candidate HP."""
from target2 import *
from statistics import median
from random import Random
def pct(values,p):
    data=sorted(values);return data[max(0,math.ceil(len(data)*p)-1)]
def boot(g,seed='tree-2',reps=10000):
    if not g:return {}
    n=len(g); u=[g[k] for k in sorted(g)]
    rng=Random(number('cluster',seed,n))
    nxt=rng.random
    take=range(n)
    qs=sorted(sum(u[int(nxt()*n)]for _ in take)/n for i in range(reps))
    best=max(g,key=g.__getitem__);worst=min(g,key=g.__getitem__)
    return dict(donors=n,gain=fmean(u),median=median(u),ci025=qs[reps//40-1],ci975=qs[reps-reps//40-1],
                drop=(sum(u)-max(u))/(n-1)if n>1 else '',best=best,best_gain=g[best],worst=worst,worst_gain=g[worst],
                help=sum(v>0 for v in u),hurt=sum(v<0 for v in u),neutral=sum(v==0 for v in u))
def paired_rows(data,donor,reference,arm):
    runs={}
    for side in [reference,arm]:
        xx=data[side]
        runs[side]={(r['rank'],r['shift']):r for r in xx}
        assert len(xx)==len(runs[side])
    m=runs[reference];n=runs[arm]
    assert m.keys()==n.keys()
    d=defaultdict(list)
    for y in m:
        assert m[y]['key']==n[y]['key']
        d[donor[y[0]]].append((m[y],n[y]))
    records=[]
    for k,rs in d.items():
        delta=[r['paid']-s['paid']for r,s in rs]
        records.append(dict(donor=k,ranks=' '.join(dict.fromkeys(r['rank']for r,s in rs)),pairs=len(rs),
            a=fmean(r['paid']for r,s in rs),b=fmean(s['paid']for r,s in rs),gain=fmean(delta),
            pots_a=fmean(r['pots']for r,s in rs),pots_b=fmean(s['pots']for r,s in rs),
            worst_pair=min(delta),best_pair=max(delta),better=sum(g>0 for g in delta),worse=sum(g<0 for g in delta),
            initial_flip=sum((r['word'],r['len'])!=(s['word'],s['len'])for r,s in rs)))
    return records
def describe(rows):
    q=boot({r['donor']:r['gain']for r in rows})
    return dict(inputs=sum(len(r['ranks'].split())for r in rows),pairs=sum(r['pairs']for r in rows),a=fmean(r['a']for r in rows),b=fmean(r['b']for r in rows),
        **q,**{k:sum(r[k]for r in rows)for k in ('better','worse','initial_flip')},worst_pair=min(r['worst_pair']for r in rows),
        best_pair=max(r['best_pair'] for r in rows),pots_a=fmean(r['pots_a']for r in rows),pots_b=fmean(r['pots_b']for r in rows))
def timing(z):
    return dict(ms=fmean(r['wall']for r in z),p50_ms=median(r['wall']for r in z),p90_ms=pct([r['wall']for r in z],.90),
                 p95_ms=pct([r['wall']for r in z],.95),max_ms=max(r['wall']for r in z),slow=max(z,key=lambda r:r['wall'])['rank'],
                 cpu_ms=fmean(r['cpu']for r in z),core_ms=fmean(r['core']for r in z),mean_steps=fmean(r['n']for r in z))
def write(eng,donor,refs,name,rooms=('Normal','Weak'),extra=()):
    data=[];summary=[]
    for room in rooms:
        ab=join(eng,extra=extra,room=room)
        for ref in refs:
            for k,z in ab.items():
                if ref==k and ref!=refs[0]:continue
                head=dict(room=room,reference=ref,arm=k)
                rows=paired_rows(ab,donor,ref,k)
                rec=dict(**head,**describe(rows),**timing(z))
                if room=='Normal' and ref==refs[0]:
                    print(k,*[round(rec[b],3)for b in ['b','gain','ci025','ci975','drop','worst_gain','ms']],rec['initial_flip'])
                summary.append(rec)
                data.extend(head|v for v in rows)
    if name!='no':
        table(name+'.csv',summary);table(name+'-PAIRS.csv',data)
    return summary
def first():write('range0',{r['rank']:r['donor'] for r in rootset()},['D1','F4a','F4'],'RANGE')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
