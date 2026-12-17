"""Use measured costs only. Select the largest feasible predeclared experiment."""
from trajectory14 import *
from reference import rp14_metrics as ref
import csv
def lock14():
    fixed()
    safe()
    assert not LOCK14.exists() and not FIT.exists()
    assert all(factor(t,True)==ref.lr_factor(t,True) for t in range(1,4500)) and BETA==ref.BETA
    pilot=read(RES/'pilot.json')
    assert all(pilot['optimizer_identity'][k] for k in ['net','opt','cpu','cuda'])
    assert read(RES/'evidence.json')['previous']==PREVHASH
    samples=read(RES/'pairs.json')['pairs']
    assert [p['salt'] for p in samples]==['1401','1402'] and all(p['eligible'] for p in samples)
    with (RES/'historic_identity.csv').open(encoding='utf8') as f:
        baseline=list(csv.DictReader(f))
    assert len(baseline)==9
    per_step=max(.026,max(x[2] for x in pilot['step'][-4:])*1.4)
    per_fit=math.ceil(per_step*4499+9*max(1.,max(pilot['observe'])+max(pilot['save']))+10)
    per_pair=max(float(x['total_s']) for x in baseline)
    evaluation=1.35*per_pair+.26
    at=math.ceil(elapsed())
    used=sum(f.stat().st_size for p in [JOB,HOME] for f in p.rglob('*') if f.is_file())
    free=shutil.disk_usage(JOB).free
    scenarios={}
    for name,amount in [('L',24),('M',18),('S',12),('min',6)]:
        reads=math.ceil(2*amount*9*evaluation)
        space=int(110e6*amount+400e6)
        wall=at+amount*per_fit+2*reads+1050+1500
        valid=wall<=10800 and used+space<4e9 and free-space>112e9
        scenarios[name]=dict(runs=amount,seconds=wall,free_after_reserve=free-space-2000000000,
            fit_s=amount*per_fit,score_s=reads,audit_s=reads,other=1050,reserved=1500,added_bytes=space,eligible=valid)
    tier=next(k for k,v in scenarios.items() if v['eligible'])
    groups=list(pools())[:dict(L=6,M=4,S=2,min=1)[tier]]
    runs=[[p,s,m] for p in groups for s in r.RUNS for m in ('AB' if p in ['full','half'] else 'B')]
    assert len(runs)==scenarios[tier]['runs']
    spec=dict(tier=tier,scenarios=scenarios,used_s=at,at=now().isoformat(),start=START.isoformat(),end=END.isoformat(),
       cutoff=CUTOFF.isoformat(),initial=META,per_fit_s=per_fit,per_step=per_step,per_pair_s=evaluation,
       free=free,allocation={k:digest(v) for k,v in pools().items()},runs=runs,
       recipe=sig(CFG),cfg=CFG,steps=4499,points=POINTS,beta=BETA,ema='separate FP32 V7 clone after each step, trainable only, buffers copied',
       lr='A/C multiplier 1. B/D 1 through 2250 then .1+.45*(1+cos(pi*(t-2250)/2249)), graph excludes AdamW',
       monitor='first 1024 in arm; full development 400; minimum nonzero dev MSE then earliest step per seed/group',
       primary='full 4499 held mean-world paired MSE[A]-MSE[D]. equal options, enemies, seeds, worlds.',
       inference='historical only. lower bound >0, both ordinary folds >0, >=2 seeds positive to recommend independent retest.',
       resample=dict(seed=140014,n=10000,order='ascending integer world',CI=[.025,.975]),
       X='transfer 23 worlds, 64 complete endpoints, enemy-specific argmin; ties lexicographic. G per prefix. Tied pairs score half.',
       comparisons=['A-B','A-C','B-D','C-D','A-D','B-D-A+C','half-full','dense-wide D per salt'],
       slices='early/late per assigned held window, act, enemy, all dead, A/B split pair gaps >15 scored on opposite fold',
       tie_break='first index',order=sha(ORDER),indices=sha(PLAN14),policy=sha(POLICY),
       sources={k.name:sha(k) for k in RES.iterdir() if k.is_file()},
       cache={k:sha(CACHE/(k+'.json')) for k in ('train','dev','held','transfer')},
       scripts={k.name:sha(k) for k in HOME.glob('*.py')})
    emit('protocol.json',spec)
    print(tier,sha(LOCK14),at,scenarios[tier],flush=True)
if __name__=='__main__':lock14()
