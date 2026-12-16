"""Paired evidence, no search or fit. Raw HP is always the scoring currency."""
from rp_plan9 import MODELS9,RULES
from metrics7 import mean,groups,paired,PAIRS
from collections import defaultdict,Counter
from statistics import fmean,variance
from itertools import product
from math import sqrt
import numpy as np

HIGH=('V999','M999','M999-N','M999-P')
MODELS=MODELS9
BASE='history'
MAIN=('M999-P','V7')
CHAIN=[('V999','V7'),('M999','V999'),('M999-N','M999'),('M999-P','M999-N'),('M999-P','V999'),('Hybrid','V7')]
CONTRASTS=list(dict.fromkeys([MAIN,*CHAIN]+[(a,b) for a in MODELS for b in ('V7',BASE,'resource') if a!=b]))
NAMES=('primary','replica')
H_NAMES=('direct','hcheck')

def key(x):
    return x['id'],x['enemy']
def picks(v):
    return tuple(i for i,x in enumerate(v) if x==min(v))
def award(p,v):
    return fmean(v[i] for i in p)
def same(x,y):
    return .5 if x*y==0 else float(x*y>0)
def ranks(x,y):
    pairs=[(x[i]-x[j],y[i]-y[j]) for i,j in PAIRS]
    return fmean(same(u,v) for u,v in pairs)
def ties(v):
    return sum(v[i]==v[j] for i,j in PAIRS)/6
def table(b):
    t=b['t']
    assert t['moves']==[[0],[1],[2],[3]]
    chunks=[[r for r in b['rows'] if r['a']==a] for a in range(4)]
    assert all([v['k'] for v in c]==list(range(t['n'])) for c in chunks)
    y=[[v['net'] for v in c] for c in chunks]
    d=[[1-v['won'] for v in c] for c in chunks]
    return dict(y=list(map(fmean,y)),death=list(map(fmean,d)),noise=[variance(v)/len(v) for v in y])
def matrices(obs):
    return {g:{key(b['t']):table(b) for b in v} for g,v in obs.items()}
def models(lock):
    return {q['seed']:{key(r):r for r in q['rows']} for q in lock['predictions']}
def label(db,k):
    name,e=k;u=db[name]
    return dict(seed=u['seed'],act=u['act'],region=u['region'],id=name,enemy=e,tier=e.split('_')[-1],
        deck=len(u['start']['deck']),floor=u['start']['floor'])
def bucket(d):
    return 'dead' if min(d)==1 else 'won' if max(d)==0 else 'mixed'
def avg(rows,col):
    return mean(v[col] for v in rows)
def worlds(rows,col):
    # The within-question average handles seed replicas, and when requested, the two N folds.
    # There is exactly one menu per act. Keep the menu level explicit for diagnostics.
    out=[]
    for (w,),x in groups(rows,['seed']).items():
        acts=[]
        for t in groups(x,['act']).values():
            menus=[]
            for u in groups(t,['id']).values():
                menus.append(mean(avg(v,col) for v in groups(u,['enemy']).values()))
            acts.append(mean(menus))
        result=mean(acts)
        if result is not None:out.append(dict(seed=w,act=0,v=result))
    return out
def world_avg(rows,col):
    return avg(worlds(rows,col),'v')
def effect(rows,col):
    return paired(worlds(rows,col),'v')
def splits(rows,expanded=True):
    yield 'all',rows
    for f in (['tier','act','region','bucket','complete','novel','size','stable','switch'] if expanded else ['tier']):
        if f not in rows[0]:continue
        for (v,),x in groups(rows,[f]).items():yield f+'='+str(v),x

def choices9(mat,locked,db,overlap):
    for g,alt in zip(NAMES,NAMES[::-1]):
        use=mat[g];coverage=Counter(i for i,e in use)
        for k,t in use.items():
            meta=label(db,k)
            y,d=t['y'],t['death']
            z=mat[alt][k]['y'] if k in mat[alt] else None
            menu=db[k[0]]['menus'][0]
            hist=menu['history']
            strict=y[3]<min(y[:3])
            stable=bool(strict and z and z[3]<min(z[:3]))
            count=meta['deck']
            meta.update(bucket=bucket(d),complete=int(coverage[k[0]]==2),novel=int(k[0] not in overlap),
                size='small' if count<=15 else 'medium' if count<=22 else 'large',
                stable=int(stable),panel=g,strict=int(strict),history=hist)
            for run,items in locked.items():
                item=items[k]
                assert item['moves']==[[i] for i in range(4)]
                for a,pick in dict(item['choice'],history=hist).items():
                    v=item['p'].get(a)
                    yield dict(**meta,run=run,arm=a,action=pick,skip=int(pick==3),
                        offered=menu['offers'],chosen=menu['offers'][pick][0] if pick!=3 else 'Skip',
                        hp=y[pick],death=d[pick],response=y,deaths=d,p=v,delta=y[hist]-y[pick],
                        direction=ranks(v,y) if v else None,tie=ties(y),ptie=ties(v) if v else None,
                        missed=int(strict and pick!=3),gain_vs_skip=y[3]-y[pick],
                        peer_strict=int(z[3]<min(z[:3])) if z else None,
                        peer_cost=z[pick]-z[3] if z else None,peer=z)

