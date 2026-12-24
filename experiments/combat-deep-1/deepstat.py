"""Raw records to paired sufficient statistics. The light package retains anonymous paired outcomes."""
from pobase import *
import numpy as np,statistics,gc
from statistics import fmean
import deepreview as rr
ROOT=[('Sync','D1'),('Sync','P'),('D1','P'),('Race','Top'),('Small','D1'),('Race4','Top4'),
 ('Sync','Pre')]+[('Sync','m'+str(m))for m in (1,2,4,8,16)]
for k in ('Race','Top','Small','Race4','Top4'):
 ROOT.extend([('Sync',k),('Sync',k+'S'),(k+'S',k)])
 if k.endswith('4'):ROOT.append(('Pre',k+'S'))
BATTLE=[('Carry','Width'),('Carry','P'),('Carry','Fresh'),('Fresh','Top'),('Width','P'),('Top','P'),('Fresh','P')]
KEYS=['hp','win','potions','turns','actions','entry']
def rec(v):
 a=v['result'];return [*[a[k]for k in KEYS],a['signature'][:16],sig(a['counters'])[:16]]
def compact(tag,i):
 r=rr.lookup(tag,i)
 item=dict(i=i,stratum=('P'if i%2==0 else'L')if tag=='fight'else'P',status=r['status'],data=[])
 if tag=='fight':
  item['ancestor']=rr.order()[i][0];item['stratum']='P'if item['ancestor']%2==0 else'L';item['j']=rr.order()[i][1]
 if tag=='value':
  import deepstrata
  label,anc,q=deepstrata.readroot(i);item.update(ancestor=anc,j=q.get('j'))
 if r['status']!='ok':return item
 if tag=='value':
  z=rr.armfile(label,q['arms']['matrix'])
  x=z['x'];w=z['a']['world'];f=w['settled'][0];bk=x['book'];n=len(bk['pool']);c=x['choice'];y=x['character'];order=bk['order']
  values=dict(x['rankings']['Sync']['values'])if x['rankings'] else{c['Sync']:0}
  low=dict(x['rankings']['D1']['values'])if x['rankings'] else{c['D1']:0}
  ref=c['Sync'];maximal=[j for j,v in values.items()if v==values[ref]]
  item.update(floor=f['floor'],room=f['room'],act=w['ov_fights'][0]['entry']['act'],enc=f['enc'],M=n,mode=bk['mode'],
     rank=order.index(ref)+1,rankTied=1+min(order.index(j)for j in maximal),rankNew=1+sum(v>low[ref]for v in low.values()),
     instant=bool(y['immediate']),multi=y['active']>1,winProof=bool(bk['wins']),change=c['Sync']!=c['D1'],chosen=c,
     fallback=x['stop'],t=x['step'],K=len(x['rows']),J=x['J'],service=x['seconds'],cpu=q['arms']['matrix']['effort'],
     nominal=len(x['rankings'].get('Race',{}).get('paid',[])),tie=bool(len(maximal)>1))
  if x['rankings'] and not x['stop']:
   # Diagnostic only. Both views are computed after all acceptance plays finish.
   # Neither view receives new validation samples or enters a deployed policy.
   cells={(e['j'],e['h']):e['score'] for e in x['rows']}
   opts=w['search_log'][z['k']]['options']
   def choose(depth,h0):
    by={j:fmean(cells[j,h][depth]for h in range(h0,h0+4)) for j in order}
    return rr.rerank(bk,opts,by)
   halves=[[choose(d,0),choose(d,4)]for d in (0,1)]
   item.update(half=halves,d2Edge=values[ref]-values[c['D1']],d1Edge=low[c['D1']]-low[ref],
      hard=bk['hard'],reveal=len(bk['reveal'])if 'reveal'in bk else sum(v['ix']==None for v in bk['pool']),
      moves=y['moves'],barriers=y['barriers'],publicTop=y['known'],rawCount=bk['original'])
  for name,a in r['arms'].items():
   if a['status']=='ok':item['data'].append([a['k'],a['names'],rec(a)])
 elif tag=='fight':
  item.update(enc=r['enc'],act=r['act'],room=r['room'])
  for arm,a in r['arms'].items():
   if a['status']=='ok':
    item['data'].append([0,[arm],rec(a)+[a[k]for k in ['policy','wall','cpu','depth','changed','charged','bind']]])
 else:
  item.update(r['episode']);item['ancestor']=rr.order()[item['i']][0];item['stratum']=r['episode']['arm']
  for a in r['arms'].values():
   if a['status']=='ok':item['data'].append([a['k'],a['names'],rec(a)])
 return item
def extract(task):
 tag,start,end=task;p=Q/'stats'/tag/f'{start}.gz'
 if not p.is_file():
  gc.disable()
  z=[compact(tag,i)for i in range(start,end)]
  put(p,z)
 return read(p)
