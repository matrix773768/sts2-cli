"""Paired reads on exact paths, without model or engine dependencies."""
from tree10 import *
from statistics import fmean
from collections import Counter
from metrics7 import paired,groups,mean
import numpy as np

def table(d):
    # Discard the entire comparison if any of its component shards failed.
    result={}
    for b in d['blocks']:
        if not b['audit']['ok']:continue
        k=tuple(b['key'])
        paths={}
        for c in b['shards']:
            t=c['task']
            for j,m in enumerate(t['moves']):
                m=tuple(m)
                assert m not in paths
                z=c['rows'][j*t['n']:(j+1)*t['n']]
                assert all(r['a']==j and r['k']==l for l,r in enumerate(z))
                paths[m]=[(r['net'],1-r['won']) for r in z]
        assert k not in result
        if k[2]==3:assert set(paths)==set(TREE)
        result[k]=paths
    return result

def values(z,n=None,target=0):
    return {m:fmean(p[target] for p in v[:n]) for m,v in z.items()}
def vector(y):return [y[s] for s in TREE]
def average(dist,score):return sum(weight*score[p] for p,weight in dist.items())
def mean_key(q,f):return mean(t[f] for t in q)
def question(t):return t['id'],t['enemy']
def world(q,f):
    # Each world has one menu. Explicit layers also handle a missing enemy.
    rows=[]
    for (w,a),part in groups(q,['seed','act']).items():
        v=mean(mean(mean_key(l,f) for l in groups(m,['enemy']).values()) for m in groups(part,['id']).values())
        if v is not None:rows.append(dict(seed=w,act=a,v=v))
    return rows
def summarize(q,f):return paired(world(q,f),'v')
def wa(q,f):
    return mean(mean_key(l,'v') for l in groups(world(q,f),['seed']).values())
def scope(q,complete=False):
    yield 'all',q
    for name in (['tier','act','region','intact'] if complete else ['tier','act']):
        if name in q[0]:
            for (k,),z in groups(q,[name]).items():yield name+'='+str(k),z
def foldsets(q):
    yield 'both',q
    for (f,),v in groups(q,['test']).items():yield f,v

def context(data,oa,ob):
    a=table(oa);b=table(ob)
    tasks=data['lock']['prediction']['allocation']
    lookup={question(r):r for r in tasks}
    keys=[k for k in a if k in b and k[2]==3]
    counts=Counter(name for name,_,_ in keys)
    for k in keys:
        name,e,_=k
        task=lookup[name,e];root=data['roots']['db'][name]
        meta=dict(id=name,enemy=e,seed=task['seed'],act=task['act'],region=task['region'],tier=task['tier'],
                  intact=int(counts[name]==2))
        hist=tuple(m['history'] for m in root['menus'])
        pred=[v for v in data['lock']['prediction']['results'] if question(v)==(name,e)]
        assert len(pred)==len(ARMS)*len(RUNS)
        yield meta,hist,pred,a[k],b[k]

def choose(scores,name,depth):
    path,t=route(scores,depth)
    exact,=path
    shared=route(scores,depth,share=True)[0] if any(q['ties']>1 for q in t) else path
    return dict(method=name,path=list(exact),trace=t,score=scores[exact],
        prob=[[list(p),v] for p,v in sorted(shared.items())])
def direct(scores):
    return {method:choose(scores,method,d) for method,d in [('G',1),('X',3)]}
def inner(v):
    return {tuple(p):w for p,w in v['prob']}
def registered(pred):
    scores=dict(zip(TREE,pred['values'][:84],strict=True))
    result={name:choose(scores,name,int(name[1])) for name in ('D1','D2','D3')}
    for n,c in result.items():
        expected=pred['picks']['3'][n]
        assert c['path']==expected['path'] and c['trace']==expected['trace']
    return scores,result

def discovery(d,doses):
    """Only its own fold is available. Hold out scores never enter this function."""
    rows=[]
    for (name,e,h),z in table(d).items():
        if h!=3:continue
        for k in doses:
            assert min(map(len,z.values()))>=k
            s=values(z,k)
            row=dict(id=name,enemy=e,discovery=d['g'],k=k,paths=direct(s),
                suffix=[list(min([m for m in LEAVES if m[0]==i],key=s.get)) for i in range(4)])
            rows.append(row)
    return rows

