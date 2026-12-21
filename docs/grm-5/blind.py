from driver import *
from split5 import TRANSFER
from copy import deepcopy
from train5 import label
def locked(arm,snap=None):
 w=read('weights.json')['locks'][arm];r=OUT/'train'/arm
 assert fh(r/'end.json')==w['hash']
 key=snap or w['final'];f=r/(key+'.pt')
 assert fh(f)==read(r/'end.json')['weights'][key]
 return load(arm,f)
def test(key):
 assert (X/'weights.json').is_file()
 file=T/(key+'.gz')
 assert fh(file)==read('split.json')[key]['file']
 return read(file)
def present(records,n=7,V=True):
 # Reject any need to send labels or supervision into evaluation. Test instrument knows them, not Batch.
 rows=[(q,w)for q,w,y in records]
 a=Batch(rows);return a,a.visible(list(range(n)),V)
def identify(arm):
 return {i:read(OUT/'train'/arm/'end.json')['weights'][i]for i in read(OUT/'train'/arm/'end.json')['weights']}
def trial(arm):
 model=locked(arm);root=OUT/'test'/arm;isN=arm[0]=='N'
 assert not (root/'complete.json').exists()
 logbook=[];stages=[];clock=time.perf_counter()
 def run(net,key,records,panel,budget=64,steps=128,mode='',shuffle=0,keep=True):
  file=root/(key+'.npz');rec=root/(key+'.meta')
  if rec.exists():
   s=read(rec);assert s['sha']==fh(file);logbook.append(s);return
  x,vis=panel
  out,t=evaluate(net,x,vis,budget,steps,mode,shuffle=shuffle,trace=keep)
  if file.exists():
   with np.load(file)as z:assert all(np.array_equal(z[k],v)for k,v in out.items())
   h=fh(file)
  else:h=savearr(file,**out)
  s=dict(key=key,arm=arm,mode=mode,steps=steps,K=budget,n=len(records),sha=h,**t,peak=rss(),at=now())
  put(rec,s);logbook.append(s)
 def make(series):
  t=time.perf_counter();panel=present(series,V=model.V)
  return panel,time.perf_counter()-t
 rows=test('primary');panel,warm=make(rows)
 # New call at every budget; K is never truncated from another trajectory.
 for b in ([0]if isN else BUD):
  run(model,'main/b'+str(b),rows,panel,b)
  print(now(),arm,'main',b,flush=True)
 if not isN:
  for steps in [3,8]:run(model,'main/s'+str(steps),rows,panel,64,steps)
  for kind in ['disabled','noact','noresp','nonum','random','fixed']:
   run(model,'ablate/'+kind,rows,panel,64,128,kind)
  for kind in ['slots','irrelevant','shuffle','twin','conflict']:
   z=deepcopy(rows)
   for i,(q,w,y)in enumerate(z):
    if kind=='slots':w.append(w.pop(0))
    elif kind=='irrelevant':
     for card in w:card[3]=4-card[3]
    elif kind=='twin':
     # Substitute all authoritative responses from the paired world; keep original public inputs.
     z[i][1]=deepcopy(rows[i^1][1])
    elif kind=='conflict':
     for v in w:
      v[1]=1 if v[1]!=1 else 4;v[7]=0 if v[7]else 2
   other,_=make(z)
   if kind in ('twin','conflict'):other=(other[0],panel[1])
   run(model,'ablate/'+kind,z,other,shuffle=953 if kind=='shuffle'else 0)
 state('main-'+arm,n=len(rows),rate=len(rows)*len(logbook)/max(1,time.perf_counter()-clock),resume='test/'+arm+'/main',eta=round((time.perf_counter()-clock)*1.35))
 for key in TRANSFER:
  zz=test(key);p,_=make(zz)
  for b in ([0]if isN else BUD):run(model,'transfer/'+key+str(b),zz,p,b)
  guard()
 print(now(),arm,'transfer complete',flush=True)
 # fixed snapshots; no early use of performance
 for stage in read('weights.json')['locks'][arm]['levels']:
  l=stage['level']
  for k in ('retro'+str(l),'primary','identified','hidden','shift'):
   zz=test(k)[:128];p,_=make(zz)
   for u in sorted({0,256,512,1024,stage['steps']}):
    a=locked(arm,label(l,u))
    for b in ([0]if isN else [0,4,64]):
     run(a,f"curve/{l}_{u}_{k}_{b}",zz,p,b,keep=False)
  guard()
 # isolated, single pass. No trajectories in repository, no replay for selection.
 for k in [15,16,17]:
  key='L6-'+str(k);zz=test(key);p,_=make(zz)
  run(model,'challenge/'+key,zz,p,64 if not isN else 0,keep=False)
 put(root/'complete.json',dict(weights=fh('weights.json'),elapsed=time.perf_counter()-clock,encoding=warm,records=logbook))
 state('blind-'+arm,n=sum(s['n']for s in logbook),rate=sum(s['n']for s in logbook)/(time.perf_counter()-clock),eta=0,resume='test/'+arm+'/complete.json',peak=rss())
if __name__=='__main__':
 with job('eval-'+sys.argv[1]):trial(sys.argv[1])
