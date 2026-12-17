"""Read locked scores only. Primary and factorial contrasts use the same ascending whole-world draws."""
from base14 import *
from collections import defaultdict
import numpy as np
import metrics14 as m
from reference import rp14_metrics as ref
import csv,math
def readtables(k):
    with (RES/(k+'.csv')).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def avg(z,axis):
    n=np.isfinite(z).sum(axis)
    return np.divide(np.nansum(z,axis),n,out=np.full(n.shape,np.nan),where=n>0)
def cell(z):
    good=z[np.isfinite(z)]
    return float(good.mean()) if len(good) else None
def series(names,vals,base,table):
    for i,k in enumerate(names):
        d={key:cell(z[:,i]) for key,z in vals.items()}
        for key in ['mse','ensemble_mse']:
            if key in d:
                d[key[:-3]+'rmse']=math.sqrt(d[key]) if d[key]>=0 else None
        if 'big_rank' in vals:d['big_worlds']=int(np.isfinite(vals['big_rank'][:,i]).sum())
        table.append(dict(**base,model=k,**d))
def slices(rows,dead,observed):
    acts=np.asarray([x['act'] for x in rows])
    enemies=np.asarray([x['enemies'] for x in rows])
    allmask=np.ones_like(enemies,dtype=bool)
    elite=np.zeros_like(allmask);elite[:,0]=True
    for act,mask in [('all',allmask),('A1',acts[:,None]==1),('A2',acts[:,None]==2)]:
        for label,g in [('both',allmask),('elite',elite),('boss',~elite)]:yield act,label,mask&g
    for enemy in sorted(set(enemies.ravel())):yield 'enemy',enemy,enemies==enemy
    if 'window' in rows[0] and rows[0].get('window')!=None:
        slots=np.array([x['window'] for x in rows])
        for act in (1,2):
            for j,stage in enumerate(('early','late')):
                yield f'A{act}'+stage,'both',allmask&((acts==act)&(slots==j))[:,None]
    zero=dead.all((1,3,4))
    yield 'saturated','all_dead',zero
    yield 'saturated','other',~zero
    a=observed.mean(-1)
    for f in range(2):
        for flag in (True,False):
            cut=np.ptp(a[:,f],axis=-1)>15
            yield 'fold'+str(f+1),('range_gt15' if flag else 'range_le15'),(cut==flag)
def vector(z,mask):
    sh=(len(mask),)+(1,)*(z.ndim-2)+(2,)
    return avg(np.where(mask.reshape(sh),z,np.nan),-1)[np.any(mask,1)]
def report_set(panel,point,names,values,per,choice,rows,y,dead,tables):
    final=point=='4499'
    for scope,target,mask in slices(rows,dead,y):
        if not mask.any():continue
        if not final and (scope!='all' or target!='both'):continue
        n=int(mask.any(1).sum())
        base=dict(panel=panel,step=point,scope=scope,target=target,worlds=n,root_enemies=int(mask.sum()))
        scores={k:vector(v,mask) for k,v in values.items()}
        series(names,scores,base,tables['metrics'])
        if scope in ('enemy','all','A1','A2'):
            init={k:vector(per[k],mask) for k in ('mse','common','local','bias','x','foldA','foldB','xA','xB','rank','span')}
            for j,seed in enumerate(m.SEEDS):
                series(names,{k:x[:,:,j] for k,x in init.items()},dict(base,seed=seed),tables['seeds'])
        for left,right,a,b in m.pairs(names):
            if scope not in ('all','A1','A2') and not (left=='full/A' and right=='full/D'):continue
            d=dict(base,left=left,right=right)
            keys=['mse','common','local','ensemble_mse','spread','spread_common','spread_local',
                 'x','ensemble_x','rank','foldA','foldB','xA','xB','span','gap','seed_switch']
            if panel=='transfer':keys+=['g','x_over_g','top4']
            for k in keys:
                delta=scores[k][:,a]-scores[k][:,b]
                if k in ('rank','x_over_g'):delta=-delta
                d[k]=float(delta.mean())
                if k in ('mse','common','local','ensemble_mse','spread','rank','x','ensemble_x','x_over_g') and n>1:
                    _,d[k+'_lo'],d[k+'_hi']=m.interval(delta)
            changed=choice[:,a]!=choice[:,b]
            d['switch']=float(vector(changed[:,:3],mask).mean())
            d['ensemble_switch']=float(vector(changed[:,3],mask).mean())
            if scope=='all' and target=='both':
                gap=(scores['mse'][:,a]-scores['mse'][:,b]) if panel=='held' else (scores['x'][:,a]-scores['x'][:,b])
                d.update(better=int((gap>0).sum()),worse=int((gap<0).sum()),same=int((gap==0).sum()))
                if final and left=='full/A' and right=='full/D':
                    for j,w in enumerate(rows):
                        tables['paired_worlds'].append(dict(panel=panel,seed=w['seed'],act=w['act'],mse=scores['mse'][j,a]-scores['mse'][j,b],
                           x=scores['x'][j,a]-scores['x'][j,b],delta=gap[j],loo=(gap.sum()-gap[j])/(len(rows)-1)))
            tables['comparisons'].append(d)
        if scope=='all' and target=='both':
            for prefix in ['full/','half/']:
                if prefix+'A' not in names:continue
                i,j,k,l=[names.index(prefix+v) for v in 'ABCD']
                row=dict(base,pool=prefix[:-1])
                for key in ('mse','common','local','spread','ensemble_mse','x'):
                    a,b,c,d=[scores[key][:,ii] for ii in (i,j,k,l)]
                    row[key],row[key+'_lo'],row[key+'_hi']=m.interval((b-d)-(a-c))
                tables['interactions'].append(row)
