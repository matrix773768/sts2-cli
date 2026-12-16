"""One irrevocable pick per two-enemy menu. Decisions see no future actual encounter."""
from metrics9 import *
from rp_lock9 import merge,decide
from fractions import Fraction

def complete(table):
    out=defaultdict(dict)
    for name,e in table:
        tier=e.split('_')[-1]
        assert tier not in out[name]
        out[name][tier]=(name,e)
    return {k:(v['ELITE'],v['BOSS']) for k,v in out.items() if len(v)==2}

def combined_rows(mat,db,lock):
    frozen=models(lock)
    choices={(q['seed'],v['id'],v['arm']):v for q in lock['predictions'] for v in q['joint']}
    menus={k:complete(row) for k,row in mat.items()}
    shared=set.intersection(*(set(menus[g]) for g in ('primary','replica','direct')))
    for panel,other in zip(NAMES,NAMES[::-1]):
        for name,(e,b) in menus[panel].items():
            u=db[name]
            hist=u['menus'][0]['history']
            elite,boss=[mat[panel][k] for k in (e,b)]
            y,d=[merge(elite[f],boss[f]) for f in ('y','death')]
            # The scores are per-enemy predicted HP for A and B, with equal weights.
            def evaluate(arm,run,x,z,actual):
                dx=max(x)-min(x);dz=max(z)-min(z)
                def pick(v):
                    if actual:return picks(v)
                    return (decide(v),)
                E=pick(x);B=pick(z)
                raw=pick(merge(x,z))
                ranged=pick(merge(x,z,True))
                if not actual:
                    v=choices[run,name,arm]
                    assert v['A']==raw[0] and v['B']==ranged[0]
                else:
                    # Exact rational arithmetic protects ties, including complementary fractions.
                    assert all(isinstance(v,Fraction) for v in x+z)
                same_id=len(raw)==len(ranged)==1 and raw==ranged
                common=len(set(raw)&set(ranged))
                change=1-common/(len(raw)*len(ranged))
                meta=dict(panel=panel,id=name,seed=u['seed'],act=u['act'],enemy='joint',region=u['region'],
                    run=run,arm=arm,direct=int(actual),history=hist,elite=e[1],boss=b[1],
                    p_elite=list(map(float,x)),p_boss=list(map(float,z)),elite_picks=list(E),boss_picks=list(B),
                    conflict=int(not set(E)&set(B)),elite_range=float(dx),boss_range=float(dz),
                    tied_enemy=int(dx==0 or dz==0),
                    tiny=int(any(0<v<=RULES['near_range_hp'] for v in (dx,dz))),
                    A=list(raw),B=list(ranged),changed=int(set(raw)!=set(ranged)),switch_independent=change,
                    same_unique=int(same_id),N=y,deaths=d,history_hp=y[hist],
                    B_minus_A=award(raw,y)-award(ranged,y),B_death_minus_A=award(ranged,d)-award(raw,d))
                for method,selection in [('A',raw),('B',ranged)]:
                    hp=award(selection,y)
                    meta.update({method+'_hp':hp,method+'_skip':float(3 in selection)/len(selection),
                        method+'_tie':int(len(selection)>1),method+'_gain':y[hist]-hp,
                        method+'_death':award(selection,d),method+'_death_diff':award(selection,d)-d[hist]})
                return meta
            for run,w in frozen.items():
                for a in MODELS:
                    yield evaluate(a,run,w[e]['p'][a],w[b]['p'][a],False)
            if name in shared:
                for arm,source in [('H8','direct'),('N8',other)]:
                    assert menus[source][name]==(e,b)
                    yield evaluate(arm,0,*[list(map(Fraction,mat[source][k]['y'])) for k in (e,b)],True)

def summary(rows):
    for (arm,),z in groups(rows,['arm']).items():
        for panel,x in [('both',z)]+[(k[0],r) for k,r in groups(z,['panel']).items()]:
            if panel=='both':
                # Same menus in both N readouts, without filling either fold.
                both={k for (k,),v in groups(x,['id']).items() if len({r['panel'] for r in v})==2}
                x=[r for r in x if r['id'] in both]
                if not x:continue
            for run,v in [('mean',x)]+[(str(k[0]),r) for k,r in groups(x,['run']).items() if k[0]]:
                # Counts are the mean per training seed and per evaluation fold.
                n=len({r['id'] for r in v})
                info={k:avg(v,k)*n for k in ('conflict','A_skip','B_skip','changed','tiny','tied_enemy','A_tie','B_tie')}
                info.update({k:world_avg(v,k) for k in ('history_hp','A_hp','B_hp','A_death','B_death',
                    'A_death_diff','B_death_diff','B_death_minus_A','switch_independent')})
                for col in ['A_gain','B_gain','B_minus_A']:
                    yield dict(panel=panel,run=run,arm=arm,menus=n,metric=col,**effect(v,col),**info)

def compare_direct(rows):
    for (panel,name),x in groups(rows,['panel','id']).items():
        d={v['arm']:v for v in x if v['direct']}
        if len(d)!=2:continue
        h,n=d['H8'],d['N8']
        for mode in ['A','B']:
            for a in ['N8','V7','M999-P','Hybrid']:
                references=[v for v in x if v['arm']==a]
                yield dict(panel=panel,mode=mode,seed=h['seed'],act=h['act'],id=name,enemy='joint',
                    arm='H8',control=a,delta=avg(references,mode+'_hp')-h[mode+'_hp'],
                    death_diff=h[mode+'_death']-avg(references,mode+'_death'))

def direct_effects(rows):
    for (mode,arm),v in groups(rows,['mode','control']).items():
        for panel,x in [('both',v)]+[(k[0],z) for k,z in groups(v,['panel']).items()]:
            d=effect(x,'death_diff')
            yield dict(panel=panel,mode=mode,arm='H8',control=arm,menus=len({r['id'] for r in x}),
                **effect(x,'delta'),death_diff=d['delta'],death_lo=d['lo'],death_hi=d['hi'])

def joint_tables(obs,lock,db):
    mat=matrices(obs)
    rows=list(combined_rows(mat,db,lock))
    comparisons=list(compare_direct(rows))
    return dict(joint=rows,joint_summary=list(summary(rows)),joint_direct=comparisons,
        direct_contrasts=list(direct_effects(comparisons)),
        small_ranges=[r for r in rows if r['tiny'] and r['changed']])
