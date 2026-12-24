"""Streaming per-ticket reconciliation, nested timers kept separate from block throughput."""
from study import *
from bind3 import matchrows
DEV=['pilot','fixed','dose','dev']
def meters(strict=False):
 result=[]
 for p in sorted((Q/'meter').glob('*.jsonl'),key=lambda p:p.stat().st_mtime):
  rows=[orjson.loads(l)for l in p.read_bytes().splitlines()];x=rows[-1]
  if strict:assert x.get('drained')and not x['active'],p
  if not x.get('drained'):continue
  result.append(dict(task=x['args'][0],label=x['args'][1]if len(x['args'])>1 else '',argv=' '.join(x['args']),file=p.name,start=rows[0]['at'],end=x['at'],
   elapsed=x['t']-rows[0]['t'],cpu=x['user']+x['kernel'],peak=max(v['jobPeakCommit']for v in rows),free=min(v['free']for v in rows),
   ram=min(v['ram']for v in rows),read=x['ioread'],writes=x['write'],ac=min(v['ac']for v in rows),active=x['active'],exit=x['exit']))
 return result
def clocked(tag):
 history=meters();p=Q/'runs'/tag
 a=read(p/'done.json');r=read(Q/'review'/tag/'done.json');total=[]
 m=[x for x in history if x['label']==tag and x['task']in ('work','review')and not x['exit']]
 if tag=="roots":
  m.extend(x for x in history if x['task']=='finish'and x['label']=='rootreader'and x['argv'].split()[2]==tag and not x['exit'])
 assert len(m)==2,(tag,m)
 if tag=="roots":m.extend(x for x in history if (x["task"]in ("work","review")and x["label"]=="roots"and x["exit"])or x["task"]=="chain")
 warm=0.;times=Counter();arm=Counter()
 for i,z in enumerate(r['blocks']):
  b=read(p/'blocks'/f'{i}.json')
  assert b['arm']==z['k'] and b['ids']==z['ids'] and b['units']==z['units']and b['duration']>0
  total.append(dict(tag=tag,g=i,arm=b['arm'],lo=z['ids'][0],hi=z['ids'][-1],n=z['n'],battles=b['units'],wall=b['duration'],reader=z['duration'],end=b['at'],
    cpu=b['cpu'],readCPU=z['cpu'],restore=b['restored'],publishCPUwall=b['packing'],raw=b['bytes'],derived=z['bytes'],free=b['free']))
  warm+=b['duration']+z['duration']
 shared=(sum(x['elapsed']for x in m)-warm)/len(total)
 assert shared>=0
 for t in total:
  t["allocated"]=shared
  t["interrupted"]=int(tag=="roots" and (t["g"]==8 or t["lo"]<=427<=t["hi"]))
 return total
def rm(v):
 return dict(zip(RM,v,strict=True))
def ledger(tag):
 rows=defaultdict(Counter);roots=defaultdict(list);walls=defaultdict(list);proof=defaultdict(Counter)
 blocks=clocked(tag);summaries={};raw=read(Q/'matched'/tag/'done.json')if tag in ('fights','roots')else None
 for row in unpacked(tag):
  k=row['arm'];v=rows[k];v.update(anc=1,total=row['units']);proof[k].update(row['check'])
  for item,a in zip(row['rows'],row['rm'],strict=True):
   if not item['ok']:continue
   assert len(a)==item['roots'] and sum(z[5]for z in a)==item['open']
   v.update({k:n for k,n in item.items()if isinstance(n,(int,float))})
   roots[k].extend(z[1]for z in a);walls[k].append(item['service'])
 for k,v in rows.items():
  p=[z for z in blocks if z['arm']==k]
  warm=sum(z['wall']for z in p);reader=sum(z['reader']for z in p);whole=warm+reader+sum(z['allocated']for z in p)
  assert abs(v['cpu']-sum(z['cpu']for z in p))<1e-5 and v['open']==proof[k]['actions'] and v['ok']==proof[k]['raw']
  assert not proof[k]['combat'] and not v['errors']
  r=v['roots'];n=v['ok'];bs=[z['battles']/(z['wall']+z['reader'])for z in p]
  v.update(warmWall=warm,readerWall=reader,allocatedWhole=whole,warmRate=n/warm,completeRate=n/(warm+reader),jobRate=n/whole,
   readCPU=sum(z['readCPU']for z in p),publishWall=sum(z['publishCPUwall']for z in p),restoreWall=sum(z['restore']for z in p),
   blockMin=min(bs),blockMax=max(bs),perFight=v['cpu']/n,openRoot=v['open']/r,openFight=v['open']/n,condRoot=v['cond']/r,
   condFight=v['cond']/n,cPer=v['cRows']/r,batch=v['cRows']/max(1,v['cBatch']),rootMedian=float(np.median(roots[k])),
   rootP95=float(np.quantile(roots[k],.95)),serviceP50=float(np.median(walls[k])),serviceP95=float(np.quantile(walls[k],.95)))
  if raw:
   act=raw['cost'][k]
   assert act['playing']==v['realPlusCond'] and act['open']==v['open']
   v.update({'ledger_'+key:q for key,q in act.items()})
  v.update({'cert_'+key:q for key,q in proof[k].items()})
  summaries[k]=dict(v)
 return summaries,blocks
