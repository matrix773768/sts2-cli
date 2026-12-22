"""Grammar witnesses and costs. These program IDs cannot enter the frozen automatic library."""
from db import *
import brmath as bm,brmirror,dhuman as hh,dfeature as ft,dfolds,brdata
def stats():
 lock('auto')
 n=['sum','all','one',0,0];k=['sum','Power','one',0,0];one=['mean','all','one',0,0]
 # Reachable on every non-empty deck. The position tree is balanced.
 pos=['ratio',['add',n,one],['add',k,one]]
 flag=['ge',['sub',n,n],k]
 p=[bm.program(x,'human')for x in [pos,flag]]
 for q in p:
  print(q['id'],q['expr']);bm.validate(q['expr'])
 v=ft.views('development');eng=bm.Engine(v)
 a,b=hh.measure(v);z=hh.measure(v,'repeat')[1];rows=[]
 for i,r in enumerate(p):
  t=eng.result(r)
  np.testing.assert_allclose(t[:,:,:3],b[:,:,i],atol=1e-10)
  for j in range(16):np.testing.assert_allclose(t[j],brmirror.independent_table(v[j],[r])[0],atol=1e-10)
  for mode in ['network','plain']:
   pool=read(U/f'guard/{mode}.gz')
   seen=sum(r['id']==s['id'] for s in pool['bank'])
   rows.append(dict(name=hh.NAMES[8+i],mode=mode,ast=raw(r['expr']).decode(),id=r['id'],valid=len(v)*4,scalar=16*4,proposal=int(r['id']in pool['pool']),tested=seen,shape='balanced: not generated'if i==0 else 'left chain: reachable'))
 tab('extra-grammar',rows)
 rows=[];timing=[]
 for cohort,vs in [('fit',ft.views('fit')),('development',v)]:
  ct=Counter()
  for j,x in enumerate(vs):
   for y in x['states']:
    c=y['deck'];ct['cards']+=len(c);ct['negative']+=sum(z['cost']<0 for z in c);ct['noPower']+=not any(z['card_type']=='Power'for z in c)
  rows.append(dict(cohort=cohort,states=len(vs)*4,**ct))
 tab('negative-cost',rows)
 for name in ['H0','extra','O8','S8','T8']:
  ps=hh.H0 if name=='H0'else (ft.auto()[name[0]][:8]if name!='extra'else [])
  def run(v0):
   e=bm.Engine([v0]);out=[]
   if not ps:return [hh.values(a,q)for a,q in hh.hands(v0,'online')]
   return [e.result(p)for p in ps]
  times=[]
  for w in v:
   t=time.perf_counter_ns();run(w);times.append((time.perf_counter_ns()-t)/1e3)
  timing.append(dict(group=name,n=len(times),mean_us=np.mean(times),median_us=np.median(times),p95_us=np.quantile(times,.95)))
 tab('feature-cost',timing)
def stratify():
 from dold import score,predict,load
 import brpolicy
 p=brpolicy.Player('fit');out=[]
 for k in ('fit','development'):
  d=load(k);r=[x for x in readtab('parents')if x['section']==k]
  for arm in ['X','Phi','M']:
   prob=predict(d,p,arm)
   for label in ['history','original-supplement','mixed']:
    idx=[int(x['slot'])for x in r if ('history'if x['legacy']=='1'else 'original-supplement'if 'order-v2'not in x['versions']else 'mixed')==label]
    if idx:out.append(dict(arm=arm,k=k,source=label,all=len(idx),**score(prob[idx],d['y'][idx])))
 tab('source-scores',out)
if __name__=='__main__':
 with job():stats();stratify()
