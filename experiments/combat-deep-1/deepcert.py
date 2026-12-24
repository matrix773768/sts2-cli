"""Independent keyed physical replay. No policy, or borrowed simulator state."""
from pobase import *
import polab,multiprocessing.util
def verifier():
 global proof
 if 'proof'not in globals():
  from native22 import Proof
  f=resolve(read(TARGET/'build/key2/meta.json')['binary'],A)
  assert fh(f)=='b1885a8a8cc8218d43ce1a158b12cde97118d7d2d4be33ead3dbad341690a802'
  proof=Proof(f,False)
  multiprocessing.util.Finalize(proof,proof.close,exitpriority=4)
 return proof
def inspect(b,tape,matrix):
 from native22 import fight_job
 t=clock();cpu=time.process_time()
 channel=verifier();tasks=[];matches=[];stat=Counter()
 pre=b['prefix']+tape;n=len(pre)
 def push(seq,path,key,endpoint,shift=False):
  req=fight_job(b['seed'],pre+seq,b)
  req.update(act=b['act'],search=False,paired_audit=path,chance_first_c=isinstance(endpoint,str))
  if shift:req.update(tx_at=n,tx_key=key)
  else:req.update(paired_sample=key)
  assert path
  tasks.append(req);matches.append((endpoint,path))
 for cell in matrix['rows']:
  if cell['status']=='Certified':
   stat['exact']+=1;continue
  j,h=cell['j'],cell['h'];key=cell['key'];path=cell['tape']
  assert key==int(sig(['DEEP1',ZIPHASH,'outer-K',matrix['public'],h])[:15],16)
  left=0
  for at,board in cell['cs'][:matrix['depth']]:
   stop=at-len(tape)+1
   if left==stop:stat['sameStep']+=1;continue
   push(path[:left],path[left:stop],key,board,left>0);left=stop
  if 'hp'in cell:push([],path,key,cell)
 for i in range(0,len(tasks),32):
  resp=channel.check(tasks[i:i+32])
  for x,(goal,path)in zip(resp,matches[i:i+32],strict=True):
   assert len(x['actions'])==len(path)
   if isinstance(goal,str):
    assert x['status']=='verified_first_c' and x['step']==len(path)-1 and sig(x['board'])==goal,(x['status'],goal)
    stat['C']+=1
   else:
    assert x['status']=='verified'and x['win']==goal['win'] and x['hp']==goal['hp'] and x['after']==goal['after']
    stat['terminal']+=1
  stat['actions']+=sum(len(x['actions'])for x in resp)
 return dict(stat,requests=len(tasks),wall=clock()-t,host=time.process_time()-cpu)
def audit_live(v,b=None):
 w=v['world'];out=[]
 for ev in w['por'].get('decisions',[]):
  if 'decision'not in ev:continue
  entry=ev['entry']
  if b is not None:assert entry==0;el=b
  else:
   a=next(f for f in w['ov_fights']if f['step']==entry)
   act=a['entry']['act'];el=dict(seed=v['seed'],prefix=w['tape'][:entry],room=a['room'],boss=act if a['room']=='Boss'else 0,enc=a['enc'],act=act,floor=a['floor'])
  out.append(inspect(el,w['tape'][entry:ev['step']],ev))
 return out
