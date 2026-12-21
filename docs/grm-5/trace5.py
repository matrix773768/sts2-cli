"""Objective paid-call and stack ledger for one non-challenge record."""
from blind import *
from mentor import program,expression
from world import GOAL,RED
def fetch(arm,key):
 path=OUT/'test'/arm;f=path/(key+'.npz')
 assert fh(f)==read(path/(key+'.meta'))['sha']
 with np.load(f)as z:return dict(z)
def replay_record(qw,seq,k):
 q,w=qw[:2];d=Batch([(q,w)])
 vm=VM(d.q,d.n,d.hidden,k)
 deps=[];trace=[]
 for code in seq:
  i=int(code)
  if i<0:break
  assert not vm.done[0]
  op=OPS[i];pre=int(vm.sp[0]);a=int(vm.cost[0,0])
  vm.step(np.array([i]),np.array([0]),np.array([0.]))
  top=int(vm.sp[0]);row=vm.st[0,top]
  value=[unpack(x)for x in row if x!=MISSING]if top>0 else []
  calls=int(vm.cost[0,0]-a)
  if vm.fail[0]:refs=[]
  elif i<10:
   refs=[];deps.append(len(trace))
  elif op=='swap':
   refs=deps[-2:];deps[-2:]=refs[::-1]
  elif op=='think':refs=[]
  elif op in ('return','neural'):refs=deps[-1:]if op=='return'else []
  elif op=='dup':refs=deps[-1:];deps.append(len(trace))
  else:
   nr=pre-top+1;refs=deps[-nr:]if nr else []
   if nr:del deps[-nr:]
   deps.append(len(trace))
  trace.append(dict(version=len(trace)+1,op=op,refs=refs,paid=calls,top=value,error=int(vm.fail[0])))
 return trace
def story(arm,idx,j,k=64):
 assert arm[0]!='N'
 panel=test('primary');record=panel[idx]
 preds=fetch(arm,'main/b'+str(k))
 seq=preds['ops'][j,idx]
 a=preds['answer'][j,idx];err=int(preds['status'][j,idx])
 q,w,y=record
 return dict(arm=arm,seed=IDS[j],K=k,index=idx,group=idx//4,question=[GOAL[q[0]],RED[q[1]],*q[2:]],truth=y,submission=unpack(a)if err==0 else None,error=err,trace=replay_record(record,seq,k))
if __name__=='__main__':
 print(json.dumps(story(sys.argv[1],*map(int,sys.argv[2:])),ensure_ascii=False,indent=2))
