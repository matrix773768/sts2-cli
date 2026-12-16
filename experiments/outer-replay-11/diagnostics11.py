"""Descriptive mechanisms, locked reversal cases and reusable learning signals."""
from readout11 import *
from stats11 import regression
import math

def base(t):
    return {k:t[k] for k in ('seed','id','tier','enemy','region','act','floor','n')}
def mechanisms(worlds):
    rows=[]
    for w in worlds:
        if not w['shared']:continue
        for v in w['valid']:
            xf=v['values']
            f=xf[:,:,:,0].mean(1)
            parts=[split(x) for x in f]
            diff=[]
            for src,p in enumerate(v['acts']):
                m=p['M8']['index'][0];x=p['X8']['index'][0]
                diff.append(parts[1-src][:,x]-parts[1-src][:,m])
            total,add,res=np.mean(diff,axis=0)
            assert abs(add+res-total)<1.e-8
            rows.append(dict(**base(v['t']),dead_A=int(xf[0,:,:,1].min()),dead_B=int(xf[1,:,:,1].min()),
                dead=int(xf[:,:,:,1].min()),won=int(1-xf[:,:,:,1].max()),
                flat=int((f.max(1)==f.min(1)).all()),M_gain=total,M_add=add,X_res=-res,
                **variability(*f)))
    return rows
def size_tables(worlds):
    points=mechanisms(worlds)
    scat=[];effects=[];strata=[]
    for name in ('all','ELITE','BOSS'):
        by=[r for r in points if name=='all' or r['tier']==name]
        for (act,),z in groups(by,['act']).items():
            ns=sorted({r['seed']:r['n'] for r in z}.values())
            strata.append(dict(tier=name,act=act,worlds=len(ns),questions=len(z),cards=ns,minimum=ns[0],
                median=float(np.median(ns)),maximum=ns[-1],dead=sum(t['dead'] for t in z),
                both_dead=fmean(t['dead'] for t in z),all_win=fmean(t['won'] for t in z)))
        for keep in ['all','exclude_double_dead']:
            z=[r for r in by if keep=='all' or not r['dead']]
            if not z:continue
            fields=('cross_U','cross_R','X_res','cross_total','noise_U','noise_R','noise_total','M_gain','M_add')
            pts=[]
            for (s,),p in sorted(groups(z,['seed']).items()):
                row=dict(tier=name,filter=keep,seed=s,act=p[0]['act'],n=p[0]['n'],floor=p[0]['floor'],questions=len(p),
                    **{k:fmean(r[k] for r in p) for k in fields})
                pts.append(row)
            scat+=pts
            col=lambda k:np.array([r[k] for r in pts])
            for f in fields:
                out=paired(col(f))
                for control in (False,True):
                    if control and f not in fields[:3]:continue
                    effect=regression(col('act'),col('n'),col(f),col('floor') if control else None)
                    effects.append(dict(tier=name,filter=keep,response=f,control=int(control),mean=out['delta'],
                        mean_lo=out['lo'],mean_hi=out['hi'],**effect))
    return dict(mechanisms=points,scatter=scat,slopes=effects,strata=strata)

def check_cases(data,worlds,locks):
    chosen=locks[0]['top']
    ps={(v['t']['id'],v['e']):v for w in worlds for v in w['valid']}
    out=[]
    def label(u,i,a):
        d=u['menus'][i]['options'][a]['stored']
        return d['kind']+'+'*d['level']
    for pos,a in enumerate(chosen,1):
        u=data['roots']['db'][a['id']]
        i,j,x,y=(a[k] for k in ('i','j','a','b'))
        k=(a['id'],a['enemy'])
        valid=k in ps
        vals=[None]*2;signs=None;success=None
        if valid:
            v=ps[k]['values'][:,:,:,0].mean(axis=1)
            read=[next((al,with_) for p,al,with_ in flips(f) if p==(i,x,j,y)) for f in v]
            assert list(read[0])==[a['alone'],a['together']]
            vals=read[1]
            signs=int(vals[0]*vals[1]<0)
            success=int(signs and vals[0]*a['alone']>0)
        out.append(dict(rank=pos,**a,act=u['act'],card=label(u,i,x),partner=label(u,j,y),n=len(u['start']['deck']),
            checked=int(valid),B_alone=vals[0],B_together=vals[1],reverse=signs,same_signs=success))
    return out

