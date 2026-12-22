"""Independent episode-level reconstruction and reference check. No calls to result(), summarize() or model.choose()."""
from brbase import *
from brattest import proof
def scan(b):
 t=b[0];time0=time.perf_counter();s=b[1];out={};finger=None;cost=[];pick=[]
 for arm in ARMS:
  path=U/f'natural/{s}-{arm}.gz'
  a=read(path);w=a['world']
  assert a['model']==t and a['arm']==arm and a['seed']==s
  y=proof(a)
  if (U/f'secondary/{s}-{arm}.json').exists():y=None
  z={m['step']:m for m in a['model_requests']if m['kind']=='card'}
  first=None;cards=0;auth=0
  for r in w['rows']:
   j=r['step']
   if j not in z:continue
   m=z[j]
   assert r['action']==m['choice']and m['base']==r['ov']['base']
   if m['reason']!='candidate':
    assert m['choice']==m['base']
    continue
   cards+=1
   p=r['ov_pre']
   if first is None:first=sig([sorted(map(sig,p['deck'])),sorted(map(sig,p['native_counters']))])
   if arm=='L':
    assert m['choice']==m['base']and m['passthrough'];continue
   scores=[math.fsum(x[i]for x in m['ensemble'])/len(SEEDS)for i in range(4)]
   assert len(m['ensemble'])==5 and all(abs(x-y)<1e-12 for x,y in zip(scores,m['scores']))
   assert m['choice']==m['scores'].index(max(m['scores']))
   auth+=int(m['choice']!=m['base'])
   cost.append([arm,m['ns'],m['calls'],m['hits']])
   pick.append([arm,j,p['act'],m['choice'],m['base'],max(m['scores'])])
  if arm=='L':finger=first
  # Independent fallback witnesses are never a primary label.
  out[arm]=dict(path=rel(path),hash=fh(path),y='?'if y is None else str(y),eligible=cards,changed=auth,fp=first,visited=len(w['od_entries']),battles=len(w['settled']),spent=sum(f['potions']for f in w['settled']))
 return dict(seed=s,x=out,initial=finger,cost=cost,events=pick,wall=time.perf_counter()-time0)
def compare():
 p=U/'attest/256-natural.gz'
 panel=list(csv.DictReader((X/'interim/natural.csv').open(encoding='utf8')))
 assert [int(r['world'])for r in panel]==ids('natural')[:256]and len(panel)==256
 if not p.exists():
  identity=lock('confirm')['identity'];inputs=[(identity,s)for s in ids('natural')[:256]];t=time.monotonic()
  with ProcessPoolExecutor(3)as pp:
   data=[]
   for i,v in enumerate(pp.map(scan,inputs,chunksize=3),1):
    data.append(v)
    if i%128==0:update('audit-natural',i,len(inputs),t)
  put(p,data)
 data=read(p);counts=Counter();cost=defaultdict(list);seen=set(read(U/'seen.gz'))
 verified={(int(r['world']),r['arm']):r for r in readtab('256-natural-receipts')}
 allok=[];fpcounts=Counter();eligible=[];none=0
 for record,e in zip(panel,data,strict=True):
  s=e['seed'];assert int(record['world'])==s
  for arm,x in e['x'].items():
   r=verified[s,arm];assert r['hash']==x['hash']and r['path']==x['path']
   assert record[arm]==x['y']==r['clear2']
   if r['evidence']!='supplemental-v2':
    assert int(r['eligible'])==x['eligible']and int(r['change'])==x['changed']
    assert int(r['battles'])==x['battles']and int(r['spent'])==x['spent']
   counts[arm,x['y']]+=1
  for arm,t,c,h in e['cost']:cost[arm].append((t,c,h))
  ok=all(verified[s,a]['evidence']!='supplemental-v2'for a in ARMS)
  if ok:assert len({x['fp']for x in e['x'].values()})==1
  if ok and e['initial']is not None:
   fpcounts[e['initial']]+=1;eligible.append(record)
   if e['initial']not in seen:allok.append(record)
  if e['initial']is None:none+=1
 combo=[]
 for name,sl in [('all',panel),('first_unseen',allok),('first_eligible',eligible)]:
  for a,b in [('M','X'),('M','L'),('Phi','X')]:
   vals=[(int(x[a]),int(x[b]))for x in sl if '?'not in (x[a],x[b])]
   hit=sum(i>j for i,j in vals);loss=sum(i<j for i,j in vals)
   delta=(hit-loss)/len(vals)if vals else None
   if name=='all':
    r,=[r for r in readtab('256-natural-pairs')if r['field']=='clear2'and r['pair']==a+'-'+b]
    assert [int(r[n])for n in ('rescued','lost','n')]==[hit,loss,len(vals)]and abs(delta-float(r['mean']))<1e-12
   if vals:
    z=rng('unseen',name,a,b);a0=np.array([u-v for u,v in vals])
    lo,hi=np.quantile(np.hstack([z.choice(a0,(100,len(a0))).mean(1)for j in range(100)]),[.025,.975])
    combo.append(dict(sample=name,pair=a+'-'+b,assigned=len(sl),n=len(vals),rescued=hit,lost=loss,delta=delta,lo=lo,hi=hi))
 tab('256-natural-recount',combo)
 times=[]
 for a,ls in cost.items():
  z,c,h=np.array(ls).T
  times.append(dict(arm=a,n=len(z),mean_ms=z.mean()/1e6,median_ms=np.median(z)/1e6,p95_ms=np.quantile(z,.95)/1e6,physicalNodes=c.sum(),cached=h.sum(),fraction=h.sum()/max(1,(h+c).sum())))
 tab('256-natural-measurement',times)
 sys.path.insert(0,str(H/'reference'));import bridge_check as ref
 worlds=ref.panel(X/'interim/natural.csv')
 v=[ref.score(worlds,a,b)for a,b in [('M','X'),('M','L'),('Phi','X')]]
 for a,b in zip(v,combo[:3]):
  assert a['complete']==b['n']and a['lost']==b['lost']and a['rescued']==b['rescued']
  assert abs(a['diff_pp']/100-b['delta'])<1e-12
 put(X/'interim/independent.json',dict(replay=bind(p),reference=v,initial_seen=len(eligible)-len(allok),unique=len(fpcounts),no_menu=none,commonIdentity=len(eligible)))
 print(len(data),len(eligible),len(allok),len(fpcounts),now())
if __name__=='__main__':
 with job():compare()
