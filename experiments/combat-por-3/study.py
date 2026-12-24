"""Prospective estimator. Accepts only independently certified records and does not run the simulator."""
from panel import *
from itertools import groupby
from work import donor
def bands(tag):
 p=Q/'review'/tag;d=read(p/'done.json');s=read(Q/'runs'/tag/'plan.json')
 assert d['plan']==fh(Q/'runs'/tag/'plan.json') and d['metrics']==RM
 seen=set()
 for ids,bunch in groupby(enumerate(d['blocks']),key=lambda a:tuple(a[1]['ids'])):
  m=defaultdict(dict)
  for g,b in bunch:
   assert [b['k'],list(ids)]==s['groups'][g]
   block=read(p/f'{g}.gz');assert [r['i']for r in block]==list(ids)
   for r in block:
    assert r['arm']==b['k'];m[r['i']][r['arm']]=r
  assert all(set(m[i])==set(s['names']) and i not in seen for i in ids)
  for i in ids:
   a=m[i];p0=a.get('P',a.get('source',a[s['names'][0]]))
   assert all(r['i']==i and r['seed']==p0['seed']and r['units']==p0['units']and r['role']==p0['role'] for r in a.values())
   if tag in ('fights','Dfight'):assert p0['role']==donor(i)
   if tag in ('roots','Droot'):assert p0['role']=='P'
   yield i,a
  seen.update(ids)
 assert seen==set(s['ids'])
def rate(x,y):return x/y if y else None
def checked(x,y):
 if x['ok']and y['ok']:
  assert [x[k]for k in MATCH]==[y[k]for k in MATCH]
  return True
 return False
MATCH=('entrance','entry','maxhp','room','enc','act','targets')
COLUMNS='hp win potions cpu open cond roots steps rounds cRows fallbackRoot rescue light service'.split()
def features(v):
 return np.array([v.get(c,0)for c in COLUMNS],float)
def pair(x,y):
 count=len(x);assert count==len(y)
 u=np.zeros((2,len(COLUMNS)));n=0;lower=np.zeros(2)
 for a,b in zip(x,y):
  if checked(a,b):
   u[0]+=features(a);u[1]+=features(b);n+=1;lower+=[a['hp']-b['hp'],a['win']-b['win']]
  else:
   upper=max(999,a.get('maxhp',0),b.get('maxhp',0))
   lower+=[a.get('hp',0)-b.get('hp',upper),a.get('win',0)-b.get('win',1)]
 return (u/n if n else None,lower/count if count else np.array([-999.,-1.]),n,count)
def boot(y,strata,seed=310917,reps=10000):
 # mean of donor vectors; same resample for all columns/arms within a contrast
 x=np.asarray(y,float);g=np.array(strata);assert len(x)==len(g)>0
 rng=np.random.default_rng(seed);s=[x[g==k]for k in sorted(set(strata))]
 out=np.zeros((reps,*x.shape[1:]))
 for a in s:
  for j in range(0,reps,128):
   n=min(128,reps-j)
   out[j:j+n]+=a[rng.integers(0,len(a),size=(n,len(a)))].sum(axis=1)
 return x.mean(axis=0),out/len(x)
def interval(p,v):
 l,h=np.quantile(v,[.025,.975]);return dict(point=float(p),low=float(l),high=float(h))
def strata(i,a,y,keys):
 b=y['P'];x=y[keys['A']]
 if not x['ok']or not b['ok']:return []
 rng=(b.get('instant',0)+b.get('deep',0))/b['open']
 return ['all','donor_'+a,'act_'+str(b['act']),'room_'+b['room'],'kind_'+(b['room']if b['room']in ('Boss','Elite')else 'Ordinary'),'act_'+str(b['act'])+'_'+b['room'],
    'multi'if b['targets']>1 else 'solo','noEvent'if not rng else 'eventLe20'if rng<=.2 else 'eventGt20',
    'A_fallback'if x.get('fallbackRoot')else 'A_unprotected']
def comparison(pairs):
 valid=[e for e in pairs if e[2]is not None]
 p,z=boot([e[2]for e in valid],[e[1]for e in valid])
 a,h=boot([e[3]for e in pairs],[e[1]for e in pairs])
 out=dict(anc=len(pairs),valid=len(valid),n=sum(e[4]for e in pairs),total=sum(e[5]for e in pairs),
   worstHP=interval(a[0],h[:,0]),worstWin=interval(a[1],h[:,1]),stats={})
 for j,k in enumerate(COLUMNS):
  x,z0=p[:,j];diff=interval(x-z0,z[:,0,j]-z[:,1,j])
  out['stats'][k]=dict(treat=float(x),ref=float(z0),diff=diff)
  if z0 and (z[:,1,j]>0).all():out['stats'][k]['ratio']=interval(x/z0,z[:,0,j]/z[:,1,j])
 return out