def rank4(q,z):
    a,b=np.triu_indices(4,1)
    s=np.sign(q[a]-q[b])*np.sign(z[a]-z[b])
    def relative(x):return np.sign(x[:3]-x[3])
    def rank(x):return np.sign(x[:,None]-x).sum(1)
    x,y=rank(q),rank(z)
    den=np.linalg.norm(x)*np.linalg.norm(y)
    selected=int(q.argmin())
    return dict(pair=.5+.5*s.mean(),vs_skip=.5+.5*(relative(q)*relative(z)).mean(),
        rho=float(x@y/den) if den else None,top=int(z[selected]==z.min()),same=int(selected==z.argmin()),
        tie=int((q==q.min()).sum()>1),target_tie=int((z==z.min()).sum()>1),exact=int((q==q[0]).all()),
        target_flat=int((z==z[0]).all()),pick=selected,skip=int(selected==3),
        gain_vs_uniform=-z[selected],gain_vs_skip=z[3]-z[selected],gap=sorted(q)[1]-q.min())

def learning(data,worlds,locks):
    labels=[];detail=[];summary=[]
    label=[{(t['id'],t['enemy']):t for t in d['labels']} for d in locks]
    db=data['roots']['db']
    for w in worlds:
        u=db[w['id']]
        for v in w['valid']:
            meta=base(v['t'])
            z=v['values'][:,:,:,0].mean(axis=1)
            q=[factors(t)[0] for t in z]
            predictions=[(a,s,factors(val)[0]) for (a,s),val in v['m'].items()]
            for k,fold in enumerate('AB'):
                assert np.array_equal(q[k],label[k][w['id'],v['e']]['q'])
                for j,menu in enumerate(u['menus']):
                    for l,opt in enumerate(menu['options']):
                        card=opt['stored']
                        labels.append(dict(**meta,fold=fold,menu=j,action=l,card=card['kind'] if card else 'skip',
                            level=card['level'] if card else None,step=menu['step'],mu=float(z[k].mean()),
                            Q=float(q[k][j,l]+z[k].mean()),centered=float(q[k][j,l]),vs_skip=float(q[k][j,3]-q[k][j,l]),
                            whole=int(bool(w['shared']))))
                    if not w['shared']:continue
                    for arm,run,p in [('other_fold',0,q[1-k])]+predictions:
                        detail.append(dict(**meta,validation=fold,menu=j,arm=arm,run=run,
                            **rank4(p[j],q[k][j]),pred_q=p[j].tolist(),truth=q[k][j].tolist()))
    fields=('pair','vs_skip','rho','top','same','tie','target_tie','exact','target_flat','skip','gain_vs_uniform','gain_vs_skip','gap')
    def avg(z,key):
        vals=[t[key] for t in z if t[key] is not None]
        return fmean(vals) if vals else None
    for (arm,),items in groups(detail,['arm']).items():
        for run,z in [('mean',items)]+[(str(r[0]),y) for r,y in groups(items,['run']).items()]:
            for scope,q in [('all',z)]+[(str(k[0]),g) for k,g in groups(z,['tier']).items()]+[('menu'+str(k[0]),g) for k,g in groups(z,['menu']).items()]:
                by=[{f:avg(p,f) for f in fields} for p in groups(q,['seed']).values()]
                summary.append(dict(arm=arm,run=run,scope=scope,worlds=len(by),rows=len(q),
                    **{f:avg(by,f) for f in fields},rho_defined=sum(r['rho'] is not None for r in q)))
    return dict(labels=labels,ranking=detail,rank_summary=summary)

def diagnose(data,worlds,locks):
    d=size_tables(worlds)
    d.update(learning(data,worlds,locks))
    d['reversals']=check_cases(data,worlds,locks)
    return d