def analyze(panel,tables):
    safe(False)
    cfg=read(LOCK14)
    ix={int(n):i for i,n in enumerate(cfg['points'])}
    stops={(r['pool'],int(r['seed']),r['group']):ix[int(r['step'])] for r in readtables('stopping')}
    with np.load(RES/(panel+'.npz')) as data:
        z=data['pred'];world=data['world']
    with np.load(LAST/(panel+'.npz')) as original:
        assert np.array_equal(original['world'],world) and np.all(np.diff(world)>0)
        y=original['loss'].astype(float)
        dead=original['dead'].astype(bool)
    byid={x['seed']:x for x in fast(LAST/'roots.json.gz')[panel]}
    rows=[byid[w] for w in world]
    assert len(rows)==(117 if panel=='held' else 23)
    for code,point in [*enumerate(map(str,cfg['points'])),('early','early')]:
        names,p=m.readouts(cfg['runs'],stops,z,code)
        vals,per,choice=m.summarize(p,y,dead,point in ('4499','early'))
        if point in ('4499','early'):
            other=ref.stats(p[...,-y.shape[3]:],y)
            for k,q in other.items():np.testing.assert_allclose(q,vals[k],atol=1e-9,rtol=0)
            if point=='4499':
                fields=list(vals)
                array(panel+'_worlds.npz',dict(world=world,enemy=np.array([u['enemies'] for u in rows]),
                     models=np.array(names),values=np.stack([vals[k] for k in fields],axis=-1),fields=np.array(fields),choice=choice.astype('uint8')))
                a=names.index('full/A');d=names.index('full/D')
                result={}
                for key in ['mse','x','ensemble_mse','ensemble_x','rank','common','local','spread','spread_common','spread_local']:
                    vec=(vals[key][:,a]-vals[key][:,d]).mean(-1)
                    result[key]=m.interval(-vec if key=='rank' else vec)
                    if key in ('mse','x'):
                        np.testing.assert_allclose(result[key],ref.interval(vec),rtol=0,atol=1e-10)
                        result[key+'_seeds']=(per[key][:,a]-per[key][:,d]).mean((0,2)).tolist()
                for key in ('foldA','foldB','xA','xB'):
                    result[key]=float((vals[key][:,a]-vals[key][:,d]).mean())
                result['n']=len(world)
                result['switch']=float((choice[:,a,:3]!=choice[:,d,:3]).mean())
                if panel=='held':result['retest']=result['mse'][1]>0 and min(result['foldA'],result['foldB'])>0 and sum(x>0 for x in result['mse_seeds'])>=2
        report_set(panel,point,names,vals,per,choice,rows,y,dead,tables)
    print(panel,'A-D',result['mse'],result['x'],flush=True)
    return result
def external(tables):
    cfg=read(LOCK14)
    runs=[row for row in cfg['runs'] if row[0] in ('half','full')]
    old13=HOME.with_name('outer-replay-13a')/'results'
    for panel in ('held','transfer'):
        with np.load(RES/('rp12_'+panel+'.npz')) as data:z=data['pred']
        file=R12/'results/panel.npz' if panel=='held' else old13/'observed12.npz'
        with np.load(file) as prior:
            w=prior['world'];y=prior['net' if panel=='held' else 'loss']
        bad=set(w[~np.isfinite(y).all((1,2,3,4))])
        keep=np.array([s not in bad for s in w])
        names,est=m.readouts(runs,{},z[:,None],0)
        vals,_,choice=m.summarize(est[keep],y[keep],None,False)
        worlds=np.unique(w[keep])
        assert len(worlds)==(163 if panel=='held' else 16)
        # Repeated RP12 timepoints are averaged per root before inference.
        def reduce(x):return np.array([x[w[keep]==s].mean(0) for s in worlds])
        scores={k:reduce(x.mean(-1)) for k,x in vals.items()}
        d=dict(panel=panel,worlds=len(worlds),times=int(keep.sum()))
        series(names,scores,d,tables['lookback'])
        for left,right,a,b in m.pairs(names):
            row=dict(d,left=left,right=right)
            for key in ('mse','common','local','x','ensemble_mse','spread'):
                row[key],row[key+'_lo'],row[key+'_hi']=m.interval(scores[key][:,a]-scores[key][:,b])
            tables['lookback_paired'].append(row)
def main14():
    fixed();safe(False)
    tables=defaultdict(list)
    assert sha(JOB/'selection.json')==read(JOB/'scores.json')['selection']
    result={k:analyze(k,tables) for k in ['held','transfer']}
    external(tables)
    for k,items in tables.items():table(k+'.csv',items)
    emit('summary.json',dict(**result,protocol=sha(LOCK14),primary='held/full/A-D/4499',historical_only=True,
                   stopping=sha(RES/'stopping.csv'),selection=sha(JOB/'selection.json')))
if __name__=='__main__':main14()