def analyse(lock):
 method=lock['methods'];k=method['A'];other=list(dict.fromkeys(['P',method['W'],method['Wtime']]))
 contrasts=[(k,a)for a in other]+[(a,'P')for a in other[1:]]
 by=defaultdict(list);sub=defaultdict(lambda:defaultdict(list));events=Counter();missing=[];donors=[];order=[];ex=[]
 for i,s in bands('fights'):
  p=s['P'];role=p['role'];n=p['units'];events[role]+=n;events['donor'+role]+=1;order.append(i)
  if not n:missing.append(dict(i=i,j=-1,reason='empty donor'))
  for name in s:
   val=s[name];rows=val['rows'];n0=[v for v in rows if v['ok']]
   donors.append(dict(i=i,arm=name,role=role,n=n,good=len(n0),**({c:fmean(v.get(c,0)for v in n0)for c in COLUMNS}if n0 else{})))
   for j,v in enumerate(rows):
    if not v['ok']:missing.append(dict(i=i,j=j,arm=name,reason=v['status']))
  for a,b in contrasts:by[a+'-'+b].append((i,role,*pair(s[a]['rows'],s[b]['rows'])))
  for j in range(n):
   y={a:q['rows'][j]for a,q in s.items()}
   for group in strata(i,role,y,method):
    sub[group][i].append([y[k],y['P']])
   if not all(q['ok']for q in y.values()):continue
   x,b=y[k],y['P'];events['validAll']+=1
   flags={'changed':x['tape']!=b['tape'],'earlyLoss':x['win']<b['win'],'newWin':x['win']>b['win'],'bothDead':not (x['win']or b['win']),
    'shorterLoss':x['win']<b['win']and x['steps']<b['steps'],'less':x['open']<b['open']}
   events.update(flags)
   ex.append(dict(i=i,j=j,role=role,hp=x['hp']-b['hp'],win=x['win']-b['win'],steps=x['steps']-b['steps'],native=x['open']-b['open'],room=b['room'],act=b['act'],enc=b['enc']))
 assert order==list(range(lock['m']))and events['donorP']==events['donorL']
 groups=[]
 for name,worlds in sorted(sub.items()):
  u=np.array([[np.mean([features(v[a])for v in items],axis=0)for a in range(2)]for items in worlds.values()])
  z=u.mean(axis=0);diff=z[0]-z[1]
  q=dict(group=name,donors=len(u),n=sum(len(v)for v in worlds.values()),AHP=z[0,0],PHP=z[1,0],Awin=z[0,1],Pwin=z[1,1],
    hp=diff[0],win=diff[1],pot=diff[2],cpu=z[0,3]/z[1,3],open=z[0,4]/z[1,4])
  if name.startswith('room_')or name.endswith('Boss'):
   _,zboot=boot(u[:,:,:2],[donor(i)for i in worlds])
   for j,v in enumerate(('HP','Win')):q['low'+v],q['high'+v]=np.quantile(zboot[:,0,j]-zboot[:,1,j],[.025,.975])
  groups.append(q)
 return dict(pairs={z:comparison(r)for z,r in by.items()},strata=groups,counts=events,missing=missing),donors,ex
def rootstats(rows):
 v=coverage(rows);d=detail(rows)
 v.update(conditions=d['cond'],extra=len(rows)-d['Pexact'],pExact=d['Pexact'],exactHit=sum(r['recall']for r in rows if r['Pexact']),
   single=sum(r['legal']==1 for r in rows),many=sum(r['enemies']>1 for r in rows),hard=d['hard'],priceSwitch=d['afterPrice'],pWinChoice=d['pChooseWin'],
   selectedMissed=d['lostChosenWin'],ownWin=d['winPath'],immediate=d['direct'],nested=d['deep'],unpriced=sum(r['priced']==0 for r in rows),
   directRoots=sum(r['Pdirect']>0 for r in rows),deepRoots=sum(r['Pdeep']>0 for r in rows))
 # Independently sampled clusters (one root/ancestor).
 r,b=boot([[a['native'],a['pOpen'],a['sameAction'],a['recall'],a['headRecall']]for a in rows],['P']*len(rows))
 v['savingCI']=interval(1-r[0]/r[1],1-b[:,0]/b[:,1])
 for i,k in enumerate(['actionCI','recallCI','headCI'],2):v[k]=interval(r[i],b[:,i])
 return v
def verdict(analysis,roots,cost,lock,safe):
 a=lock['methods']['A'];p=analysis['pairs'][a+'-P'];x=p['stats']
 return dict(nominated=lock['methods']['nominated'],proof=safe,rootCost=roots[a]['save']>=.30,
   cpu=x['cpu']['ratio']['point']<=.85 and x['cpu']['ratio']['high']<1,
   throughput=cost[a]['completeRate']>cost['P']['completeRate'],
   hp=x['hp']['diff']['low']>-.25,win=x['win']['diff']['low']>-.005,
   worst=p['worstHP']['low']>-.25 and p['worstWin']['low']>-.005)
