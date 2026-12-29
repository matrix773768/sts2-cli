"""Paired descriptive inference, donor is the resampling unit. No early looks at held outcomes."""
from quality_d2 import *
import numpy as np
from functools import lru_cache
@lru_cache(None)
def draws(cells):
    rng=np.random.default_rng(52927)
    a=np.arange(len(cells));c=np.array(cells)
    return np.concatenate([rng.choice(a[c==v],(10000,(c==v).sum()))for v in sorted(set(cells))],1)
def estimate(z,metric):
    groups=groupby(z,'cell','donor');cells=tuple(k[0] for k in groups)
    sums=np.array([sum(float(v[metric])for v in a if v[metric]!='')for a in groups.values()])
    cnt=np.array([sum(v[metric]!=''for v in a)for a in groups.values()])
    if not cnt.sum():return ['',0,'','']
    m=draws(cells)
    a=sums[m].sum(axis=1);b=cnt[m].sum(axis=1)
    left,right=np.quantile(a[b!=0]/b[b!=0],[.025,.975])
    return [float(sums.sum()/cnt.sum()),int(cnt.sum()),float(left),float(right)]
def pct(x,p):return float(np.quantile(x,p))
def intervals(z,which,metrics,out):
    for k in metrics:
        mu,n,lo,hi=estimate(z,k)
        out.append(dict(series=which,metric=k,pairs=n,donors=len(set(r['donor']for r in z)),mean=mu,low=lo,high=hi))
def combat(ci):
    data=table(DOC/'FULL.csv');rows=[];pairs=[]
    for (name,),v in groupby(data,'name').items():
        for arm in ('ALL','M','H'):
            selected=[a for a in v if arm=='ALL'or a['arm']==arm]
            a=[r for r in selected if r['status']=='FULL']
            if not a:continue
            time=[int(r['ns'])/1e6 for r in a]
            rows.append(dict(name=name,arm=arm,n=len(selected),completed=len(a),wins=sum(int(r['won'])for r in a),hp=avg(int(r['hp'])for r in a),
               drink=avg(int(r['drink'])for r in a),discard=avg(int(r['discard'])for r in a),ms=avg(time),p95=pct(time,.95)))
    for k,rs in groupby(data,'id').items():
        e={r['name']:r for r in rs}
        for x,y in [('test','b'),('fixed','b'),('test','fixed'),('test','P'),('b','P')]:
            a,b=e[x],e[y]
            if a['status']!=b['status']or a['status']!='FULL':continue
            both=int(int(a['won'])and int(b['won']))
            d=lambda k:int(a[k])-int(b[k])
            pairs.append(dict(id=k[0],donor=a['donor'],cell=a['cell'],arm=a['arm'],enc=a['enc'],comparison=x+'-'+y,win=d('won'),
              hp=d('hp'),utility=d('hp')+48*d('won'),joint=both,paid=d('paid')if both else'',drink=d('drink'),different=int(a['tape']!=b['tape'])))
    for (key,),v in groupby(pairs,'comparison').items():
        for arm in ['ALL','H','M']:
            z=[q for q in v if arm=='ALL'or q['arm']==arm]
            if z:intervals(z,key+'_'+arm,('win','hp','utility','paid','drink'),ci)
    export('COMBAT.csv',rows);export('PAIR.csv',pairs)
def timing():
    rows=[]
    for s in ('PILOT_CLOCK','PILOT_MATCH','CONFIRM_CLOCK','FIXED_CLOCK'):
        data=table(DOC/(s+'.csv'))
        for (arm,name),v in groupby(data,'arm','var').items():
            matches={(r['key'],r['rep']):r for r in data if r['var']=='b'and r['arm']==arm}
            t=[int(r['ns'])/1e6 for r in v];wall=[int(r['whole'])/1e6 for r in v]
            pairs=[matches[(r['key'],r['rep'])]for r in v]
            rows.append(dict(stage=s,arm=arm,variant=name,n=len(t),roots=len(set(r['key']for r in v)),
                mean_ms=avg(t),median_ms=stat.median(t),p95_ms=pct(t,.95),max_ms=max(t),ratio=sum(t)*1e6/sum(int(b['ns'])for b in pairs),
                wall_ms=avg(wall),wall_ratio=sum(wall)*1e6/sum(int(b['whole'])for b in pairs)))
    export('TIMING.csv',[r for r in rows if r['stage']!='FIXED_CLOCK'])
    export('FIXED_TIMING.csv',[r for r in rows if r['stage']=='FIXED_CLOCK'])
