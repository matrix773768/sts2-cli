"""Compare measured training timers only over supported resource domains. No post-test model choice."""
from base import *
def costs():
 pre=readtab('pretraining-cost');ad=readtab('transfer-cost');dev=readtab('development-seed')
 rows=[]
 for s in SEEDS:
  for arm in 'DFG':
   h=next((v for v in pre if v['arm']==arm and int(v['seed'])==s),{})
   for q in (0,64,256,1024):
    r=next((v for v in ad if v['arm']==arm and int(v['seed'])==s and int(v['dose'])==q),{})
    z=next(v for v in dev if v['arm']==arm and int(v['seed'])==s and int(v['dose'])==q and v['layer']=='MV')
    base=float(h.get('train',0));labels=float(h.get('labels',0));train=float(r.get('seconds',0))
    timers=dict(generation_s=labels,pre_s=base,fit_s=train,fit_load_s=float(r.get('load_s',0)),
      pre_restore_s=float(h.get('restore',0)),pre_eval_s=float(h.get('eval_s',0)),paired_wait_s=float(h.get('wait_s',0)))
    rows.append(dict(arm=arm,seed=s,n=q,presentations=int(h.get('n',0)),updates=int(r.get('updates',0)),fit_steps_s=base+train,
      active_stages_s=base+train+labels,development=z['rate'],hits=z['hit'],out_of=z['n'],**timers))
 table('training-timers',rows)
 ext=[]
 for s in SEEDS:
  for metric in ('fit_s','fit_steps_s','active_stages_s'):
   for left,right in [('G','D'),('G','F'),('F','D')]:
    def bounds(arm):
     a=[r[metric]for r in rows if r['seed']==s and r['arm']==arm]
     return min(a),max(a)
    l0,l1=bounds(left);r0,r1=bounds(right)
    ext.append(dict(seed=s,arms=left+'-'+right,metric=metric,left_start=l0,left_end=l1,right_start=r0,right_end=r1,
      common_span=max(0,min(l1,r1)-max(l0,r0))))
 table('timer-overlap',ext)
 print(now())
if __name__=='__main__':
 with job('empirical-costs'):costs()
