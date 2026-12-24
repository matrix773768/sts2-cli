"""Independent reader B: direct inversion of the raw donor receipts. Does not call the estimators."""
from pobase import *
import numpy as np,gc,statistics
ARMS=['P','F','F1']
FEATURES=['hp','win','cpu','drinks','service','wall','actions','submitted']
def verify_one(arg):
 gc.disable()
 i,js=arg;p=Q/'trials/confirm';index=read(p/'index'/f'{i}.gz');y={}
 for id0,j,name,s,status,ref in index:
  assert j in js and id0==i
  f=resolve(ref,p);a=read(f);r=a['record'];w=r['world'];z=r['proof'];s0=w['settled'][0];actor=w['por']
  assert name in ARMS and a['seed']==s and s==r['seed']and r['status']==status
  assert r['verification']=='FULL'and r['verified']and z['actual'] and z['outside']
  assert w['por']['counts']==[0,0] and w['por']['cap']==192 and w['por']['mode']==2
  assert all(a['cfg'][k]==q for k,q in PARENT.items())
  assert a['cfg'].get('changes')=={'P':None,'F':0,'F1':1}[name]
  assert not a['cfg']['detail_target']and 'tx_force'not in a['cfg']and not a['cfg'].get('alternate')
  assert z['boundary']['end']==w['ov_end'] and z['boundary']['steps']==len(w['tape'])+r['offset']
  assert z['settlement']['status']=='verified'and s0['hp']==z['trace']['settlements'][-1][1]==z['settlement']['hp']
  assert [b[2]for b in s0['actions']]==z['settlement']['actions']
  assert max(0,s0['hp'])==s0['hp']and bool(s0['hp'])==s0['win']==(status!='Death')
  assert not any(r['step']!=t or r['ix']!=w['tape'][t]or r['mask']==r['ix']for t,r in enumerate(w['tg']))
  assert sum(e['hp']>0 for e in w['tg'][0]['b']['enemies'])>=2
  samples=0
  for k in ['b','c']:
   a0=sum(len(c['samples'])for c in r['result'][k+'_receipts'])
   done=z['counts'].get(k+'_passed',0)
   assert done<=a0 and done==z['counts'].get(k+'_submitted',0)
   samples+=done
  samples+=z['extra']['passed'];assert z['extra']['passed']==z['extra']['submitted']
  ans=[s0['hp'],int(status!='Death'),r['cpu']/1000000000,sum(t[2].startswith('DrinkPotion')for t in s0['actions']),r['service_s'],r['wall'],r['result']['search_steps'],samples]
  assert (j,name)not in y;y[j,name]=(ans,sig(w['tape']),sig(w['audit_root_public']),s)
 assert len(y)==len(js)*3
 for j in js:assert len({y[j,k][2:]for k in ARMS})==1
 return y
def review(sample,report,lock):
 assert not report['unresolved']
 labels=[(1,0),(2,0),(2,1)]
 unit=np.array([[[statistics.fmean(sample[i][j,k][0][pos]for j in js)for pos in range(len(FEATURES))]for k in ARMS]for i,js in lock['ids']])
 n=len(unit)
 assert (n,unit.shape[1])==(1024,3) and sum(len(t)for t in sample.values())==14634
 rng=np.random.default_rng(24122651)
 mu=unit.mean(axis=0)
 for k,name in enumerate(ARMS):
  assert np.allclose(mu[k],[report['arms'][name]['means'][m]for m in FEATURES],rtol=1e-10,atol=1e-10)
 # Generate the same stream in independent chunks, direct row indexing and averaging (no frequency matrix).
 sampled=np.empty((10000,3,len(FEATURES)))
 for l in range(0,len(sampled),25):
  seq=rng.integers(0,n,size=(25,n))
  sampled[l:l+25]=np.mean(unit[seq],axis=1)
 errors=[];deltas={}
 for k,a in labels:
  key=ARMS[k]+'-'+ARMS[a];reportpair=report['pairs'][key];deltas[key]={}
  for j,name in enumerate(FEATURES):
   def check(field,expect,draws):
    ordered=np.sort(draws)
    assert len(ordered)==10000
    v=[float(expect),float(ordered[249]*.025+ordered[250]*.975),float(ordered[9749]*.975+ordered[9750]*.025)]
    errors.extend(abs(x-y)for x,y in zip(v,reportpair[field],strict=True))
    deltas[key][field]=v
   check(name,np.mean(unit[:,k,j]-unit[:,a,j]),sampled[:,k,j]-sampled[:,a,j])
   if name+'Ratio'in reportpair:check(name+'Ratio',mu[k,j]/mu[a,j],sampled[:,k,j]/sampled[:,a,j])
  c=Counter()
  for i,js in lock['ids']:
   for j in js:
    u=sample[i][j,ARMS[k]];b=sample[i][j,ARMS[a]]
    c['tapeDifferent']+=int(u[1]!=b[1])
    c['rescued']+=int(u[0][1]>b[0][1]);c['lost']+=int(u[0][1]<b[0][1]);c['bothFail']+=int(u[0][1]==b[0][1]==0)
  assert all(v==reportpair[h]for h,v in c.items())
 assert max(errors)<1e-8,max(errors)
 return dict(donors=n,arms=3,maxError=max(errors),checks=len(errors),pairs=deltas,method='direct resampled rows; explicit order statistics, linear interpolation; random keys never clustered separately')
def run(w='6'):
 lock=read(X/'protocol.json');v={}
 with ProcessPoolExecutor(int(w))as pool:
  for n,((i,js),rows)in enumerate(zip(lock['ids'],pool.map(verify_one,lock['ids']),strict=True),1):
   v[i]=rows
   if n%64==0:progress('independent source statistics',n=n,total=len(lock['ids']));check()
 for x in read(X/'paired.gz'):
  a,h,_,s=v[x['i']][x['j'],x['arm']]
  assert x['s']==s and x['tape']==h
  assert all(abs(x[k]-y)<1e-9 for k,y in zip(FEATURES,a))
 out=review(v,read(X/'primary.json'),lock)
 put(X/'independent.json',out);print(now(),out['checks'],out['maxError'])
