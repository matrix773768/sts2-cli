"""Readouts from the locked predictions. Only resample worlds, never fights."""
from pathlib import Path
from statistics import fmean,median,variance
from collections import defaultdict,Counter
from itertools import combinations,product
import math,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.with_name('outer-replay-7')))
from metrics7 import paired,groups,mean
MODELS=('V7','V999','V999-T','resource','N2')
VERSUS=(('V999','V7'),('V999-T','V999'),('V999-T','V7'),('V999','N2'),('N2','V7'))+tuple(
    (a,b) for a in MODELS for b in ('history','resource') if a!=b)
def sgn(x):
    return int(x>0)-int(x<0)
def argmin(v):
    return min(range(len(v)),key=v.__getitem__)
def direction(v,w):
    return fmean(.5+.5*sgn(v[i]-v[j])*sgn(w[i]-w[j]) for i,j in combinations(range(len(v)),2))
def matrix(b):
    t=b['t']
    x=[[r['net'] for r in b['rows'] if r['a']==j] for j in range(len(t['moves']))]
    assert all(len(v)==t['n'] for v in x)
    return x
def values(b):
    return list(map(fmean,matrix(b)))
def metadata(t,u):
    return dict(id=t['id'],seed=t['seed'],act=u['act'],region=u['region'],enemy=t['enemy'],
        tier=t['enemy'].split('_')[-1],n=t['n'],deck=len(u['start']['deck']),floor=u['start']['floor'])
def key(t):
    return t['id'],t['enemy']
def winloss(row,col):
    data=paired(row,col)
    if not row:return data
    by={s:mean(mean(v[col] for v in vs) for vs in groups(z,['act']).values())
        for (s,),z in groups(row,['seed']).items()}
    p=max(by,key=by.get)
    return dict(data,best=p,without_best=mean(v for k,v in by.items() if k!=p))
def partitions(rows):
    yield 'all',rows
    for k in ['tier','region','act','bucket','both','novel']:
        for (v,),b in groups(rows,[k]).items():
            yield k+'='+str(v),b
def wavg(rows,k):
    return mean(mean(mean(v[k] for v in vs) for vs in groups(z,['act']).values())
        for z in groups(rows,['seed']).values())

def normal(g,blocks,locked,catalog,alt,novel):
    rows=[]
    choices=[]
    coverage=Counter(x['t']['id'] for x in blocks)
    for b in blocks:
        t=b['t']
        u=catalog[t['id']]
        r=locked[(g,*key(t))]
        hist=u['menus'][0]['history']
        chosen=dict(r['choice'],history=hist)
        y=values(b)
        dead=[fmean(1-v['won'] for v in b['rows'] if v['a']==i) for i in range(4)]
        peer=alt.get(key(t))
        z=values(peer) if peer else None
        bucket='dead' if min(dead)==1 else 'won' if max(dead)==0 else 'mixed'
        meta=dict(panel=g,**metadata(t,u),both=coverage[t['id']]==2,novel=t['id'] in novel,bucket=bucket)
        skip=y[3]<min(y[:3])
        for a,i in chosen.items():
            pred=[v[0] for v in r['p'][a]] if a!='history' else None
            j=argmin(pred[:3]) if pred else None
            choices.append(dict(**meta,arm=a,choice=i,hist=hist,loss=y[i],death=dead[i],direction=direction(pred,y) if pred else None,
                y=y,p=pred,skip=int(i==3),all_take=int(max(pred[:3])<pred[3]) if pred else None,
                predict_take_gain=pred[3]-pred[j] if pred else None,actual_take_gain=y[3]-y[j] if pred else None,
                strict=skip,miss=int(skip and i!=3),cost=(y[i]-y[3]) if skip else 0.,
                peer_strict=(z[3]<min(z[:3])) if z else None,peer_gap=(z[i]-z[3]) if z else None,
                stable=bool(z and skip and z[3]<min(z[:3])),samekey=direction(y,z) if z else None,
                tied=sum(y[k]==y[j] for k,j in combinations(range(4),2))/6,
                first=int(z is not None and y.count(min(y))==z.count(min(z))==1 and argmin(y)==argmin(z)) if z else None))
        for a,c in VERSUS:
            i,j=chosen[a],chosen[c]
            rows.append(dict(**meta,arm=a,control=c,i=i,j=j,delta=y[j]-y[i],changed=int(i!=j),
                death_change=dead[i]-dead[j],loss=y[i],control_loss=y[j],death=dead[i],control_death=dead[j]))
    return rows,choices