def weighted(c,y,dead):
    p=tuple(c['path'])
    return dict(path=c['path'],hp=y[p],death=dead[p],shared=average(inner(c),y),
        any_tie=int(any(t['ties']>1 for t in c['trace'])),first_ties=c['trace'][0]['ties'],
        last_ties=c['trace'][-1]['ties'],near=int(any(t['gap']<=EPS for t in c['trace'])),
        gap=c['trace'][0]['gap'])
def constant(p,y,dead):
    return dict(path=list(p),hp=y[p],death=dead[p],shared=y[p],any_tie=0,first_ties=1,last_ties=1,near=0,gap=None)
def average_baseline(y,dead):
    loss=fmean(y[m] for m in LEAVES)
    return dict(path=None,hp=loss,death=fmean(dead[m] for m in LEAVES),shared=loss,any_tie=0,
                first_ties=None,last_ties=None,near=None,gap=None)
def compare(meta,arm,run,v,x,control,y,labels):
    assert x['path'] is not None
    if y['path'] is not None:
        changed=float(x['path']!=y['path'])
        first=float(x['path'][0]!=y['path'][0])
        changes=sum(a!=b for a,b in zip(x['path'],y['path']))
    else:
        changed=63/64;first=.75;changes=2.25
    return dict(**meta,arm=arm,run=run,method=v,control=control,path=x['path'],ref=y['path'],hp=x['hp'],ref_hp=y['hp'],
        death=x['death'],ref_death=y['death'],delta=y['hp']-x['hp'],death_diff=x['death']-y['death'],
        split_delta=y['shared']-x['shared'],first=first,switch=changed,changes=changes,
        changed_delta=(y['hp']-x['hp'])/changed if changed else None,
        first_delta=(fmean(labels[m] for m in LEAVES if m[0]!=x['path'][0])-x['hp']
                     if y['path'] is None else y['hp']-x['hp'] if first else None))

def pick_rows(ctx,decisions,names,dose):
    dgroups={(r['discovery'],r['id'],r['enemy'],r['k']):r for r in decisions}
    contrasts=[];picks=[]
    for meta,hist,models,a,b in ctx:
        for test,disc,z in zip(names,names[::-1],(a,b),strict=True):
            y=values(z);death=values(z,target=1)
            x=dict(**meta,test=test,full_dead=int(all(death[m]==1 for m in LEAVES)),
                full_win=int(all(not death[m] for m in LEAVES)))
            baselines=dict(history=constant(hist,y,death),skip=constant((3,3,3),y,death),uniform=average_baseline(y,death))
            pair=dgroups[disc,meta['id'],meta['enemy'],dose]['paths']
            measured={k:weighted(v,y,death) for k,v in pair.items()}
            def log(arm,run,methods):
                for k,v in methods.items():
                    picks.append(dict(**x,arm=arm,run=run,method=k,**v))
                    if v['path'] is None:continue
                    for ctrl,u in baselines.items():
                        if ctrl!=k:contrasts.append(compare(x,arm,run,k,v,ctrl,u,y))
            log('baseline',0,baselines)
            log('measured',0,measured)
            contrasts.append(compare(x,'measured',0,'X',measured['X'],'G',measured['G'],y))
            for model in models:
                arm=model['arm'];s=model['run']
                _,actions=registered(model)
                m={k:weighted(v,y,death) for k,v in actions.items()}
                log(arm,s,m)
                for i,j in [('D3','D1'),('D2','D1'),('D3','D2')]:
                    contrasts.append(compare(x,arm,s,i,m[i],j,m[j],y))
                for i,j in [('X','D3'),('G','D1')]:
                    contrasts.append(compare(x,arm,s,i,measured[i],j,m[j],y))
    return picks,contrasts