def deltas9(choices):
    for _,items in groups(choices,['panel','id','enemy','run']).items():
        m={v['arm']:v for v in items}
        for a,b in CONTRASTS:
            x,y=m[a],m[b]
            head={k:x[k] for k in ('panel','seed','act','region','id','enemy','tier','deck','size',
                                  'run','bucket','complete','novel','stable')}
            yield dict(**head,arm=a,control=b,pick=x['action'],ref=y['action'],
                switch=int(x['action']!=y['action']),delta=y['hp']-x['hp'],death_diff=x['death']-y['death'],
                hp=x['hp'],control_hp=y['hp'],death=x['death'],control_death=y['death'])

def summary9(rows):
    for (panel,a,b),part in groups(rows,['panel','arm','control']).items():
        layers=[('mean',s,q) for s,q in splits(part)]
        for (seed,),data in groups(part,['run']).items():
            layers.extend((str(seed),s,q) for s,q in splits(data,False))
        for run,scope,x in layers:
            d=effect(x,'delta')
            dd=effect(x,'death_diff')
            gain=worlds(x,'delta')
            best=max(gain,key=lambda v:v['v'])
            yield dict(panel=panel,arm=a,control=b,run=run,scope=scope,queries=len({key(r) for r in x}),
                menus=len({r['id'] for r in x}),**d,positive_world=best['seed'],
                without_best=mean(r['v'] for r in gain if r['seed']!=best['seed']),
                death_diff=dd['delta'],death_lo=dd['lo'],death_hi=dd['hi'],
                **{k:world_avg(x,k) for k in ('hp','death','control_hp','control_death','switch')})
def by_world(rows):
    for (panel,a,b),part in groups(rows,['panel','arm','control']).items():
        for (w,),x in groups(part,['seed']).items():
            byrun=[world_avg(g,'delta') for g in groups(x,['run']).values()]
            yield dict(panel=panel,arm=a,control=b,seed=w,delta=world_avg(x,'delta'),death_diff=world_avg(x,'death_diff'),
                       choices=len({key(r) for r in x}),switch=world_avg(x,'switch'),by_run=byrun)

def skip9(choices):
    for (g,a,run),x in groups(choices,['panel','arm','run']).items():
        for scope,rows in splits(x):
            strict=[r for r in rows if r['strict']]
            rep=[r for r in rows if r['stable']]
            missed=[r for r in strict if r['missed']]
            yield dict(panel=g,arm=a,run=run,scope=scope,n=len(rows),skip=sum(v['skip'] for v in rows),
                skip_rate=world_avg(rows,'skip'),strict=len(strict),misses=len(missed),stable=len(rep),
                stable_miss=sum(v['missed'] for v in rep),strict_peer_cost=avg(strict,'peer_cost'),
                missed_peer_cost=avg(missed,'peer_cost'),stable_peer_cost=avg(rep,'peer_cost'),
                stable_cost=mean(-r['gain_vs_skip'] for r in rep),
                stable_ids=[r['id']+'/'+r['enemy'] for r in rep],direction=world_avg(rows,'direction'),
                predicted_tie=world_avg(rows,'ptie'),label_tie=world_avg(rows,'tie'))

def errors9(mat,locked,db):
    for g in (*NAMES,*H_NAMES):
        h=g in H_NAMES
        for k,t in mat[g].items():
            y=t['y']
            for run,forecast in locked.items():
                for a,p in forecast[k]['p'].items():
                    if (a in HIGH)!=h:continue
                    residual=[u-v for u,v in zip(p,y)]
                    bias=fmean(residual)
                    mse=fmean(d*d for d in residual)
                    inside=fmean((d-bias)**2 for d in residual)
                    assert abs(inside+bias*bias-mse)<1e-6
                    take=forecast[k]['choice'][a]
                    yield dict(panel=g,**label(db,k),arm=a,run=run,
                        truth=y,pred=p,average_y=fmean(y),average_p=fmean(p),bias=bias,
                        magnitude=fmean(map(abs,residual)),mse=mse,between=bias*bias,inside=inside,
                        mc_noise=fmean(t['noise']),spread=max(p)-min(p),actual_range=max(y)-min(y),
                        direction=ranks(p,y),ties=ties(y),pred_ties=ties(p),
                        gain=fmean(y)-y[take],vs_history=y[db[k[0]]['menus'][0]['history']]-y[take])
