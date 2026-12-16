"""Secondary checks on the locked rules. Never average predictions to make a new decision."""
from metrics9 import *

def spread_across_seeds(mat,locked,db):
    for k in sorted(set(mat['primary'])&set(mat['replica'])):
        for a in MODELS:
            idx=[model[k]['choice'][a] for model in locked.values()]
            same_pick=sum(x==y for i,x in enumerate(idx) for y in idx[i+1:])/3
            gap=[]
            for w in locked.values():
                z=sorted(w[k]['p'][a])
                gap.append(z[1]-z[0])
            output=dict(**label(db,k),arm=a,picks=idx,agree=same_pick,unanimous=int(len(set(idx))==1),
                all_distinct=int(len(set(idx))==3),gap=mean(gap),tiny=mean(float(v<=.1) for v in gap))
            for panel in NAMES:
                y=mat[panel][k]['y']
                values=[y[j] for j in idx]
                output[panel+'_spread']=max(values)-min(values)
            yield output

def seed_summary(rows):
    for (arm,),x in groups(rows,['arm']).items():
        for scope,q in splits(x,False):
            yield dict(arm=arm,scope=scope,queries=len(q),same_count=sum(v['unanimous'] for v in q),
                **{k:world_avg(q,k) for k in ('agree','unanimous','all_distinct','gap','tiny','primary_spread','replica_spread')})

def transfer(mat,locked,db):
    for k in sorted(set.intersection(*(set(v) for v in mat.values()))):
        n=merge_loss(mat['primary'][k],mat['replica'][k])
        h=merge_loss(mat['direct'][k],mat['hcheck'][k])
        for a,b in [MAIN,*CHAIN]:
            for s,m in locked.items():
                p,q=m[k]['choice'][a],m[k]['choice'][b]
                u=n[q]-n[p];v=h[q]-h[p]
                yield dict(**label(db,k),bucket=bucket(mat['primary'][k]['death']),arm=a,control=b,
                    run=s,p=p,q=q,switched=int(p!=q),N=u,H=v,cross=int(u*v<0),
                    supported=int(u!=0 and v!=0),both_gain=int(u>0 and v>0),proxy_only=int(v>0 and u<=0))
def merge_loss(a,b):
    return [(x+y)/2 for x,y in zip(a['y'],b['y'],strict=True)]
def transfer_summary(rows):
    for (a,b),x in groups(rows,['arm','control']).items():
        for scope,z in list(splits(x,False))+[('bucket='+k[0],v) for k,v in groups(x,['bucket']).items()]:
            h,n=effect(z,'H'),effect(z,'N')
            yield dict(arm=a,control=b,scope=scope,queries=len({key(r) for r in z}),worlds=n['worlds'],
                N=n['delta'],N_lo=n['lo'],N_hi=n['hi'],H=h['delta'],H_lo=h['lo'],H_hi=h['hi'],
                **{k:world_avg(z,k) for k in ('switched','cross','supported','both_gain','proxy_only')})

def whole_menu(mat,locked,db):
    # Additional sensitivity only. Even a loss in the separate H check
    # removes the whole menu in all readouts, never from the main N contrast.
    common=set.intersection(*(set(v) for v in mat.values()))
    counts=Counter(name for name,enemy in common)
    keep={k for k,n in counts.items() if n==2}
    complete_mat={g:{k:t for k,t in v.items() if k[0] in keep} for g,v in mat.items()}
    assert all(len(v)==len(keep)*2 for v in complete_mat.values())
    candidates=list(choices9(complete_mat,locked,db,set()))
    deltas=[x for x in deltas9(candidates) if (x['arm'],x['control']) in (MAIN,*CHAIN,('M999-P','history'))]
    for q in direct_enemy(complete_mat,db,locked):
        for ref,field in [('history','delta'),('V7','vs_V7'),('M999-P','vs_M999-P'),('N8','vs_N8')]:
            if ref!=q['source']:
                deltas.append(dict(q,arm=q['source'],control=ref,delta=q[field]))
    for (a,b),r in groups(deltas,['arm','control']).items():
        for panel,part in [('both',r)]+[(k[0],z) for k,z in groups(r,['panel']).items()]:
            yield dict(panel=panel,arm=a,control=b,menus=len(keep),questions=len(keep)*2,**effect(part,'delta'))

def secondary(obs,lock,db):
    mat=matrices(obs)
    m=models(lock)
    z=list(spread_across_seeds(mat,m,db))
    t=list(transfer(mat,m,db))
    return dict(seed_agreement=z,seed_summary=list(seed_summary(z)),transfer=t,transfer_summary=list(transfer_summary(t)),
        intact_menus=list(whole_menu(mat,m,db)))
