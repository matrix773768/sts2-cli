"""Supplementary paired intervals, including the measured cost of the locked calibration."""
from trajectory import *
import rp_seal12
def main():
    safe(True);gc.disable()
    meta=read(L/'review.json')
    units={x['unit']:x for x in load(meta['independent'])['units']}
    pairs=obj(L/'pairs.json.gz')
    rp_seal12.JOB=Z;rp_seal12.START=BEGIN
    # Only completed job evidence. The current audit process has no final receipt yet.
    js=[read(f) for f in (Z/'tasks').glob('rp_allocate-*/jobs/*.json')]
    assert len(js)==1 and js[0]['exit']==0
    calibration=sum(t['active']+t['cold'] for t in units.values() if t['arm']=='E' and t['stage']=='one')
    upfront=calibration+js[0]['cpu'];lock=read(Z/'lock.json')
    assert len(pairs)==lock['pairs']
    d=[];n=len(pairs)
    for p in pairs:
        row=[]
        for side in ('R','T'):
            a,b=[units[u] for u in p[side]['units']]
            assert a['h']==b['h'] and a['trial']==0 and b['trial']==1
            success=int({a['win'],b['win']}=={0,1} and bool(a['C']) and bool(b['C']))
            defeat=int(a['win']==b['win']==0)
            assert success==p[side]['hit']
            rows=[a,b]
            row.append([success,defeat,a['paid']+b['paid'],int(any(x['post'] for x in rows)),
                        sum(bool(x['post']) for x in rows),sum(bool(x['post']) and x['win'] for x in rows),
                        int(success and any(x['post'] for x in rows)),sum(len(x['post'] or []) for x in rows)])
        d.append(row)
    a=np.asarray(d)
    def metrics(x):
        val=x.sum(1);r,t=val[:,0,:],val[:,1,:]
        yield_r=3600*r[:,0]/r[:,2]
        for j,k in [(0,'confirmed_per_1000'),(1,'observed_LL_per_1000'),(3,'effect_builds_per_1000'),
                    (4,'effect_fights_per_1000_entries'),(5,'winner_effect_fights_per_1000_entries'),
                    (6,'confirmed_with_effect_per_1000'),(7,'effect_C_per_1000_entries')]:
            yield k,(t[:,j]-r[:,j])*1000/n
        for label,c in (('marginal',0),('E',calibration),('E_and_allocation',upfront)):
            yield 'delta_hits_per_hour_'+label,3600*t[:,0]/(t[:,2]+c)-yield_r
    point=dict(metrics(a[None,:,:,:]));bins=defaultdict(list)
    rng=np.random.default_rng(lock['bootstrap_seed'])
    for _ in range(100):
        ids=rng.integers(0,n,size=(100,n))
        for k,v in metrics(a[ids]):bins[k].extend(v)
    out=[]
    for k in point:
        lo,hi=np.percentile(bins[k],[2.5,97.5])
        out.append(dict(metric=k,estimate=float(point[k][0]),low=float(lo),high=float(hi)))
    reference=read(Z/'tables.json')['main']
    assert all(abs(out[0][k]-reference[z])<1e-9 for k,z in [('estimate','delta'),('low','ci_low'),('high','ci_high')])
    table('uncertainty.csv',out)
    loss=Counter();bound=Counter()
    for b in load(read(L/'slam.json')['data']):
        assert b['bound'] or b['label'] in ('auto','unbound')
        if b['label']=='admitted_gain_first':
            loss['damage']+=int(b['damage']>0)
            loss['post']+=int(b['next_C']!=None)
            loss['first']+=int(b['actual']!=None and b['actual']==b['top'])
            if b['actual']!=None and b['actual']==b['top'] and b['damage']==0 and b['next_C']!=None:
                loss['top_zero_post']+=1
                if any(m['supply'] for m in b['admitted']):loss['preset']+=1
        for k in ('damage','post_events'):
            if b[k]:bound[k]+=1
    result=dict(R=a[:,0].sum(0).tolist(),T=a[:,1].sum(0).tolist(),zero_alternatives=loss,all_zero=bound,
        samples=10000,condition='fixed table, open block bootstrap, unresolved produces no confirmed success',
        calibrate=calibration,lookup=js[0]['cpu'],evidence=sha(L/'details.json'),table=sha(L/'uncertainty.csv'))
    emit('efficiency.json',result);print(result)
if __name__=='__main__':main()
