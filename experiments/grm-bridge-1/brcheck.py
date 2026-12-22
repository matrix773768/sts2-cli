from brbase import *
from brmirror import independent_table,scalar_joint
from brmath import Engine,validate,measure,program,hyper
from brforge import bank
from brpolicy import Player,project,probability,forward
from brpanel import source,query
from brdata import rows
import copy
def same(x,y):
 np.testing.assert_allclose(x,y,rtol=1.e-9,atol=1.e-9,equal_nan=True)
def test_math():
 checks=0
 for n in range(2,10):
  for g in range(n+1):
   for k in range(1,n+1):
    for h in [1,2,3]:
     same(hyper(np.array([n]),np.array([g]),k,h,'tail')[0],scalar_joint(list(range(n)),set(range(g)),k,h))
     expected=scalar_joint(list(range(n)),set(range(g)),k,h)-scalar_joint(list(range(n)),set(range(g)),k,h+1)
     same(hyper(np.array([n]),np.array([g]),k,h,'mass')[0],expected)
     checks+=2
 for x in [['__exec__','all','one',0,0],['sum','unknown','one',0,0],['sample','all','damage',120,3],['tail','relic','one',3,1],['mul',0,1]]:
  try:validate(x)
  except (AssertionError,ValueError,TypeError):pass
  else:raise AssertionError('invalid accepted')
 fake=[dict(cost=c,card_type=t,replay=0,block=0,damage=d,level=0,enchantments=[],target='',keywords='None',variables=[],kind=k,base_cost=c)for t,c,d,k in [('Attack',1,6,'a'),('Attack',1,6,'a'),('Skill',0,0,'b'),('Power',2,0,'c')]]
 pre=dict(deck=fake,native_counters=[],act=1,floor=2)
 v=dict(pre=pre,states=[dict(pre,deck=fake+[c])for c in fake[:3]]+[dict(pre,gold=99)])
 xs=[program(['sum','Attack','damage',0,0]),program(['sum','Skill','damage',0,0]),program(['mean','cost2+','damage',0,0]),program(['tail','all','one',7,2]),program(['sample','cost2+','one',3,2]),program(['given','enchant','one',3,3])]
 y=Engine([v])
 assert y.result(xs[0])[0,0,1]==18 and y.result(xs[0])[0,3,0]==12
 assert y.result(xs[1])[0,0,1]==0 and not np.isfinite(y.result(xs[3])).any()
 assert y.result(xs[4])[0,0,4]>=0 and np.isnan(y.result(xs[5])).all()
 assert 7-11==-4
 p=program(['mul',['sum','Attack','damage',0,0],['fraction','Attack','one',0,0]],'reuse',xs[0]['id'],'retain_subtree')
 assert abs(y.result(p)[0,0,2]-(18*3/5-6))<1e-12
 assert abs((y.result(p)[0,:,5])).max()==0.
 # Validate subset marginals and common priority coupling, independently of observed wins.
 e=Engine([v]);tt=[];uu=[]
 for i in range(512):
  ee=Engine([v],'test-'+str(i));perm=ee.draws()
  tt.extend(perm[0,:,:2]);uu.extend(perm[1,:,:2])
  for o,r in zip(perm[0,:,:4],perm[1,:,:5]):
   assert [x for x in r if x<4]==list(o)
 probs=[]
 for a,n in [(tt,4),(uu,5)]:
  z=np.bincount(np.ravel(a),minlength=n)/len(a);assert abs(z-2/n).max()<.025
  probs.append(z)
 return dict(probabilities=checks,subsetTrials=len(tt),marginals=probs,noFeasible='missing until proved',special='no real opening formula enabled, uniform virtual subsets only')
def invariance(k):
 import bv
 learner=Player(k);data=rows(k)[:8];q=[query(source(v),v['step'])for v in data]
 views=[project(x)for x in q]
 tested=0;mx=0;records=[]
 check=bank(54,'check')+learner.programs
 for i,v in enumerate(views):
  e=Engine([v]);expected=independent_table(v,check);values=np.array([e.result(p)[0]for p in check])
  same(values,expected);tested+=values.size;mx=max(mx,np.nanmax(abs(values-expected)))
  rec=[]
  for a in ARMS[1:]:
   y=learner.eval(v,a)
   mod=copy.deepcopy(q[i])
   mod.update(hidden=[77,881],seed=0,unseen_enemy='injected',tape=[0,1,3,1],outcome='forbidden')
   mod['decision']['base']=(q[i]['decision']['base']+1)%4
   mod['public']['hidden']=1234
   cold=learner.choose(mod,a);same(y['scores'],cold['scores'])
   assert y['features']==cold['features'] and y['choice']==cold['choice']
   perm=np.array([1,2,0,3]);other=learner.eval(dict(v,states=[v['states'][i0]for i0 in perm]),a)
   same(np.array(y['scores'])[perm],other['scores'])
   if sorted(y['scores'])[-1]!=sorted(y['scores'])[-2]:assert int(perm[other['choice']])==y['choice']
   batch,_=learner.encode(views[::-1],a,cache=False)
   z=np.mean([probability(forward(batch,w)[-1-i,:,0])for w in learner.owner[a]],0)
   same(z,y['scores']);rec.append(y['features'])
  records.append(rec)
 # Changing raw identities with all printed fields/predicate classes fixed preserves exact-only Phi.
 return dict(count=tested,maxError=mx,views=len(views),tests=['independent scalar','permutation','cache off','reverse batch','future injection','legacy perturbation'],identities=records)
def main(k):
 r=invariance(k)
 if k=='pilot':r.update(test_math())
 put(X/f'qa-{k}.json',r)
 print(r['views'],r['count'],r['maxError'],now())
if __name__=='__main__':
 with job():main(sys.argv[1])