def contrasts(rows):
    for (g,a,b),seq in groups(rows,['panel','arm','control']).items():
        for scope,x in partitions(seq):
            m=winloss(x,'delta')
            d=paired(x,'death_change')
            yield dict(panel=g,arm=a,control=b,scope=scope,cells=len(x),**m,
                death_change=d['delta'],death_lo=d['lo'],death_hi=d['hi'],
                **{k:wavg(x,k) for k in ('changed','loss','control_loss','death','control_death')})

def preference(rows):
    for (g,a),seq in groups(rows,['panel','arm']).items():
        strata=list(partitions(seq))
        for label,p in [('small',lambda r:r['deck']<=15),('medium',lambda r:16<=r['deck']<=22),
                        ('large',lambda r:r['deck']>22),('early',lambda r:r['floor']<=8)]:
            if any(map(p,seq)):
                strata.append((label,list(filter(p,seq))))
        for scope,x in strata:
            y=[r for r in x if r['strict']]
            z=[r for r in x if r['stable']]
            yield dict(panel=g,arm=a,scope=scope,n=len(x),skipped=sum(r['skip'] for r in x),
                strict=len(y),miss=sum(r['miss'] for r in x),replicated=len(z),miss_both=sum(1-r['skip'] for r in z),
                conditional_mean=mean(r['cost'] for r in y),replica_cost=mean(r['peer_gap'] for r in y),
                **{k:wavg(x,k) for k in ('skip','all_take','predict_take_gain','actual_take_gain','cost','direction','tied','samekey','first')})

def calibration(g,blocks,locked,catalog):
    for b in blocks:
        t=b['t']
        u=catalog[t['id']]
        r=locked[(g,*key(t))]
        for a,p in r['p'].items():
            if (a in ('V999','V999-T'))!=(g=='cal'):continue
            for j,v in enumerate(matrix(b)):
                mu,var=p[j]
                m=fmean(v)
                sv=variance(v)
                yield dict(panel=g,**metadata(t,u),arm=a,option=j,mu=mu,var=var,observed=m,svar=sv,
                    noise=sv/len(v),bias=mu-m,mae=abs(mu-m),mse=(mu-m)**2,cal_error=var-sv,
                    second_error=(mu**2+var)-fmean(x*x for x in v),replica=fmean(v[::2])-fmean(v[1::2]))
def calibration_table(rows):
    for (g,a),group in groups(rows,['panel','arm']).items():
        for scope,x in [('all',group)]+[(f'Q{i+1}',q) for i,q in enumerate(
                np.array_split(sorted(group,key=lambda r:r['var']),4)) if len(q)]:
            avg=lambda k:fmean(r[k] for r in x)
            yield dict(panel=g,arm=a,scope=scope,actions=len(x),worlds=len({r['seed'] for r in x}),
                mean=avg('mu'),observed=avg('observed'),mae=avg('mae'),bias=avg('bias'),rmse=math.sqrt(avg('mse')),
                noise_rmse=math.sqrt(avg('noise')),excess_mse=avg('mse')-avg('noise'),
                variance=avg('var'),sample_var=avg('svar'),var_bias=avg('cal_error'),
                ratio=avg('var')/avg('svar') if avg('svar')>0 else None,
                second_rmse=math.sqrt(fmean(v['second_error']**2 for v in x)))
def pooled(g,blocks,locked,catalog):
    for (name,),bucket in groups([dict(id=b['t']['id'],b=b) for b in blocks],['id']).items():
        if len(bucket)!=2:continue
        elite,boss=sorted([v['b'] for v in bucket],key=lambda b:b['t']['enemy'].endswith('_BOSS'))
        te,tb=elite['t'],boss['t']
        e,q=[locked[(g,*key(t))] for t in [te,tb]]
        u=catalog[name]
        y=[(x+z)/2 for x,z in zip(values(elite),values(boss))]
        hist=u['menus'][0]['history']
        for arm in MODELS:
            i,j=e['choice'][arm],q['choice'][arm]
            p=[[v[0] for v in w['p'][arm]] for w in (e,q)]
            a=argmin([x+z for x,z in zip(*p)])
            yield dict(panel=g,seed=u['seed'],act=u['act'],id=name,arm=arm,elite=i,boss=j,pick=a,
                conflict=int(i!=j),agrees_elite=int(a==i),agrees_boss=int(a==j),other=int(a!=i and a!=j),
                predicted_elite_gap=p[0][j]-p[0][i],predicted_boss_gap=p[1][i]-p[1][j],
                loss=y[a],elite_loss=y[i],boss_loss=y[j],original=y[hist],vs_history=y[hist]-y[a],
                vs_elite=y[i]-y[a],vs_boss=y[j]-y[a])
