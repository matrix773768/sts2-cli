"""Finite ridge audit on development; deployment fixed in protocol before any readout."""
from brbase import *
from brfeatures import *
from brdata import sourcebank
from brsearch import targets
from brmath import nodes
def diag(d,k):
 records=[(i,x)for i,x in sourcebank(d)if all(x['mask'])]
 x=[r['view']for _,r in records]
 if d=='fit':
  # Shared deterministic subset for the finite proxy model. Neural readouts always use the full set.
  x=x[:1024];records=records[:1024]
 y=targets([r for _,r in records])
 return x,y
def proxy(a,b,train_y,dev_y):
 st=scale(a);x,test=[normalize(x,st).astype(float)for x in (a,b)]
 y=train_y.ravel();mu=y.mean();m=x.shape[-1]
 xa=x.reshape(-1,m);xx=test.reshape(-1,m)
 fit=lambda t,v,u:u@np.linalg.solve(t.T@t+600*np.eye(m),t.T@v)
 pred=np.clip(fit(xa,y-mu,xx).reshape(-1,4)+mu,0,1)
 r=fit(center(x).reshape(-1,m),center(train_y).ravel(),center(test).reshape(-1,m)).reshape(-1,4)
 out=dict(roots=len(test),fit=len(x),brier=np.mean((pred-dev_y)**2),pairMSE=np.mean((center(dev_y)-r)**2),argmax=dev_y[np.arange(len(dev_y)),pred.argmax(1)].mean())
 return out
def make():
 import bv
 lock('protocol')
 table=read(X/'pressure-fit.json')
 lib=read(U/'library/fit.gz')
 fit,a=diag('fit',lib);dev,b=diag('development',lib)
 rows=[];curves=[];stores={}
 common=read(U/'evolution/discovery/common.gz')
 for mode in ['network','plain']:
  v=stores[mode]=read(U/f'evolution/discovery/{mode}.gz')
  assert v['unique']==8192
  add=v['rows'][len(common['p']):]
  assert len(add)==8192
  scores={r['id']:r for r in v['rows']};bank={r['id']:r for r in v['bank']}
  assert [p['id']for p in lib[mode]]==v['order'][:96]
  assert all(x['parent']is None or x['parent']in bank for x in v['bank'])
  assert any(p['source']=='rewrite'for p in v['bank'])and any(p['source']=='reuse'for p in v['bank'])
  for n in (256,1024,2048,4096,8192):
   pref=add[:n];keep=[r for r in pref if not r['drop']]
   curves.append(dict(mode=mode,n=n,valid=len(keep),work=sum(z['work']for z in pref),time=sum(z['ns']for z in pref)/1e9,rel=np.mean([z['relative']for z in pref]),brier=np.mean([z['brier']for z in pref]),both=sum(z['relative']>0 and z['brier']>0 for z in keep),bestMean=np.mean(sorted((r['relative']for r in keep),reverse=True)[:32])))
 for budget in ['work','ns']:
  ps={k:v['rows'][len(common['p']):]for k,v in stores.items()}
  limit=min(sum(r[budget]for r in z)for z in ps.values())
  for k,scores in ps.items():
   m=int(np.searchsorted(np.cumsum([r[budget]for r in scores]),limit,side='right'))
   q=scores[:m];good=[z for z in q if not z['drop']]
   curves.append(dict(mode=k+'-'+budget,n=m,valid=len(good),work=sum(z['work']for z in q),time=sum(z['ns']for z in q)/1e9,rel=np.mean([z['relative']for z in q]),brier=np.mean([z['brier']for z in q]),both=sum(z['relative']>0 and z['brier']>0 for z in good),bestMean=np.mean(sorted((r['relative']for r in good),reverse=True)[:32])))
 tab('discovery-cost',curves)
 for name in ('before','random','plain','network'):
  progs=lib[name];assert len(progs)==96
  merged=[]
  for data in [fit,dev]:
   vals=[]
   for i in range(0,len(data),64):vals.append(gather(data[i:i+64],progs,table)[0])
   merged.append(np.vstack(vals))
  for width in (16,48,96):
   idx=COMMON+28+WIDE*3;cols=list(range(idx+6*width))+list(range(idx+576,idx+576+6*width))
   for arm in (['X']if name=='before'and width==96 else [])+['Phi','M']:
    u,v=[mask(m[:,:,cols].copy(),arm)for m in merged]
    keep=(np.nanstd(u,axis=(0,1))>1e-6)
    z=proxy(u[:,:,keep],v[:,:,keep],a,b);rows.append(dict(library=name,arm=arm,width=width,**z))
  print(name,rows[-1],now())
 tab('dev-library',rows)
def listing():
 store=read(U/'evolution/discovery/network.gz')
 bank=read(U/'library/fit.gz')['network'];allp={p['id']:p for p in store['bank']};scores={p['id']:p for p in store['rows']}
 lineage={}
 for p in bank:
  while p:
   assert p['id']in scores
   lineage[p['id']]=dict(ast=p,discovery=scores[p['id']])
   p=allp.get(p['parent'])
 put(X/'programs.json',dict(version=VERSION,deployed=[z['id']for z in bank],lineage=lineage,growth=store['growth'],rare=store['rare']))
 stats=[];timecold=[];timewarm=[];t=0
 aa=[r['view']for _,r in itertools.islice(sourcebank('development'),96)]
 for v in aa[:24]:
  clock=time.perf_counter_ns();e=Engine([v]);out=[]
  for p in bank:
   ts=time.perf_counter_ns();z=e.result(p,True);out.append((z,time.perf_counter_ns()-ts))
  stats.append(out);timecold.append(time.perf_counter_ns()-clock)
  clock=time.perf_counter_ns()
  for p in bank:e.result(p,True)
  timewarm.append(time.perf_counter_ns()-clock)
 rows=[]
 for j,p in enumerate(bank):
  times=[x[j][1]for x in stats]
  m=np.stack([x[j][0][0]for x in stats])
  s=np.stack([x[j][0][2]for x in stats])
  r=scores[p['id']]
  rows.append(dict(index=j,id=p['id'],formula=raw(p['expr']).decode(),source=p['source'],edit=p['edit'],parent=p['parent'],nodes=p['nodes'],samples=p['draws'],unit=p['unit'],n=r['measured'],discoveryMissing=1-r['coverage'],developmentMissing=1-np.isfinite(m[:,:,2]).mean(),time_us=np.median(times)/1000,retest=r['retest'],deltaSE=np.nanmean(s[:,:,2])if np.isfinite(s[:,:,2]).any()else None,relative=r['relative'],brier=r['brier'],growth=r['growth'],rank=r['rank']))
 tab('catalogue',rows)
 put(X/'latency.json',dict(n=len(stats),cold_ns=timecold,warm_ns=timewarm,exampleCache=e.stats()))
 print('catalogue',len(rows),len(lineage),Counter(r['source']for r in rows))
if __name__=='__main__':
 with job():make();listing()
