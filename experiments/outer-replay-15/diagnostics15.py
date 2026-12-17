"""Survey estimates and matrix controls. Candidate-set denominators never mixed."""
from metrics15 import *
def scope(a,i,e):
    return dict(world=int(a['world'][i]),act=int(a['act'][i]),size=int(a['size'][i]),
               tier=('elite','boss')[e],enemy=str(a['enemy'][i,e]))
def mortality(a):
    out=[]
    for i,e in np.ndindex(a['enemy'].shape):
        arms=dict(policy=np.unique(a['path'][i,:,:,e,:]))
        if a['uniform'].shape[1]:arms.update(survey=a['uniform'][i])
        if a['matrix'][i]:arms.update(matrix=np.arange(64))
        for name,index in arms.items():
            y=a['dead'][i,e][:,index,:]
            ok=(y>=0).all()
            out.append(dict(**scope(a,i,e),sample=name,paths=len(index),complete=bool(ok),
                measured=int((y>=0).sum()),dead_paths=int((y==1).all((0,2)).sum()),dead_keys=int((y==1).sum()),
                all_dead=int((y==1).all()) if ok else None))
    return out
def collapse_death(rows):
    out=[]
    for kind in ('policy','survey','matrix'):
        subset=[r for r in rows if r['sample']==kind]
        if not subset:continue
        for act in [0,1,2]:
            for tier in ['both','elite','boss']:
                qs=[r for r in subset if (not act or act==r['act']) and (tier=='both' or tier==r['tier'])]
                w=defaultdict(list)
                for v in qs:
                    if v['complete']:w[v['world']].append(v)
                count=2 if tier=='both' else 1
                ok=[group for group in w.values() if len(group)==count]
                flat=[v for group in ok for v in group]
                out.append(dict(sample=kind,act=act,tier=tier,worlds=len(ok),questions=len(flat),assigned=len(qs),
                    dead_worlds=sum(all(v['all_dead'] for v in g) for g in ok),dead_questions=sum(v['all_dead'] for v in flat),
                    paths=sum(v['paths'] for v in flat),dead_paths=sum(v['dead_paths'] for v in flat),
                    keys=sum(v['measured'] for v in flat),dead_keys=sum(v['dead_keys'] for v in flat)))
    return out
def concordance(x,y):
    left,right=np.triu_indices(len(x),1)
    signs=np.sign(x[left]-x[right])*np.sign(y[left]-y[right])
    return float(.5+.5*signs.mean())
def cross(z):
    # Fold A chooses and B pays. Then reverse.
    return float((z[1,z[0].argmin()]+z[0,z[1].argmin()])/2)
def measurements(a):
    rows=[];by_pair=[]
    for i,e in np.ndindex(a['enemy'].shape):
        sets=dict(survey=a['uniform'][i])
        if a['matrix'][i]:sets.update(matrix=np.arange(64))
        for name,index in sets.items():
            y=a['loss'][i,e][:,index,:].mean(-1)
            if (a['dead'][i,e][:,index,:]<0).any():continue
            full=name=='matrix'
            reference=cross(y) if full else None
            target=y.mean(0);novel=a['novel'][i,index]
            for j,label in enumerate(a['models']):
                p=a['pred'][i,j,:,e,-64:][:,index].astype(float)
                u,v=p-y[0],p-y[1]
                total=(u*v).mean(1)
                centered=(u-u.mean(1,keepdims=True))*(v-v.mean(1,keepdims=True))
                local=centered.mean(1) if full else centered.sum(1)/3*63/64
                r=dict(**scope(a,i,e),sample=name,model=str(label),MSE=avg(total),local=avg(local),
                       common=avg(total-local),bias=avg(p-target),span=float(np.ptp(target)),
                       pred_span=avg(np.ptp(p,axis=1)),death=avg(a['dead'][i,e][:,index,:]),new=avg(novel))
                if full:
                    picked=a['path'][i,j,:,e,1]
                    r.update(rank=avg([concordance(x,target) for x in p]),fold_rank=concordance(*y),
                       chosen=avg(target[picked]),cross_loss=reference,cross_saving=avg(target[picked])-reference,
                       reference_vs_mean=avg(target)-reference,all_dead=int((a['dead'][i,e]==1).all()))
                rows.append(r)
                for flag in [False,True]:
                    subset=novel==flag
                    if subset.any():
                        by_pair.append(dict(**scope(a,i,e),sample=name,model=str(label),group='novel' if flag else 'seen',
                           n=int(subset.sum()),MSE=avg((u*v)[:,subset]),bias=avg((p-target)[:,subset]),
                           death=avg(a['dead'][i,e][:,index[subset],:])))
    return rows,by_pair
def metrics(rows,by_pair):
    groups=defaultdict(list)
    for q in rows:
        for bucket in ['all','act'+str(q['act']),q['tier'],thickness(q['size']),
                 'act'+str(q['act'])+'-'+q['tier'],'any-novel' if q['new'] else 'all-seen']:
            groups[q['sample'],q['model'],bucket].append(q)
    for q in by_pair:groups[q['sample'],q['model'],'path-'+q['group']].append(q)
    out=[]
    for (sample,model,bucket),group in groups.items():
        w=defaultdict(list)
        for r in group:w[r['world']].append(r)
        fields=[k for k in group[0] if k not in ('world','act','size','tier','enemy','sample','model','group','n')]
        a=dict(sample=sample,model=model,bucket=bucket,n=len(w),questions=len(group),
               endpoints=sum(q.get('n',4 if sample=='survey' else 64) for q in group))
        for k in fields:
            a[k]=avg([avg([q[k] for q in points]) for points in w.values()])
        for key in ['MSE','local','common']:
            if key in a:a[key+'_root']=float(np.sqrt(a[key])) if a[key]>0 else None
        out.append(a)
    return out
def costs(a,tag):
    union=np.array([[len(np.unique(a['path'][i,:,:,e,:])) for e in range(2)] for i in range(len(a['world']))])
    return dict(worlds=len(union),act1=int((a['act']==1).sum()),act2=int((a['act']==2).sum()),
        all_nodes=int(a['pred'].size),decisions=int(a['path'].size),mean_union=avg(union),max_union=int(union.max()),
        policy_battles=int(union.sum())*8,survey_only=int(np.sum(a['planned'][~a['matrix']]))*8-int(union[~a['matrix']].sum())*8,
        extra_matrix_vs_policy=int(a['matrix'].sum())*1024-int(union[a['matrix']].sum())*8,
        required=int(a['planned'].sum())*8,received=int((a['dead']>=0).sum()),matrix=int(a['matrix'].sum()),
        nodes_if_solo={q:int(n*len(union)*2*len(a['seeds'])*len(a['models'])) for q,n in COST[3 if tag=='T' else 5].items()})