def run(*args):
 if args and args[0]=='inspect':
  import diagnostic
  return diagnostic.run()
 if args and args[0]=='details':
  import deepevidence
  return deepevidence.details()
 data={}
 for tag in ['value','fight','risk']:
  n=read(Q/'complete-fight.json'if tag=='fight'else Q/'runs'/tag/'done.json')['total']
  parts=[(tag,k,min(n,k+16))for k in range(0,n,16)]
  rows=[]
  with ProcessPoolExecutor(6)as pool:
   for block in pool.map(extract,parts):rows+=block
  assert len(rows)==n
  data[tag]=rows
 put(X/'paired.gz',data,level=7)
 analyses(data,X,True)
def as_grid(v):
 z=defaultdict(dict)
 for k,arms,row in v['data']:
  for arm in arms:
   assert k not in z[arm];z[arm][k]=row
 return z
def bootstrap(A,groups,seed,n=10000):
 assert len(A)==len(groups)
 sets=[np.flatnonzero(groups==g)for g in np.unique(groups)]
 est=np.zeros(A.shape[1]);reps=np.zeros((n,A.shape[1]))
 rng=np.random.default_rng(seed)
 for idx in sets:
  data=A[idx];q=len(data)
  est+=data.mean(axis=0)/len(sets)
  for b in range(0,n,100):
   r=rng.integers(0,q,size=(min(100,n-b),q))
   counts=np.zeros(r.shape,np.int32)
   np.add.at(counts,(np.arange(len(r))[:,None],r),1)
   reps[b:b+len(r)]+=counts@data/(q*len(sets))
 return est,np.percentile(reps,[1.25,2.5,97.5,98.75],axis=0)
def cluster(samples,den):
 out={}
 for entry in samples:
  i=entry['ancestor']
  v=out.setdefault(i,dict(stratum=entry['stratum'],_ = defaultdict(dict),expected=0))
  start=v['expected'];v['expected']+=den
  for arm,z in entry['_'].items():
   for k,q in z.items():v['_'][arm][k+start]=q
 return list(out.values())
def pair(samples,name,a,b,den,seed,primary=False,detail=False):
 episodes=len(samples)
 if samples and 'ancestor'in samples[0]:samples=cluster(samples,den)
 D=[];groups=[];bounds=defaultdict(list);gained=lost=tied=valid=0;different=improved=worse=0
 for z in samples:
  g=z['_'];v=[]
  for i in g[a].keys()&g[b].keys():
   x,y=g[a][i],g[b][i];assert x[5]==y[5]
   hp=x[0]-y[0];win=x[1]-y[1];gained+=win>0;lost+=win<0;tied+=win==0;valid+=1
   moves=z['chosen'][a]!=z['chosen'][b]if 'chosen'in z else x[6]!=y[6]
   v.append([hp,win,x[2]-y[2],x[3]-y[3],x[4]-y[4],x[0],y[0],x[1],y[1],x[5]-x[0],y[5]-y[0],x[2],y[2],
             int(moves),int(hp>0),int(hp<0),int(x[7]!=y[7])]+([x[8],y[8],x[9],y[9]]if len(x)>8 else []))
  n=z.get('expected',den)
  assert n>=len(v)
  delta=sum(row[1]for row in v)
  bounds[z['stratum']].append([(delta-n+len(v))/n,(delta+n-len(v))/n])
  if v:
   m=np.mean(v,0);different+=int(m[13]>0);improved+=int(m[0]>0);worse+=int(m[0]<0)
   D.append(m);groups.append(z['stratum'])
 if not D:return
 A=np.array(D);groups=np.asarray(groups);m=A.mean(0)
 # Paired donor weighting. Missing worlds do not move the declared L/P weights.
 blocks=[A[groups==k].mean(0)for k in np.unique(groups)]
 m=np.mean(blocks,0)
 mean,ci=bootstrap(A[:,:min(4,A.shape[1])],groups,seed)
 assert np.allclose(mean,m[:4])
 unknown=den*episodes-valid
 limits=np.mean([np.mean(t,0)for t in bounds.values()],axis=0)
 row=dict(group=name,arm=a,base=b,assigned=len(samples),episodes=episodes,n=len(A),pairs=valid,unknown=unknown,
   hp=m[0],lo95=ci[1,0],hi95=ci[2,0],hpA=m[5],hpB=m[6],lossA=m[9],lossB=m[10],
   win=m[1],winA=m[7],winB=m[8],winLo95=ci[1,1],winHi95=ci[2,1],gain=gained,drop=lost,same=tied,
   winMin=limits[0],winMax=limits[1],
   drinks=m[2],drinksA=m[11],drinksB=m[12],turns=m[3],actions=m[4],changed=different,
   improved=improved,worse=worse,counterChanged=m[16],seed=seed)
 if primary:row.update(lo975=ci[0,0],hi975=ci[-1,0])
 if len(m)>17:row.update(cpuA=m[17],cpuB=m[18],ratio=m[17]/m[18]if m[18]else None,wallA=m[19],wallB=m[20])
 return row
