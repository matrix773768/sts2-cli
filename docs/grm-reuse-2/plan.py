"""Lock the highest finite tier on time, memory and storage, excluding all pilot hit counts."""
from common import *
def decide():
 z=js('pilot.json');roster=codecheck('roster')
 assert z['audited']==320 and z['controls']['trees']==18750 and z['stream']['scored']==192
 assert not any(pp.exists()for pp in (path('public',i)for g in ['train','dev','main','active','stream']for i in names(g)))
 solo=z['single_n']/z['single_s'];speed=z['parallel_n']/z['parallel_s']
 assert safety()['disk']>128e9 and protected()==js('baseline.json')['protection']
 costs={}
 for k,(tr,dev,ne,n,ns,active,cont,st)in roster['tiers'].items():
  questions=ne*n*4
  production=tr*128+dev*128*(1+.21*ns)+2*questions*(1+.14*ns)+active*32*2+4*cont*(1+st)*32
  phases=dict(generation_and_fit=(tr+ne+dev+active+cont)*.55,probe_and_replay=production/max(1,speed*.65),
    pair_model=ns*min(100,tr*.65),audit=questions*.018+cont*12+active*.5,engineering_and_seal=980)
  costs[k]=dict(breakdown_s=phases,seconds=int(sum(phases.values())),estimated_peak_GB=round(.24+tr*.009+questions*.000029*ns+cont*.02,3))
 items='common.py syntax.py make.py teach.py engine.c search.py learn.py reference.py solve.py aux.py oracle.py pilot.py PROTOCOL.md plan.py roster.json pilot.json baseline.json check-out.txt offline-out.txt'
 signed('plan',dict(at=now(),choice='L+',estimates=costs,throughput=[solo,speed],tiers=roster['tiers'],reason='Full workload fits observed support, RAM and disk; no deadline. No pilot accuracy consulted.',seeds=SEEDS,threads=1,max_workers=4,available=safety(),
    arms='B H computed once, R uses each matched E list and is replayed per identity. D/E independently use pair utilities for prioritization and route allocation.',
    selection='For each of D/E independently choose highest equal-layer K32 over all 32 dev environments and all 7 identities. Tie by sum of private ranking and dispatch nanoseconds then lower rounds.',
    search='Full B order, O top 48 evidence pairs, T top 80 edited pairs, B and H top 26. All use identical public tie permutations. One five-operation block at a time. At most 128 calls.',
    train='128 environments x 128 questions. Dense paid probe union for 26/48/80 distinct pair lists. Each eligible positive and 15% negative. D removes edits and zeros last 14 features. E can additionally score edited pairs. Uniform bagged environments, 23 leaves, 0.088, 32/64/96 existing prefixes. 7x96 trees max per method. Estimate 0.5-2 minutes each. Per environment local MLP 35 epochs shared by all.',
    active='4 initial labels, 32 hypotheses precompiled without verifier from E, 1152 candidate-row evaluations shared, each policy pays 12 further labels. Common uniform order as tie break, charge even if empty.',
    stream='12 x 16 new nested teaching, 5 recurrent plus 11 decoys per block. Context rule unchanged. I/M/V balanced latent vs initial. K8/32/128. Both supported by E seed 9461.',
    time='First 4 main environments x first 10 shuffled cases and seed 9461. Paired single-thread K32, separate fresh invocation and warm per arm and cached multiarms.',
    guards='Freeze generator, main and auxiliary solver, selectors, estimator, score and all weights before all evaluation panels. Bind all predicted data before unblinding. Full cold replay requested for all three.',
    files=filegroup(items),dll=fh(TMP/'engine.dll')))
 print('L+',costs,fh('plan.json'))
if __name__=='__main__':
 with job('plan'):decide()
