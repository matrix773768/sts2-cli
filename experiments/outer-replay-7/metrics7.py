"""World-blocked inference on frozen actions. Positive HP deltas favor the first arm."""
from collections import Counter,defaultdict
from itertools import combinations
from statistics import fmean
from functools import lru_cache
from math import sqrt
import numpy as np
import json,hashlib

ARMS=('resource','plain','progress','transfer')
VERSUS=[('progress','resource'),('progress','plain'),('transfer','progress'),('transfer','resource'),('plain','resource')]
PAIRS=list(combinations(range(4),2))

def mean(x):
    v=[y for y in x if y is not None]
    return fmean(v) if v else None
def groups(rows,keys):
    out=defaultdict(list)
    for row in rows:
        out[tuple(row[x] for x in keys)].append(row)
    return out
def fmt(r):
    if isinstance(r,float): return round(r,9)
    if isinstance(r,(list,dict,tuple)):return json.dumps(r,separators=(',',':'),ensure_ascii=False)
    return r

@lru_cache(128)
def draws(n):
    return np.random.default_rng(71027).integers(n,size=(10000,n))

def paired(rows,column):
    data={}
    for (s,),world in groups(rows,['seed']).items():
        x=mean(mean(v[column] for v in g) for g in groups(world,['act']).values())
        if x is not None:
            data[s]=x
    if not data:
        return dict(worlds=0,delta=None,lo=None,hi=None,plus=0,minus=0,ties=0,max_world=None,max_value=None,without=None)
    x=np.asarray([v for k,v in sorted(data.items())])
    mu=x.mean()
    l,h=np.quantile(x[draws(len(x))].mean(axis=1),[.025,.975])
    top=sorted(data)[np.argmax(abs(x))]
    return dict(worlds=len(data),delta=float(mu),lo=float(l),hi=float(h),plus=int((x>1.e-10).sum()),
        minus=int((x< -1.e-10).sum()),ties=int((abs(x)<=1.e-10).sum()),max_world=top,max_value=data[top],
        without=mean(v for k,v in data.items() if k!=top))

def control(recs,metric):
    x=[r[metric] for r in recs if r[metric] is not None]
    return fmean(x) if x else None

def row_pack(batch):
    name=batch['t']['group']
    t=batch['t']
    meta=dict(group=name,id=t['id'],seed=t['seed'],act=int(t['id'].split('-')[1]),
              enemy=t['enemy'],tier=t['enemy'].split('_')[-1],n=t['n'])
    return meta

def cols(b):
    labels=b['rows']
    n=b['t']['n']
    assert len(labels)==4*n
    for j,v in enumerate(labels):
        assert (v['a'],v['k'])==divmod(j,n)
    return (np.array([r['net'] for r in labels],dtype=float).reshape(4,n),
        np.array([1-r['won'] for r in labels],dtype=float).reshape(4,n),
        np.array([np.nan if r['z'] is None else r['z'] for r in labels],dtype=float).reshape(4,n))

def direction(x,y):
    p=np.array([x[i]-x[j] for i,j in PAIRS])
    q=np.array([y[i]-y[j] for i,j in PAIRS])
    return float(np.mean(.5+.5*np.sign(p*q)))

def compare(b):
    m=row_pack(b)
    l,d,z=cols(b)
    avg=l.mean(1)
    dead=d.mean(1)
    h=b['rows'][0]['start']
    half=l.shape[1]//2
    f=l[:,:half].mean(1)
    g=l[:,half:].mean(1)
    split=(g[f.argmin()]+f[g.argmin()])/2
    measures=[]
    for arm,readout in b['p'].items():
        v=np.array(readout)
        pick=b['choice'][arm]
        assert pick==int(v[:,1].argmin())
        obs=float(avg[pick])
        alive=(d[pick]==0)
        pred=v[:,0,None]
        measures.append(dict(**m,arm=arm,chosen=pick,moves=b['t']['moves'][pick],h=h,
            mean=obs,death=float(dead[pick]),hp=float(h-obs),survivors=int(alive.sum()),
            alive_hp=float(h-l[pick,alive].mean()) if alive.any() else None,
            predicted=float(v[pick,1]),empirical_loss=obs-float(min(avg)),cross_loss=obs-float(split),
            direction=direction(v[:,1],avg),brier=float(np.mean((pred-d)**2)),p=float(pred.mean()),
            obs=float(d.mean()),mae=float(np.mean(abs(v[:,1]-avg))),
            mse=float(((v[:,1]-avg)**2).mean()),bias=float((v[:,1]-avg).mean()),
            var=float(np.mean(v[:,2]**2)),obs_var=float(l.var(1,ddof=1).mean()),
            std_mae=float(np.mean(abs(l.std(1,ddof=1)-v[:,2]))),
            progress_mae=None if arm=='plain' or np.isnan(z).any() else float(np.mean(abs(v[:,3]-z.mean(1)))),
            all_dead=int(d.min()==1),all_won=int(d.max()==0),all_tied=int(avg.min()==avg.max()),
            levels=avg.tolist(),mortality=dead.tolist()))
    return measures

