"""One eligibility decision before any production. Wall first, then compare storage modes."""
from domain12 import *
from rp_pool12 import PLAN,RULE,put5
from rp_trial12 import EXT
from rp_history12 import KEYS
from rp_native12 import done,fast
from rp_index12 import idxset
from rp_recover12 import roster
from math import ceil
import stats12
TABLE=[
 ('XL',20000,640,256,24,72,True),('L',12000,400,192,16,48,True),
 ('M',8000,320,128,0,40,True),('S',4000,160,96,0,24,False),
 ('XS',1600,80,64,0,16,False),('pilot',400,40,24,0,8,False)]
CODE=['domain12','rp_pool12','rp_breed12','rp_history12','rp_index12','rp_recover12','rp_select12','rp_transfer12',
      'rp_native12','rp_learn12','risk12','stats12','rp_predict12','rp_lock12']
def test():
    stats12.tests()
    assert time.time()<LOCK.timestamp() and not any((JOB/'origins'/g).exists() for g in ['train','dev','held','transfer'])
    assert set(read(EXT)['seeds'])==set(read(PLAN)['order']['train'][-128:])
    assert all(read(d)['active_after']==0 for d in (JOB/'tasks').glob('*/jobs/*.json'))
    smoke=read(next(sorted((JOB/'tasks').glob('rp_smoke*/jobs/*.json'),reverse=True).__iter__()))
    assert smoke['exit']==0
    tiny=read(JOB/'design/tiny.json')
    assert tiny['exact_resume'] and tiny['device']=='cuda'
    train_step=max(t['seconds']/t['steps'] for t in tiny['rows'])
    dose=[fast(done(g)) for g in ('PN','PO')]
    assert all(v['scheduled']==v['total']['battles'] and v['complete'] for v in dose)
    rate=min(v['scheduled']/v['wall'] for v in dose)
    assert all(r['evolved']>0 and r['evolution']>0 for r in read(JOB/'study/pilot.json')['rows'])
    def elapsed(module):
        t=read(next((JOB/'tasks').glob('rp_'+module+'12-*/jobs/*.json')))
        return t['stop']-t['start']
    source=elapsed('trial')/128
    pair=elapsed('breed')/4
    roots=fast(roster('pilot-breed'))['stats']
    breed=(fast(idxset('pilot-breed'))['wall']+roots['wall'])/4
    old=fast(roster('restore'))['stats']['wall']*8
    constraints=dict(dispatch=CUTOFF.timestamp(),data=DATA.timestamp(),predictions=PRED.timestamp(),
        floor=FLOOR,hard=FLOOR-10000000000,external=EXTERNAL,seal=SAFE,workers=2300000000)
    when=time.time()
    free=gate(2300000000)
    rows=[]
    for name,t,dev,held,tr,pairs,k4 in TABLE:
        origins=ceil(t/7)+ceil(dev/3.5)+held+tr
        train=(9 if k4 else 6)*t+16*dev
        validation=held*256+tr*2048
        prep=source*origins+(pair+breed)*pairs+old+tr*4
        gather=prep+train/rate+420
        optim=min(8192,max(512,ceil(12*t/32)))*(12 if k4 else 9)*train_step+600
        verify=validation/rate+200
        main_validate=held*256/rate+180
        after=(train+held*256)*56000+pairs*46000000+origins*700000+1600000000
        peak=after+tr*2048*56000
        budget=when+gather
        valid=(budget<=DATA.timestamp() and budget+optim<=PRED.timestamp() and budget+optim+main_validate<CUTOFF.timestamp())
        full=valid and budget+optim+verify<CUTOFF.timestamp()
        rows.append(dict(tier=name,T=t,k4=k4,dev=dev,pairs=pairs,cap=120,
           count=dict(train=ceil(t/7),dev=ceil(dev/3.5),held=held,transfer=tr),labels=train+validation,
           prep_s=prep,gather_s=gather,train_prediction_s=optim,confirmation_s=verify,primary_s=main_validate,
           main_ok=valid,clock_ok=full,main_bytes=after,peak_bytes=peak))
    spec=next(v for v in rows if v['main_ok'])
    effective=free-EXTERNAL-SAFE-constraints['workers']
    assert spec['main_bytes']<effective-FLOOR
    tr=spec['count']['transfer'] if spec['clock_ok'] and spec['peak_bytes']<effective-FLOOR else 0
    selected=dict(spec,count=dict(spec['count'],transfer=tr))
    print('Tiers',[(x['tier'],round(x['gather_s']),round(x['train_prediction_s']),round(x['confirmation_s']),x['main_ok'],x['clock_ok']) for x in rows],flush=True)
    return dict(**selected,timing=constraints,free=free,assessed=when,alternatives=rows,rate=rate,step=train_step,
         pilot=dict(per_natural=source,pair=pair,pair_recovery=breed,old_recovery=old,units=[pin(done(p)) for p in ['PN','PO']],
            tiny=pin(JOB/'design/tiny.json'),engineering=pin(EXT),origins=pin(PLAN),keys=pin(KEYS)),
         limits={'train':None,'dev':8,'held':None,'main-breed':None,'old':96},
         prefixes=[t for _,t,*_ in TABLE if t<=spec['T']],
         script_base=HEAD,scripts={p+'.py':sha(HERE/(p+'.py')) for p in CODE},
         protocol=sha(CONTRACT),model=read(JOB/'design/tiny.json')['config'],policy=sha(POLICY),
         production=dict(workers=12,readers=2,origin=10,breed=8,preflight=10,depth=3,replicates=2,n=8),
         source='new historical order, fresh Natural and H on first paired seeds independently, dev and held disjoint',
         arm='V7 minus Mix-Card expected HP losses. Initial then eight epochs of validation, lowest dev cost, earliest tie',
         attrition='Exclude technical holes only. Largest equal complete label budget, invalid K3 removes its block. Hash trim.',
         primary='world equal; all locked timepoints must be complete. Both folds >0, n>=48, lower two-sided CI>0. PCG64(120012) 10000.',
         secondary='Natural-Card, Mix-Abs, Mix-K4, history, skip, uniform, paired direct, ensemble, separate, per run and time',
         transfer='RP11 two independent encounter-specific choices by M, X and greedy prefix for V7 and Mix-Card. M8 and X8 cross-fit',
         degrade='omit transfer; shrink T using the predeclared nested prefixes, retain the held assignment; then remove K4. No post-selection dose changes.')
if __name__=='__main__':
    v=test()
    print(v['tier'],v['count'],v['free'],v['peak_bytes'],v['rate'],flush=True)
    assert not RULE.exists()
    if sys.argv[1]=='lock':
        print(put5(RULE,dict(v,created=now().isoformat())),flush=True)