def analyses(data,folder,save=False):
 t=read(folder/'effective.json');seed=t['analysis']['seed'];k=t['K_eval']
 out=[];dis=[];hist=[];pieces=[]
 def compare(rows,sub,a,b,den,primary=False):
  v=pair(rows,sub,a,b,den,seed+len(out),primary)
  if v:out.append(v)
 for tag,control in [('value',ROOT),('fight',BATTLE),('risk',[('risk','due')])]:
  z=data[tag]
  for v in z:v['_']=as_grid(v)
  if not z:continue
  if tag=='risk':
   for arm in ('Carry','Fresh','Top'):
    for first in [True,False]:
     q=[r for r in z if r.get('arm')==arm and r.get('first')==first]
     if q:compare(q,'risk.'+arm+('.first'if first else'.later'),'risk','due',16)
   continue
  den=1 if tag=='fight'else k
  for j,(a,b)in enumerate(control):compare(z,tag,a,b,den,not j)
  aa,bb=control[0]
  strata=defaultdict(list)
  for x in z:
   if not x['data']:continue
   keys=['act'+str(x['act']),'room.'+x['room']]
   if tag=='value':
    n=x['M']
    keys+=['M.'+('1'if n==1 else '2-8'if n<=8 else'9-32'if n<=32 else'33+'),'channel.'+x['mode']]
    for key in ['multi','instant','winProof','change']:keys+=[key+'.'+str(x[key])]
    if not x['fallback']:keys+=['complete']
    if 'half'in x:
     a,b=x['half'][1];keys+=['twoViews.'+('agree'if a==b else 'split')]
     if x['change']:keys+=['changedViews.'+('agree'if a==b else 'split')]
     keys+=['paidEligible','deepRank.'+('top4'if x['rank']<=4 else 'below4')]
   else:
    keys+=['donor.'+x['stratum'],'cell.'+str(x['act'])+'.'+x['room']]
    if 'Carry'in x['_']and x['_']['Carry'][0][11]>0:keys+=['triggered']
   for key in keys:strata[key].append(x)
  for key,subset in strata.items():
   compare(subset,tag+'.'+key,aa,bb,den)
   if key.startswith('cell.'):
    for a,b in BATTLE[1:]:compare(subset,tag+'.'+key,a,b,den)
  if tag=='value':
   compare(z[:384],'value.original',aa,bb,den)
   compare(z[384:],'value.extra',aa,bb,den)
  if tag=='value':
   valid=[r for r in z if r.get('chosen') and r['data']]
   for m in [1,2,4,8,16]:
    pairrow=next(t for t in out if t['group']=='value'and t['base']=='m'+str(m))
    hist.append(dict(m=m,n=len(valid),hit=sum(y['rank']<=m for y in valid),tieHit=sum(y['rankTied']<=m for y in valid),
       newHit=sum(y['rankNew']<=m for y in valid),coverage=fmean(y['rank']<=m for y in valid),
       protectedLoss=pairrow['hp'],lo95=pairrow['lo95'],hi95=pairrow['hi95'],rescues=pairrow['gain'],losses=pairrow['drop']))
   for name in ('Race','Top','Small','Race4','Top4'):
    donors=defaultdict(list)
    for r in valid:
     g=r['_'];A=[]
     for index in set.intersection(*(set(g[u])for u in ['Sync',name+'S',name,'Pre'])):
      F,S,P,T=(g[u][index][0]for u in ['Sync',name+'S',name,'Pre'])
      A.append([F-P,F-S,S-P,F-T,T-S])
     if A:donors[r['ancestor']].append(np.mean(A,axis=0))
    q=[np.mean(v,axis=0)for v in donors.values()];groups=['P']*len(q)
    a,conf=bootstrap(np.array(q),np.asarray(groups),seed+1900+len(pieces))
    assert abs(a[0]-a[1]-a[2])<1e-10
    pieces.append(dict(name=name,n=len(q),loss=a[0],L95=conf[1,0],U95=conf[2,0],omit=a[1],omitL=conf[1,1],omitU=conf[2,1],
       estimate=a[2],estimateL=conf[1,2],estimateU=conf[2,2],pre=a[3]if name.endswith('4')else None,post=a[4]if name.endswith('4')else None))
 if save:
  for filename,arr in [('effects',out),('coverage',hist),('decomposition',pieces)]:table(folder/(filename+'.csv'),arr)
  put(folder/'estimates.json',orjson.dumps(dict(effects=out,coverage=hist,decomposition=pieces),option=orjson.OPT_SERIALIZE_NUMPY))
  print(now(),[(v['group'],v['hp'],v['lo975'],v['hi975'])for v in out if 'lo975'in v])
 return out
if __name__=='__main__':
 for row in analyses(read(X/'paired.gz'),X):
  if 'lo975'in row:print(row)