def error_summary(rows):
    for (panel,a),x in groups(rows,['panel','arm']).items():
        for run,part in [('mean',x)]+[(str(s[0]),q) for s,q in groups(x,['run']).items()]:
            for scope,r in splits(part,False):
                stats={k:world_avg(r,k) for k in ('average_y','average_p','bias','magnitude','mse','between',
                    'inside','mc_noise','spread','actual_range','direction','ties','pred_ties','gain','vs_history')}
                assert abs(stats['between']+stats['inside']-stats['mse'])<1e-5
                yield dict(panel=panel,arm=a,run=run,scope=scope,queries=len({key(v) for v in r}),
                    **stats,rmse=sqrt(stats['mse']),offset_rmse=sqrt(stats['between']),center_rmse=sqrt(stats['inside']))

def replication(mat,db):
    # Compare H1/H2 and N1/N2 with independent condition keys. All-dead refers to primary N.
    for a,b in [('direct','hcheck'),('primary','replica'),('direct','primary'),('direct','replica'),
                ('hcheck','primary'),('hcheck','replica')]:
        for k in sorted(set(mat[a])&set(mat[b])):
            x=mat[a][k]['y'];y=mat[b][k]['y']
            first,second=picks(x),picks(y)
            hist=db[k[0]]['menus'][0]['history']
            yield dict(source=a,readout=b,**label(db,k),
                bucket=bucket(mat['primary'][k]['death']) if k in mat['primary'] else 'absent',
                x=x,y=y,tie_src=ties(x),tie_dst=ties(y),direction=ranks(x,y),
                first=list(first),second=list(second),unique_same=int(first==second and len(first)==1),
                unique=int(len(first)==len(second)==1),top_overlap=int(bool(set(first)&set(second))),
                forward=fmean(y)-award(first,y),reverse=fmean(x)-award(second,x),
                vs_history=y[hist]-award(first,y),death_diff=award(first,mat[b][k]['death'])-mat[b][k]['death'][hist])
def rep_summary(rows):
    for (a,b),part in groups(rows,['source','readout']).items():
        cases=list(splits(part,False))+[('bucket='+k[0],x) for k,x in groups(part,['bucket']).items()]
        for scope,x in cases:
            equal=(a,b) in [('direct','hcheck'),('primary','replica')]
            z=[dict(r,gain=(r['forward']+r['reverse'])/2 if equal else r['forward']) for r in x]
            yield dict(source=a,readout=b,scope=scope,n=len(x),both_unique=sum(v['unique'] for v in x),
                same_unique=sum(v['unique_same'] for v in x),**effect(z,'gain'),
                **{k:world_avg(z,k) for k in ('tie_src','tie_dst','direction','top_overlap','forward',
                     'reverse','vs_history','death_diff')})
def direct_enemy(mat,db,locked):
    # Same questions across the three measurements. N reads are always off-policy.
    shared=set(mat['primary'])&set(mat['replica'])&set(mat['direct'])
    for k in sorted(shared):
        for g,peer in zip(NAMES,NAMES[::-1]):
            n=mat[g][k];y,d=n['y'],n['death']
            hist=db[k[0]]['menus'][0]['history']
            nbest=picks(mat[peer][k]['y'])
            for source,v in [('H8',mat['direct'][k]['y']),('N8',mat[peer][k]['y'])]:
                q=picks(v)
                chosen=award(q,y)
                yield dict(source=source,panel=g,**label(db,k),picks=list(q),hp=chosen,
                    delta=y[hist]-chosen,death_diff=award(q,d)-d[hist],vs_N8=award(nbest,y)-chosen,
                    vs_average=fmean(y)-chosen,
                    **{'vs_'+a:fmean(y[w[k]['choice'][a]] for w in locked.values())-chosen for a in MODELS})
def direct_summary(rows):
    for (source,),part in groups(rows,['source']).items():
        for panel,x in [('both',part)]+[(k[0],v) for k,v in groups(part,['panel']).items()]:
            for scope,q in splits(x,False):
                for metric in ['delta','death_diff','vs_average','vs_N8']+['vs_'+a for a in MODELS]:
                    yield dict(source=source,panel=panel,scope=scope,metric=metric,n=len({key(v) for v in q}),**effect(q,metric))
def statistics9(obs,lock,db,overlap):
    mat=matrices(obs)
    lookup=models(lock)
    c=list(choices9(mat,lookup,db,overlap))
    d=list(deltas9(c))
    err=list(errors9(mat,lookup,db))
    rep=list(replication(mat,db))
    direct=list(direct_enemy(mat,db,lookup))
    return dict(choices=c,deltas=d,paired=list(summary9(d)),worlds=list(by_world(d)),skip=list(skip9(c)),
        calibration=err,errors=list(error_summary(err)),replication=rep,repeat=list(rep_summary(rep)),
        direct=direct,direct_summary=list(direct_summary(direct)))