def rootwork():
 by=defaultdict(Counter);a=defaultdict(list);raw=defaultdict(list)
 for m in matchrows('roots'):
  for k,r in m['pairs'].items():raw[k].append(r)
 for i,v in bands('roots'):
  for k,m in v.items():
   if not m['rm']or not m['rm'][0]:continue
   x=rm(m['rm'][0][0]);by[k].update(x);a[k].append(x['nanos'])
 for k,v in by.items():
  if len(a[k])==len(raw[k]):assert v['open']==sum(y['native']for y in raw[k])
  v.update(n=len(a[k]),latencyP50=float(np.median(a[k])),latencyP95=float(np.quantile(a[k],.95)))
 return dict(by)
def dosepanel():
 wide=Q/'cover/wide';rows=defaultdict(list);panel=defaultdict(list);union=defaultdict(list);samples=[]
 for i in range(read(wide/'done.json')['n']):
  v=read(wide/f'{i}.gz')
  if i<32:assert v==read(Q/'cover/small'/f'{i}.gz')
  for j,b in groupby(v,key=lambda x:x['j']):
   rr=list(b)
   xx=max((r[f] for r in rr for f in ('highTop','best')if r.get(f)is not None),default=None)
   for x in rr:
    k=x['arm'];rows[k].append(x)
    if i<32:
     panel[k].append(x);best=x['best']
     union[k].append(dict(x,highTop=xx,unionGap=xx-best if xx is not None and best is not None else None))
    samples.append(x)
 m=[]
 for name,d,t in [('dev',rows,'p'),('pilot',panel,'p'),('384',panel,'b384'),('AP-union',panel,'union'),('expanded-union',union,'union')]:
  for k,v in sorted(d.items()):
   if name=='dev'and len(v)!=len(d['P']):continue
   m.append(dict(ref=name,arm=k,**coverage(v,t)))
 return m,samples
def dense(rows):
 keys=list(dict.fromkeys(k for v in rows for k in v))
 return dict(columns=keys,rows=[[v.get(k)for k in keys]for v in rows])
def shrink(tags):
 # Retain all decisions as block-indexed flat arrays, one group at a time.
 for tag in tags:
  panel=[]
  for r in unpacked(tag):
   panel.append([r['i'],r['arm'],r['rm']])
  put(X/('log-'+tag+'.gz'),dict(columns=RM,index=['donor','arm','fight [root [metrics]]'],values=panel),level=7)
def performance():
 totals={};ticks=[]
 for tag in DEV+['roots','fights']:
  v,b=ledger(tag);totals[tag]=v;ticks.extend(b)
 tool=[]
 for tag in DEV+['Droot','roots','Dfight','fights']:
  a=read(Q/'runs'/tag/'done.json');d=read(Q/'review'/tag/'done.json')
  tool.append(dict(tag=tag,cold=a['cold'],warm=a['warm'],run=a['seconds'],readCold=d['cold'],review=d['seconds'],
      units=a['units'],transactions=a['transactions'],battles=a['fights'],bad=a['bad'],raw=a['bytes'],reader=sum(v['bytes']for v in d['blocks'])))
  if tag in ('Droot','Dfight'):ticks.extend(clocked(tag))
 return totals,ticks,tool
