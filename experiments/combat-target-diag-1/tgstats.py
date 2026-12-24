"""Locked estimands. Unit of resampling is a donor, never a conditional continuation."""
from pobase import *
import numpy as np,statistics
arms=['P','F','F1']
pairs=[('F1','P'),('F1','F'),('F','P')]
fields='hp win cpu drinks service wall actions submitted entriesLegal'.split()
def avg(q):return statistics.fmean(q)
def compact(r):
 v={k:r[k] for k in 'arm i j s status ok enc act room hp0 tape hp win cpu drinks service wall actions submitted roots legalMulti shift forced blocked fallback sameName newEnemy'.split()if k in r}
 v['submitted']=r.get('submitted',0)
 v['entriesLegal']=int(bool(r.get('legalMulti')))
 return v
def clean(panel,lock):
 v=defaultdict(dict)
 for r in panel:
  key=(r['i'],r['j']);name=r['arm'];assert name not in v[key]
  v[key][name]=r
 reg={i:js for i,js in lock['ids']}
 assert len(v)==lock['entries'] and len(reg)==1024
 for i,js in reg.items():
  for j in js:
   w=v[i,j];assert set(w)==set(arms)
   for k in ('s','act','hp0','room','enc'):assert len({x[k]for x in w.values()if x['ok']})<=1
 return v
def matrix(v,ids,fields):
 # All outcomes matched on the same entrance. The current release asserts complete data first.
 return np.asarray([[[avg(v[i,j][a].get(k,0)for j in js)for k in fields]for a in arms]for i,js in ids],np.float64)
def make_data(panel,lock,boot=True):
 v=clean(panel,lock)
 unresolved=[(i,j,a,r['status'])for (i,j),w in v.items()for a,r in w.items()if not r['ok']]
 ids=[(i,[j for j in js if all(t['ok']for t in v[i,j].values())])for i,js in lock['ids']]
 ids=[t for t in ids if t[1]]
 ok=[w for w in v.values()if all(r['ok']for r in w.values())]
 m=matrix(v,ids,fields);mean=m.mean(0)
 b=lock['bootstrap'];rng=np.random.default_rng(b['seed']);n=len(ids)
 if boot:
  idx=rng.integers(n,size=(b['draws'],n))
  counts=np.array([np.bincount(row,minlength=n)for row in idx],float)
  mu=(counts@m.reshape(n,-1)).reshape(-1,*mean.shape)/n
 else:mu=mean[None,:,:]
 report=dict(ancestors=n,all=len(v),resolved=len(ok),unresolved=unresolved,arms={},pairs={})
 def ci(x,y):return [float(x),*list(map(float,np.quantile(y,b['interval'])))]
 for ia,a in enumerate(arms):
  vals=[g[a]for g in ok]
  report['arms'][a]=dict(means={k:float(mean[ia,r])for r,k in enumerate(fields)},wins=sum(q['win']for q in vals),
    rawHP=avg(r['hp']for r in vals),drinks=sum(r['drinks']for r in vals),seconds=sum(r['cpu']for r in vals),fallback=sum(r.get('fallback',0)for r in vals),
    playedShift=sum(bool(r.get('shift'))for r in vals),multileg=sum(r['entriesLegal']for r in vals))
 for a,z in pairs:
  h,l=map(arms.index,[a,z]);num=mean[h];den=mean[l];flags=Counter()
  for y in ok:
   u=y[a];r=y[z]
   flags['tapeDifferent']+=int(u['tape']!=r['tape'])
   flags['hpDifferent']+=int(u['hp']!=r['hp'])
   flags['better']+=int(u['hp']>r['hp']);flags['worse']+=int(u['hp']<r['hp'])
   flags['rescued']+=int(u['win']>r['win']);flags['lost']+=int(r['win']>u['win'])
   flags['bothFail']+=int(u['win']==r['win']==0)
   flags['bothWin']+=int(u['win']==r['win']==1)
  effects={k:ci(num[r]-den[r],mu[:,h,r]-mu[:,l,r])for r,k in enumerate(fields)}
  for k in ('cpu','service','wall','actions','submitted'):
   r=fields.index(k);effects[k+'Ratio']=ci(num[r]/den[r],mu[:,h,r]/mu[:,l,r])
  report['pairs'][a+'-'+z]=dict(**flags,**effects)
 if unresolved:
  import tgsupply
  # Pre-entry max HP envelope for the affected fights, with headroom for native max HP growth.
  report['bounds']={}
  for a,z in pairs:
   for k in ['hp','win']:
    lim=[0.,0.]
    for i,js in lock['ids']:
     for j in js:
      for side,sign in [(a,1),(z,-1)]:
       it=v[i,j][side];lo=hi=it.get(k,0)
       if not it['ok']:
        hi=1 if k=='win'else 2500*100+max(500,tgsupply.acquire(i)['world']['ov_fights'][j]['entry']['board']['max_hp'])
       for q in [0,1]:lim[q]+=sign*([lo,hi]if sign==1 else[hi,lo])[q]/len(js)/len(lock['ids'])
    report['bounds'][a+'-'+z+k]=lim
 return report