def contrast_rows(data):
    ret=[]
    for (group,key,enemy),arr in groups(data,['group','id','enemy']).items():
        by={k['arm']:k for k in arr}
        for a,b in VERSUS:
            x=by[a]
            y=by[b]
            ret.append(dict(group=group,id=key,seed=x['seed'],act=x['act'],enemy=enemy,tier=x['tier'],a=a,b=b,
                changed=int(x['chosen']!=y['chosen']),gain=y['mean']-x['mean'],death_pp=(x['death']-y['death'])*100,
                survival_hp=None if x['alive_hp'] is None or y['alive_hp'] is None else x['alive_hp']-y['alive_hp'],
                a_win=x['survivors'],b_win=y['survivors'],a_hp_total=x['hp']*x['n'],b_hp_total=y['hp']*y['n']))
    return ret

def summarize(rows,good):
    for (group,a,b),rs in groups(rows,['group','a','b']).items():
        subsets={'all':rs,'changed':[r for r in rs if r['changed']],
            'unique':[r for r in rs if r['id'] in good]}
        for col in ('act','enemy','tier'):
            for (k,),z in groups(rs,[col]).items():
                subsets[col+'/'+str(k)]=z
        for scope,v in subsets.items():
            if not v:continue
            stat=paired(v,'gain')
            mort=paired(v,'death_pp')
            for h in ['delta','lo','hi','plus','minus','ties','max_world','max_value','without']:
                stat['death_'+h]=mort[h]
            hp=paired(v,'survival_hp')
            yield dict(group=group,a=a,b=b,scope=scope,cells=len(v),
                changed=sum(x['changed'] for x in v),**stat,alive_delta=hp['delta'],alive_worlds=hp['worlds'],
                a_alive= sum(x['a_hp_total'] for x in v)/sum(x['a_win'] for x in v) if sum(x['a_win'] for x in v) else None,
                b_alive= sum(x['b_hp_total'] for x in v)/sum(x['b_win'] for x in v) if sum(x['b_win'] for x in v) else None)

SUMMARY_COLS=['mean','death','alive_hp','mae','mse','bias','direction','brier','p','obs','var','obs_var','std_mae','progress_mae','empirical_loss','cross_loss']
def worldmean(v,col):
    return mean(mean(mean(x[col] for x in z) for z in groups(h,['act']).values()) for h in groups(v,['seed']).values())

def errors(data):
    for (group,a),rs in groups(data,['group','arm']).items():
        subsets={'all':rs}
        for col in ('act','enemy','tier'):
            for (k,),v in groups(rs,[col]).items():
                subsets[col+'/'+str(k)]=v
        for scope,v in subsets.items():
            stats={col:worldmean(v,col) for col in SUMMARY_COLS}
            stats['rmse']=sqrt(stats.pop('mse'))
            yield dict(group=group,arm=a,scope=scope,cells=len(v),worlds=len({r['seed'] for r in v}),
                all_dead=sum(r['all_dead'] for r in v),all_won=sum(r['all_won'] for r in v),
                tied=sum(r['all_tied'] for r in v),**stats)

