"""Full-tier selection before development and any test construction."""
from syntax import *
if __name__=='__main__':
 with job('tier'):
  a=js('pilot.json');codecheck('roster')
  assert not any(file('public',k).exists()for tag in ('train','dev','test','deep')for k in names(tag))
  assert a['audited']==28 and a['negative']==10 and a['toy']==18750
  assert all('different rows 0' in Path(k+'-order.txt').read_text()for k in ('first','second'))
  signed('plan',dict(at=now(),tier='L+',profile=js('roster.json')['shape'],nseed=5,seeds=SEEDS,cpu=js('baseline.json')['cpu'],gpu=False,threads_per_job=1,parallel_max=4,space=safety(),pilot=a,
    rationale='Full suggested workload fits. A shared 6.1 ms per query, 0.091 ms online per arm on the short pilot model. Deep four arms 45 ms per query. No evidence for reducing either panel.',
    estimated_seconds_remaining=[1200,3200],expected_extra_GB=[1,7],disk_hard=100000000000,
    work=dict(local_mlp='one per environment/panel, 35 epochs; ~0.3 s plus nested inference if applicable',schedule='5 paired environment bags, S/A 10 x 72 trees maximum, first 12 blocks all, later 1/12 unconditioned sample, 20% A feedback dropout',upper_seconds_per_seed=[5,90],baselines='no training, same support MLP',B='zero cross-env fit; 14 point ordered log-odds bonus for repeated triples',weak='positive votes only, no padding; if empty use tied scores'),
    choose='Try matched prefixes 24,48,72 by pooled A+S dev success K32, smallest on tie. W grid per protocol. No retuning on test.',
    statistics=dict(resamples=10000,seed=820242,methods=MAINS,blind='both tracks before reveal',levels=[8,32,128,512],timer='first 8 A and first 4 B environments, first 12 opaque tasks, interleave methods; hash-gated replays'),
    files=filegroup('common.py syntax.py kernel.c student.py dispatcher.py rank.py fit.py generate.py plan.py pilot.py pilot_initial.py baseline.json roster.json pilot.json PROTOCOL.md first-order.txt second-order.txt'),library=fh(TMP/'search.dll')))
  print('tier locked',fh('plan.json'))