def pooled_summary(rows):
    for (g,a),x in groups(rows,['panel','arm']).items():
        y=[r for r in x if r['conflict']]
        yield dict(panel=g,arm=a,menus=len(x),conflicts=len(y),**winloss(x,'vs_history'),
           **{k:wavg(x,k) for k in ('loss','elite_loss','boss_loss','original','vs_elite','vs_boss')},
           **{k:mean(r[k] for r in y) for k in ('agrees_elite','agrees_boss','other','predicted_elite_gap','predicted_boss_gap')})

def pair_grid(g,b,locked,catalog):
    t=b['t']
    u=catalog[t['id']]
    assert t['moves']==[list(x) for x in product(range(4),repeat=2)]
    v=np.asarray(matrix(b)).reshape(4,4,-1)
    A,B=np.split(v,2,axis=2)
    def interaction(a):
        return a[:3,:3]-a[:3,3,None]-a[None,3,:3]+a[3,3]
    x,y=[interaction(z).mean(axis=2) for z in (A,B)]
    r=locked[(g,*key(t))]
    pred={k:interaction(np.asarray(p)[:,0].reshape(4,4)) for k,p in r['p'].items()}
    for i,j in product(range(3),repeat=2):
        yield dict(panel=g,**metadata(t,u),i=i,j=j,card1=u['menus'][0]['offers'][i][0],
            card2=u['menus'][1]['offers'][j][0],A=float(x[i,j]),B=float(y[i,j]),
            same=.5+.5*sgn(float(x[i,j]))*sgn(float(y[i,j])),
            **{a:float(w[i,j]) for a,w in pred.items()},
            **{a+'_agree':.5+.5*sgn(float(w[i,j]))*sgn(float(x[i,j]+y[i,j])) for a,w in pred.items()})

def dual_diagnostics(obs,lookup,catalog):
    # Secondary only. H8, N8 and repeat N8 have independent keys. Never rate a selected
    # minimum on the labels that selected it.
    paired_cells=[]
    tables=[]
    n={key(b['t']):b for b in obs['confirm']}
    peers={key(b['t']):b for b in obs.get('repeat',[])}
    for b in obs['cal']+obs.get('cal_ext',[]):
        t=b['t']
        u=catalog[t['id']]
        k=key(t)
        if k not in n:continue
        h,v=values(b),values(n[k])
        p=lookup[('confirm',*k)]
        m=[u['menus'][0]['history']]
        i=p['choice']['V999']
        j=p['choice']['V7']
        w=values(peers[k]) if k in peers else None
        hmin=[a for a,d in enumerate(h) if d==min(h)]
        selected=fmean(v[z] for z in hmin)
        meta=metadata(t,u)
        paired_cells.append(dict(**meta,cohort=t['g'],H=h,N=v,history=m[0],H_ties=len(hmin),H_choose=hmin,
            H_on_N_vs_mean=fmean(v)-selected,H_on_N_vs_history=v[m[0]]-selected,
            H_on_N_vs_N=fmean(v[a] for a in range(4) if w[a]==min(w))-selected if w else None,
            H_on_N_vs_model=v[i]-selected,N_agree=direction(v,h),H_model_gain=fmean(h)-h[i],
            H_V999_vs_V7=h[j]-h[i],N_V999_vs_V7=v[j]-v[i],H_vs_history=h[m[0]]-h[i],
            H_direction=direction([s[0] for s in p['p']['V999']],h)))
    for scope,rows in [('all',paired_cells),('initial',[r for r in paired_cells if r['cohort']=='cal'])]+[
                (k[0],v) for k,v in groups(paired_cells,['tier']).items()]:
        for metric in ('H_on_N_vs_mean','H_on_N_vs_history','H_on_N_vs_N','H_on_N_vs_model',
                       'N_agree','H_model_gain','H_V999_vs_V7','N_V999_vs_V7','H_vs_history','H_direction'):
            x=[r for r in rows if r[metric] is not None]
            if x:
                tables.append(dict(scope=scope,metric=metric,cells=len(x),**winloss(x,metric)))
    return paired_cells,tables