def calibration(blocks):
    out=[]
    for b in blocks:
        l,d,z=cols(b)
        for a,p in b['p'].items():
            for i,m in enumerate(p):
                out.append(dict(group=b['t']['group'],arm=a,bin=min(int(10*m[0]),9),
                    p=m[0],obs=float(d[i].mean()),spread=min(int(m[2]//5),6),
                    var=m[2]**2,actual=float(l[i].var(ddof=1)),n=l.shape[1]))
    for col in ['bin','spread']:
        for (g,a,k),v in groups(out,['group','arm',col]).items():
            yield dict(group=g,arm=a,axis=col,index=k,cells=len(v),n=sum(r['n'] for r in v),
                **{c:control(v,c) for c in ['p','obs','var','actual']})

def sign(x):
    return (1 if x>1e-9 else -1 if x< -1e-9 else 0)

def repeatability(blocks):
    extra={(b['t']['id'],b['t']['enemy']):b for b in blocks if b['t']['group']=='confirm2'}
    rows=[]
    for b in blocks:
        meta=row_pack(b)
        if meta['group']=='confirm2':continue
        tag=meta['group']
        loss,dead,prog=cols(b)
        cost=np.array([r['cpu'] for r in b['rows']]).reshape(4,-1)
        if tag=='confirm' and (meta['id'],meta['enemy']) in extra:
            t=extra[meta['id'],meta['enemy']]
            loss,dead,prog=[np.column_stack(pair) for pair in zip((loss,dead,prog),cols(t),strict=True)]
            cost=np.column_stack((cost,np.array([r['cpu'] for r in t['rows']]).reshape(4,-1)))
        width=loss.shape[1]//2
        for d in [2,4,8,16]:
            if d>width:continue
            a,bx=slice(0,d),slice(width,width+d)
            cpu=float(cost[:,a].sum()+cost[:,bx].sum())
            gain=-loss
            alive=1.-dead
            for label,v in [('win',alive),('net',gain),('progress',prog)]:
                if np.isnan(v).any():continue
                same=opposite=tied=0
                hp=[]
                surv=[]
                for i,j in PAIRS:
                    def delta(u,sl):
                        return float(u[i,sl].mean()-u[j,sl].mean())
                    da,db=sign(delta(v,a)),sign(delta(v,bx))
                    same+=da*db>0
                    opposite+=da*db<0
                    tied+=da*db==0
                    for way,z in ((da,bx),(db,a)):
                        if way:
                            hp.append(way*delta(gain,z))
                            surv.append(way*delta(alive,z)*100.)
                rows.append(dict(**meta,metric=label,dose=d,same=same,opposite=opposite,tied=tied,
                      rate=(same+tied*.5)/6.,seconds=cpu,hp=mean(hp),survival=mean(surv),directional=len(hp)))
    for (g,label,dose),group in groups(rows,['group','metric','dose']).items():
        sets={'all':group}
        for col in ('act','enemy','tier'):
            for (k,),v in groups(group,[col]).items():
                sets[col+'/'+str(k)]=v
        for scope,v in sets.items():
            cpu=sum(z['seconds'] for z in v)
            same=sum(z['same'] for z in v)
            metrics=paired(v,'hp') if scope=='all' else {}
            yield dict(group=g,metric=label,dose=dose,scope=scope,cells=len(v),worlds=len({r['seed'] for r in v}),
                repeated_worlds=len({r['seed'] for r in v if r['same']}),same=same,opposite=sum(r['opposite'] for r in v),
                ties=sum(r['tied'] for r in v),agreement=worldmean(v,'rate'),cpu_s=cpu,same_per_core_h=3600*same/cpu,
                hp=worldmean(v,'hp'),survival_pp=worldmean(v,'survival'),hp_lo=metrics.get('lo'),hp_hi=metrics.get('hi'),
                directional=sum(r['directional'] for r in v))

def conditions(blocks):
    # Independent actual draws by HP protocol. Do not report this as an HP-only key-paired intervention.
    index={(b['t']['group'],b['t']['id'],b['t']['enemy']):b for b in blocks}
    output=[]
    for (g,k,e),b in index.items():
        if g not in ('half','lateHalf'):continue
        other=index.get(('confirm' if g=='half' else 'late',k,e))
        if not other:continue
        low,high=[cols(x)[0].mean(1) for x in [b,other]]
        for arm in ARMS:
            p,q=[np.array(x['p'][arm])[:,1] for x in (b,other)]
            kin=np.array([[sign(o[i]-o[j]) for o in (low,high,p,q)] for i,j in PAIRS])
            active=(kin[:,0]*kin[:,1]!=0)
            changed=(kin[:,0]*kin[:,1]<0)
            guess=(kin[:,2]*kin[:,3]<0)
            n=int(active.sum())
            output.append(dict(group=g,id=k,enemy=e,arm=arm,seed=b['t']['seed'],act=int(k.split('-')[1]),
                strict=n,flips=int(changed.sum()),predicted_flips=int((guess&active).sum()),correct_flips=int((guess&changed).sum()),
                correct=int(((changed==guess)&active).sum()),changed=int(b['choice'][arm]!=other['choice'][arm]),
                hp_adapt=float(low[other['choice'][arm]]-low[b['choice'][arm]])))
    return output

def tabs(blocks,good):
    measures=[r for b in blocks for r in compare(b)]
    contrasts=contrast_rows(measures)
    return dict(choices=measures,paired=contrasts,stats=list(summarize(contrasts,good)),errors=list(errors(measures)),
        reliability=list(repeatability(blocks)),calibration=list(calibration(blocks)),hp_change=conditions(blocks))

def write_csv(path,rows):
    import csv,io
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    for row in rows:
        w.writerow({k:fmt(x) for k,x in row.items()})
    b=buf.getvalue().encode('utf8')
    if path.exists():
        assert path.read_bytes()==b,path
    else:
        t=path.with_suffix('.stage')
        t.write_bytes(b)
        t.rename(path)