def paired_summary(rows):
    for (a,m,c),x in groups(rows,['arm','method','control']).items():
        main=(m,c) in [('D3','D1'),('X','G'),('X','D3'),('D3','history')]
        for fold,q in foldsets(x):
            split=[('mean',s,w) for s,w in scope(q,True)]
            if a in ARMS:
                for (run,),v in groups(q,['run']).items():
                    split+=[(str(run),s,t) for s,t in scope(v)] if main else [(str(run),'all',v)]
            for run,s,w in split:
                effect=summarize(w,'delta');risk=summarize(w,'death_diff')
                yield dict(arm=a,method=m,control=c,test=fold,run=run,scope=s,
                    questions=len(set(map(question,w))),**effect,death_diff=risk['delta'],
                    death_lo=risk['lo'],death_hi=risk['hi'],**{k:wa(w,k) for k in
                    ('hp','ref_hp','death','ref_death','first','switch','changes','changed_delta','first_delta','split_delta')},
                    changed_worlds=len({r['seed'] for r in w if r['switch']}))
def by_world(rows):
    for (a,m,c,seed),part in groups(rows,['arm','method','control','seed']).items():
        yield dict(arm=a,method=m,control=c,seed=seed,act=part[0]['act'],region=part[0]['region'],
            **{k:wa(part,k) for k in ('delta','death_diff','switch','first','split_delta')},
            test=[wa(v,'delta') for _,v in sorted(groups(part,['test']).items())])
def method_summary(picks):
    for (a,m),x in groups(picks,['arm','method']).items():
        for test,v in foldsets(x):
            for s,w in scope(v):
                yield dict(arm=a,method=m,test=test,scope=s,questions=len(set(map(question,w))),
                    **{k:wa(w,k) for k in ('hp','death','shared','any_tie','first_ties','last_ties','gap','near','full_dead','full_win')})

def dose_rows(ctx,decisions,names,doses):
    chosen={(r['discovery'],r['id'],r['enemy'],r['k']):r['paths'] for r in decisions}
    for meta,hist,_,a,b in ctx:
        for k in doses:
            for test,disc,src,z in zip(names,names[::-1],(b,a),(a,b),strict=True):
                truth=values(z);death=values(z,target=1);s=values(src,k)
                X,G=[chosen[disc,meta['id'],meta['enemy'],k][method] for method in ('X','G')]
                other=chosen[test,meta['id'],meta['enemy'],k]['X']
                xp,gp=tuple(X['path']),tuple(G['path'])
                x,g=weighted(X,truth,death),weighted(G,truth,death)
                yield dict(**meta,k=k,test=test,discovery=disc,X=xp,G=gp,delta=g['hp']-x['hp'],
                    X_hp=x['hp'],G_hp=g['hp'],split_delta=g['shared']-x['shared'],discovery_gain=s[gp]-s[xp],
                    death_diff=x['death']-g['death'],X_death=x['death'],G_death=g['death'],G_tie=g['any_tie'],
                    X_tie=x['any_tie'],champions=x['first_ties'],same=int(X['path']==other['path']),
                    joint_unique=int(x['first_ties']==other['trace'][0]['ties']==1),
                    overlap=int(bool(set(inner(X))&set(inner(other)))),changed=int(xp!=gp),first=int(xp[0]!=gp[0]),
                    all_dead=int(all(all(d for _,d in src[p][:k]) for p in LEAVES)),
                    all_win=int(all(all(not d for _,d in src[p][:k]) for p in LEAVES)),
                    fall=truth[xp]-s[xp],G_fall=truth[gp]-s[gp],
                    vs_history=truth[hist]-truth[xp],vs_random=fmean(truth[m] for m in LEAVES)-truth[xp])
def dose_summary(rows):
    for (k,),x in groups(rows,['k']).items():
        for test,v in foldsets(x):
            for s,w in scope(v):
                yield dict(k=k,test=test,scope=s,questions=len(set(map(question,w))),**summarize(w,'delta'),
                    **{f:wa(w,f) for f in ('X_hp','G_hp','split_delta','discovery_gain','death_diff','X_death',
                    'G_death','G_tie','X_tie','champions','same','joint_unique','overlap','changed','first','all_dead',
                    'all_win','fall','G_fall','vs_history','vs_random')},
                    unique_count=sum(r['joint_unique'] for r in w),unique_same=sum(r['joint_unique']*r['same'] for r in w))
def measured_tables(ctx,directions,names,doses):
    p,d=pick_rows(ctx,directions,names,max(doses))
    r=list(dose_rows(ctx,directions,names,doses))
    return dict(picks=p,comparisons=d,paired=list(paired_summary(d)),worlds=list(by_world(d)),
        methods=list(method_summary(p)),doses=r,dose_summary=list(dose_summary(r)))