def direct_checks(obs,catalog,lookup):
    """Post-hoc. Lock H8 once, change only the N8 readout. Cross-fit N control."""
    n,p,h=[{key(b['t']):b for b in seq} for seq in (
        obs['confirm'],obs['repeat'],obs['cal']+obs['cal_ext'])]
    rows=[]
    for k in sorted(set(n)&set(p)&set(h)):
        t=h[k]['t']
        u=catalog[t['id']]
        assert t['moves']==n[k]['t']['moves']==p[k]['t']['moves']
        scores=values(h[k])
        def selected(criterion,labels):
            return fmean(y for v,y in zip(criterion,labels) if v==min(criterion))
        for panel,credit,control in [('confirm',n,p),('repeat',p,n)]:
            y=values(credit[k])
            other=values(control[k])
            pred=lookup[('confirm',*k)]['choice']
            chosen=selected(scores,y)
            deaths=[1-fmean(r['won'] for r in credit[k]['rows'] if r['a']==a) for a in range(4)]
            rows.append(dict(panel=panel,**metadata(t,u),vs_mean=fmean(y)-chosen,
                vs_history=y[u['menus'][0]['history']]-chosen,vs_N=selected(other,y)-chosen,
                vs_V999=y[pred['V999']]-chosen,vs_V7=y[pred['V7']]-chosen,
                death_history=selected(scores,deaths)-deaths[u['menus'][0]['history']],
                death_N=selected(scores,deaths)-selected(other,deaths)))
    for i,name in enumerate(['confirm','repeat','pooled']):
        section=[r for r in rows if i==2 or r['panel']==name]
        for scope,part in [('all',section)]+[(k[0],v) for k,v in groups(section,['tier']).items()]:
            for m in ('vs_mean','vs_history','vs_N','vs_V999','vs_V7','death_history','death_N'):
                yield dict(panel=name,scope=scope,metric=m,cells=len(part)//(1+(i==2)),**winloss(part,m))

def rounding(obs,lookup,catalog):
    rows=[]
    for b in obs['confirm']:
        t=b['t']
        y=values(b)
        p=lookup[('confirm',*key(t))]
        for a in MODELS:
            mu=[r[0] for r in p['p'][a]]
            original=p['choice'][a]
            j=next(i for i,v in enumerate(mu) if v-min(mu)<=.001)
            rows.append(dict(**metadata(t,catalog[t['id']]),arm=a,locked=original,epsilon_pick=j,
                            changed=int(j!=original),locked_minus_round=y[original]-y[j]))
    return rows

def summarise(obs,locked,catalog,known):
    """Only N on unseen worlds determines the primary. H predictions use H for calibration."""
    lookup={(b['t']['g'],*key(b['t'])):b for b in locked}
    table={g:{key(b['t']):b for b in seq} for g,seq in obs.items()}
    rows=[]
    choices=[]
    cal=[]
    both=[]
    pair=[]
    for g in ('confirm','late','repeat','cal','pair_train','pair_held'):
        if g not in obs:continue
        blocks=obs[g]
        if g.startswith('pair_'):
            for b in blocks:
                pair.extend(pair_grid(g,b,lookup,catalog))
            continue
        cal.extend(calibration(g,blocks,lookup,catalog))
        if g=='cal':continue
        extra=table.get({'confirm':'repeat','repeat':'confirm'}.get(g),{})
        v,w=normal(g,blocks,lookup,catalog,extra,set(catalog)-set(known))
        rows.extend(v)
        choices.extend(w)
        both.extend(pooled(g,blocks,lookup,catalog))
    result=dict(choices=choices,deltas=rows,paired=list(contrasts(rows)),preference=list(preference(choices)),
        calibration=cal,variance=list(calibration_table(cal)),joint=both,pooled=list(pooled_summary(both)))
    result['rounding']=rounding(obs,lookup,catalog)
    if 'cal' in obs:
        result['dual'],result['dual_summary']=dual_diagnostics(obs,lookup,catalog)
    if 'cal_ext' in obs:
        if 'repeat' in obs:
            result['direct_checks']=list(direct_checks(obs,catalog,lookup))
        merged=obs['cal']+obs['cal_ext']
        ext={('cal',*key(b['t'])):lookup[('confirm',*key(b['t']))] for b in merged}
        result['extended_variance']=list(calibration_table(list(calibration('cal',merged,ext,catalog))))
    if pair:
        result['pairs']=pair
    return result

def historical(regression,locked,obs):
    all_pred={key(x['t']):x for x in locked if x['t']['g']=='targetA'}
    runs=[{key(b['t']):b for b in obs[g]} for g in ('targetA','targetB')]
    for u in regression['cases']:
        if not all(u['skip']):continue
        k=key(u)
        r=all_pred[k]
        hp=[values(idx[k]) if k in idx else None for idx in runs]
        yield dict(id=u['id'],enemy=u['enemy'],offers=u['offers'],history=u['history'],
              prior=u['prior']['progress'],N_A=u['n'][0],N_B=u['n'][1],H_A=hp[0],H_B=hp[1],**r['choice'])

def bins(data,catalog):
    for key_name,rows in groups(data,['g','act','region','origin','kind']).items():
        yield dict(zip(('group','act','region','origin','kind'),key_name),worlds=len(set(v['seed'] for v in rows)),
             ids=len(set(v['id'] for v in rows)),states=len(set(v['state'] for v in rows)),rows=len(rows),
             deaths=sum(v['H']==999 for v in rows),negative=sum(v['H']<0 for v in rows))