def root_tables(ci):
    rows=[];distribution=[]
    for group in ['pilot','confirm']:
        p=group.upper()
        a=table(DOC/(p+'_POINTS.csv'))
        if p=='PILOT':a+=table(DOC/'PILOT_LIMIT.csv')
        for (arm,unit,variant),v in groupby(a,'arm','unit','variant').items():
            b=[t for t in v if int(t['paired'])]
            sm=lambda k:sum(int(t[k])for t in v)
            mean=lambda k:avg(float(t[k])for t in v)
            row=dict(group=group,arm=arm,unit=unit,variant=variant,n=len(v),ok=len(b),
                **{k:sm(k)for k in ['preChange','postChange','swapped','shadowChange','menuChange','unsafe','laws','cuts','focusM']},
                menuSize=mean('n'),**{k:mean(k)for k in ['D1','D2','D3','nextD','term','unopened','Hgap','Mgap','est','reopen','opened','nodes','menuCount']})
            for k in ['dPre','dPost','riskGain','headroom','adv','win','dShadow','staticGain']:
                x=[float(t[k])for t in b if t[k]!=''];row[k]=avg(x)if x else''
            rows.append(row)
            if p=='CONFIRM'and variant in ['b','fixed','test','focus']and b:
                intervals(b,f'{variant}_{arm}_{unit}',('dPre','dPost','adv','win','riskGain','headroom'),ci)
        variants=[('b','shift'),('test','changed')]if group=='confirm'else[
              ('b','shift'),('pair','pair_shift'),('local','local_shift'),('half_open','half_shift'),('even','even_shift')]
        for r in indices(group):
            if r['arm']!='H':continue
            for method,other in variants:
                x,y=(trial_at(r,c)['trace']for c in [method,other])
                m=x['menu'];t=y['menu'];assert [a[0:2]for a in m]==[a[0:2]for a in t]
                delta=[(a[2]-b[2])/1e3 for a,b in zip(m,t)]
                spread=[abs(v-u)for i,u in enumerate(delta)for v in delta[i+1:]]
                g=[abs(a[2]-a[3])/1000 for a in m]
                share=x.get('share');share=share[0]if share else [0]*32
                distribution.append(dict(**r,group=group,variant=method,pre=int(x['pre']!=y['pre']),post=int(x['post']!=y['post']),
                    quote=avg(map(abs,delta)),pairMAE=avg(spread)if spread else'',max=max(map(abs,delta)),
                    move=avg(g),topShift=g[x['pre']],sumAtoms=x['work'][4],sumExpected=x['work'][18],sumReal=x['work'][17],
                    endQuotes=x['work'][13],tries=share[13],hit=share[14],added=x['counter'][1],cuts=x['counter'][0],abort=x['counter'][2]))
    for (group,),v in groupby(distribution,'group').items():
        if group=='pilot':continue
        paired=[]
        for _,tw in groupby(v,'key').items():
            x,y=sorted(tw,key=lambda q:q['variant'])
            assert x['variant']=='b'and y['variant']=='test'
            paired.append(dict(cell=x['cell'],donor=x['donor'],**{k:y[k]-x[k]if x[k]!=''else''for k in ('pre','post','quote','pairMAE','topShift','move')}))
        intervals(paired,'shift_test-b',('pre','post','quote','pairMAE','topShift','move'),ci)
    export('SENSITIVITY.csv',distribution);export('SUMMARY.csv',rows)
if __name__=='__main__':
    ci=[];combat(ci);timing();root_tables(ci);export('INTERVALS.csv',ci)
