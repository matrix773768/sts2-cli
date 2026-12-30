"""Small outputs and clustered estimates. Resample complete donors, then take the ratio."""
from envcx import *
from statistics import mean
import numpy as np
from collections import defaultdict
def groupby(rows,key):
    z=defaultdict(list)
    for q in rows:z[key(q)].append(q)
    return z
def avg(rows,k):return mean(a[k]for a in rows)
def stats(rows,fields):return {k:avg(rows,k)for k in fields.split()}
def report(name,rows):
    reduced=[{k:round(v,8)if isinstance(v,float)else v for k,v in t.items()}for t in rows]
    export(name+'.csv',reduced)
@lru_cache(16)
def resamples(k):
    gen=np.random.default_rng(46230)
    return gen.integers(k,size=(8192,k))
def paired(rows,field):
    groups=groupby(rows,lambda r:r['donor'])
    n=len(groups);assert n
    y=np.array([sum(a[field]for a in groups[k])for k in sorted(groups)],float)
    z=np.array([len(groups[k])for k in sorted(groups)],float)
    ix=resamples(n)
    v=y[ix].sum(axis=1)/z[ix].sum(axis=1)
    loo=(y.sum()-y)/(z.sum()-z) if n>1 else y/z
    return dict(n=len(rows),worlds=n,avg=float(y.sum()/z.sum()),equal=float(np.mean(y/z)),
      low=float(np.quantile(v,.025)),high=float(np.quantile(v,.975)),drop_min=float(min(loo)),drop_max=float(max(loo)))
def pairs_for(data,measure,method,ref):
    u=[]
    for k,rr in groupby(data,lambda r:r['key']).items():
        d={r['m']:r for r in rr}
        if method not in d or ref not in d:continue
        u.append(dict(donor=rr[0]['donor'],delta=d[method][measure]-d[ref][measure]))
    return paired(u,'delta')
def rows(g,key):
    return get('counts/'+g+'.gz')[key]