def costs(r,tag):
 rows=[]
 for k in dict.fromkeys(o['arm']for o in r):
  a=[y for y in r if y['arm']==k and y['ok']];n=len(a)
  s=dict(tag=tag,arm=k,n=n);roots=sum(y['roots']for y in a)
  for key in 'cpu wall service hp win drinks steps roots physicalMenu retained rankNodes att narrow blocked triedAtt triedNarrow actions attempts branches uniqueDepth rootsTried optionHeads combatDup menus cLeaves term known fullBudget barriers firstReveals hasFirst head bQuotes bApplied cQuotes cApplied additional duels displaced override submitted bPassed cPassed dPassed rejected unpriced frontier fallback executed replans shift forced couldWin delayWin legalMulti sameName newEnemy'.split():
   s[key]=avg(o.get(key,0)for o in a)
  if tag in ('pilot','extra','mechanisms','assign'):s['publicC']=avg(o.get('publicC',0)for o in a)
  for key in ('cpu','service','wall','actions','cLeaves','submitted'):
   v=np.array([x.get(key,0)for x in a]);s[key+'50'],s[key+'95']=map(float,np.quantile(v,[.5,.95]))
  s['fallback_pct']=100*sum(y.get('fallback',0)for y in a)/roots
  s['actualcpu']=sum(o['cpu']for o in a)
  rows.append(s)
 return rows
def strata(v):
 layers=defaultdict(lambda:defaultdict(list))
 for (i,j),w in v.items():
  if not all(q['ok']for q in w.values()):continue
  r=w['P']
  for k in ('act'+str(r['act']),r['room'],r['enc'],'all','sameName='+str(r['sameName']),'newEnemy='+str(r['newEnemy']),'hasFreeP='+str(r['entriesLegal'])):
   layers[k][i].append(w)
 out=[]
 for k,x in sorted(layers.items()):
  for a,b in pairs:
   def gap(field):return avg(avg(w[a][field]-w[b][field]for w in y)for y in x.values())
   out.append(dict(group=k,contrast=a+'-'+b,donors=len(x),entries=sum(map(len,x.values())),hp=gap('hp'),win=gap('win'),cpu=gap('cpu'),potions=gap('drinks'),
     saved=sum(w[a]['win']>w[b]['win']for y in x.values()for w in y),lost=sum(w[a]['win']<w[b]['win']for y in x.values()for w in y)))
 return out
def run(*a):
 lock=read(X/'protocol.json');assert lock==read(Q/'protocol.json')
 q=[compact(z)for z in read(Q/'read/confirm.gz')]
 d=make_data(q,lock);v=clean(q,lock)
 put(X/'paired.gz',q);put(X/'primary.json',d)
 t=[]
 for k in ['pilot','timing','assign','extra','mechanisms','confirm']:
  t.extend(costs(read(Q/'read'/f'{k}.gz'),k))
 table(X/'search-cost.csv',t);table(X/'layers.csv',strata(v))
 print(now(),raw(d['pairs']).decode()[:1002])
if __name__=='__main__':
 assert make_data(read(X/'paired.gz'),read(X/'protocol.json'))==read(X/'primary.json')
 print('paired bootstrap PASS')