def header():
    totals=[];hist=[];allrows=[]
    for g in ['e','t','h']:
        x=get(f'counts/{g}.gz');v=x['rows'];allrows.extend(v)
        for cell,t in [('all',v)]+list(groupby(v,lambda r:r['cell']).items()):
            totals.append(dict(group=g,cell=cell,n=len(t),pairs=sum(a['pair']for a in t),worlds=len({a['donor']for a in t if a['pair']}),
                complete=sum(a['full']for a in t),ms=avg(t,'ms'),
                **{'k'+str(k):sum(a['k']>=k for a in t)for k in [1,2,3,4,8,16,32]},
                **{k:sum(a[k]for a in t)for k in ['live','empty','terminal','groups','menus','flips','smallflip']}))
        for m,b in groupby(x['replay'],lambda a:a['m']).items():
            hist.append(dict(group=g,m=m,n=len(b)//4,**stats(b,'abs miss regret over')))
    report('CENSUS',totals);report('HISTORY',hist);report('SOURCES',allrows)
def result(tag):
    import gzip
    return orjson.loads(gzip.decompress((OUT/'results'/(tag+'.gz')).read_bytes()))
def main():
    header()
    prices=[];ci=[];fixed=[];reliability=[];motion=[];general=[]
    for label in ['second','locked']:
        z=result(label)
        a=z['dense'];g=z['g']
        for j,k in enumerate(['deepen','reselect','recursive']):
            motion.append(dict(g=g,cause=k,rows=len(z['motion']),weighted_mean=sum(v[j]*v[3]for v in z['motion'])/sum(v[3]for v in z['motion']),
              mean_abs=sum(abs(v[j])*v[3]for v in z['motion'])/sum(v[3]for v in z['motion'])))
        meta=rows(g,'rows');available={q['key']:q for q in meta}
        for k in sorted({q['k']for q in a}):
            part=[v for v in a if v['k']==k]
            comparable=[]
            for scope,ok in [('reached',k),('fixed4',4),('fixed32',32),('all',0),('closed',k),('strata',k)]:
                if scope=='fixed4' and k>4:continue
                if scope in ('closed','strata') and k!=3:continue
                eligible=[v for v in part if available[v['key']]['k']>=ok and
                          (scope not in ('closed','strata')or v['closed']==int(scope=='closed'))]
                for m,t in sorted(groupby(eligible,lambda q:q['m']).items()):
                    by=[]
                    for key,rr in groupby(t,lambda y:y['key']).items():
                        by.append(dict(g=g,key=key,donor=rr[0]['donor'],cell=rr[0]['cell'],m=m,k=k,
                           **stats(rr,'actual mass mae bias big contribution regret miss changed small smallreg smallok')))
                    um=avg(by,'small')
                    prices.append(dict(g=g,scope=scope,k=k,m=m,n=len(by),worlds=len({v['donor']for v in by}),arms=len(t),
                      **stats(by,'actual mass mae bias big contribution regret miss changed small'),
                      small_cost=avg(by,'smallreg')/um if um else '',small_hit=avg(by,'smallok')/um if um else ''))
                    if scope=='reached':
                        comparable+=by
                        if k==3 and g=='h'and m in ['V4','fit','V3','V4D','V2','V0']:fixed+=by
            if k!=3:continue
            for m,ref in [('V4','fit'),('V4','mean'),('V4','V0'),('V4','V3'),('V4D','V4'),('V4','shuffleV4'),('V3','V2'),('V3','rot3'),('V3','nomap'),('V1','V0'),('V2','V1'),('V4','maskV4'),('V4D','noaux'),('V4_3701','fit'),('V4_6419','fit')]:
                for field in (['mae']if 'noaux'in (m,ref)else ['mae','regret']):
                    ci.append(dict(g=g,scope='reached',m=m,ref=ref,field=field,**pairs_for(comparable,field,m,ref)))
            for m,ref,crit in [('V4','shuffleV4','act_control'),('V3','rot3','valid'),('V4D','shuffleV4D','act_control')]:
                subset=[v for v in part if v['both']and v[crit]and v['m']in (m,ref)]
                a2=[dict(key=key,donor=q[0]['donor'],m=model,**stats(q,'mae regret'))
                     for (key,model),q in groupby(subset,lambda v:(v['key'],v['m'])).items()]
                for f in ('mae','regret'):ci.append(dict(g=g,scope=crit,m=m,ref=ref,field=f,**pairs_for(a2,f,m,ref)))
        wt=[q for q in z['witness']if q[3]=='V4']
        for lo,hi in [(0,1),(1,3),(3,8),(8,16),(16,1.e8)]:
            sg=[x for x in wt if lo<=abs(x[4])<hi]
            if not sg:continue
            den=sum(x[11]for x in sg)
            reliability.append(dict(g=g,low=lo,high=hi,n=len(sg),fraction=den/sum(x[11]for x in wt),
                 err=sum(x[11]*abs(x[4]+x[5]-x[6])for x in sg)/den,base=sum(x[11]*abs(x[5]-x[6])for x in sg)/den,
                 wrong=sum(x[11]*int(x[4]*(x[6]-x[5])<0)for x in sg)/den))
        for (k,m,d),sr in groupby(z['sparse'],lambda y:(y[2],y[3],y[4])).items():
            if '_'in m:continue
            sub=[dict(zip(z['fields'],s))for s in sr]
            general.append(dict(g=g,k=k,m=m,dest=d,n=len(sub)//4,**stats(sub,'abs regret miss changed actual p'),
                proxy=avg(sub,'g'),shallow=avg(sub,'shallow'),deep=avg(sub,'deep')))
        del z
    report('PREDICT',prices);report('UNCERTAINTY',ci);report('TARGET',fixed);report('CALIBRATE',reliability)
    report('DECOMPOSE',motion);report('H48',general)
    for v in prices:
        if v['g']=='h'and v['scope']=='reached'and v['k']==3:info(v['m'],v['n'],round(v['mae'],4),round(v['regret'],4))
if __name__=='__main__':main()
