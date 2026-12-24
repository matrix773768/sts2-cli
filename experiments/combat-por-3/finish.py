"""After the one locked harvest, join immutable receipts and publish tables."""
from bind3 import *
from bills import *
from reconcile import bind
def extended():
 current=read(X/'roster.gz');target=read(TD/'deep-exclude.gz')
 by={s:(int(m),l)for s,m,l in target['rows']};old=len(by)
 assert len(by)==len(target['rows'])
 for group in current['worlds'].values():
  for d in group:
   s=d['seed'];assert s not in by;by[s]=(int(d['master']),d['low32'])
 assert len(set(v[0]for v in by.values()))==len(by)
 assert all(v[0]%2**32==v[1]for v in by.values())
 return dict(columns=['seed','master uint64','low32'],prior=target['prior']+[fh(TD/'deep-exclude.gz'),fh(X/'roster.gz')],
   rows=[[s,*by[s]]for s in sorted(by)],previous=old,scan=target['scan'],occupancy=current['gate'],this=fh(X/'roster.gz'),
   status='All reservations, not just reached ones. Inherit all upstream lists, OD1 fence and blind exclusions. Exclude both u32 keys. Do not sample remaining suffix.')
def root_detail(s):
 by=defaultdict(list)
 for row in s:by[row['arm']].append(row)
 summary={};groups=[]
 for k,z in by.items():
  summary[k]=rootstats(z)
  tests={'all':lambda r:True,'single':lambda r:r['legal']==1,'choice':lambda r:r['legal']>1,
   'multi':lambda r:r['enemies']>1,'singleEnemy':lambda r:r['enemies']==1,'hard':lambda r:r['hard'],
   'pWon':lambda r:r['pWin'],'Pexact':lambda r:r['Pexact'],'immediate':lambda r:r['Pdirect'],
   'deep':lambda r:r['Pdeep'],'rescue':lambda r:r['rescue'],'closed':lambda r:not r['Pdirect']and not r['Pdeep']}
  tests.update({f'policy{j}':lambda r,j=j:r['classId']==j for j in range(5)})
  for name,fn in tests.items():
   zz=[r for r in z if fn(r)]
   if zz:groups.append(dict(arm=k,group=name,**coverage(zz)))
 return summary,groups
def frontier(rows):
 d=defaultdict(list)
 for r in rows:
  if r['i']>=32:continue
  d[r['arm']].append(r)
 out=[]
 for k,v in d.items():
  by=defaultdict(list)
  for a in v:by[a['i']].append(a)
  t=[];g=[]
  for i,w in sorted(by.items()):
   z=[r for r in w if r['highTop']is not None]
   t.append([sum(r['unionGap']is not None and r['unionGap']<=.5 for r in z),len(z),sum(r['native']for r in w),sum(r['highNative']for r in w)])
   g.append(i)
  a,b=boot(t,['dev']*len(g))
  out.append(dict(arm=k,anc=len(t),hit=sum(x[0]for x in t),ref=sum(x[1]for x in t),near=interval(a[0]/a[1],b[:,0]/b[:,1]),save=interval(1-a[2]/a[3],1-b[:,2]/b[:,3])))
 return out
def publish(tag,flow):
 check();lock=read(X/'protocol.json');assert lock==read(Q/'protocol.json')
 for path,h in lock['code'].items():assert fh(HERE/path)==h
 assert not (Q/'summary.json').exists()
 t=clock()
 data,donors,examples=analyse(lock)
 rawroots=[r for m in matchrows('roots')for r in m['pairs'].values()]
 totals,groups=root_detail(rawroots);cost,blocks,times=performance()
 dose,exp=dosepanel();cold=read(Q/'cold'/tag/'done.json')
 shadow=read(Q/'shadow'/flow/'done.json');assert sum(r['n']for r in shadow['records'])==402
 certified={k:read(Q/'review'/k/'done.json')['check']for k in DEV+['Droot','roots','Dfight','fights']}
 safety=not any(v['combat']for k,v in certified.items()if k!='Dfight')
 assert safety
 gate=verdict(data,totals,cost['fights'],lock,safety)
 support=read(Q/'matched/roots/done.json');miss=lock['n']-totals[lock['methods']['A']]['roots']
 gate['allRoots']=not miss
 result=dict(gate=gate,passScreen=all(gate.values()),mode='diagnosis' if not lock['methods']['nominated']else 'one nominated arm',
   roots=totals,measured=rootwork(),rootMissing=miss,fights=data,cost=cost,dev=read(X/'nominations.json'),sweep=read(X/'sweep.json'),
   high=frontier(exp),proof=certified,time=times,trace=shadow['metrics'],cold=dict(n=len(cold['rows']),roots=sum(r['roots']for r in cold['rows'])))
 files={'exception.json':dict(plan=read(Q/'runs/roots/partial-entrance-v2.json'),previous=read(Q/'runs/roots/partial-entrance.json'),receipt=read(Q/'runs/roots/partial-receipt.json')),'results.json':result,'cold.json':cold,'case-data.json':read(Q/'cold'/tag/'cases.json'),'deep-exclude.gz':extended(),'shadow.json':shadow,
    'root-data.gz':dense(rawroots),'dev-data.gz':dense(exp),'fight-data.gz':dense(examples),'missing.json':dict(fights=data['missing'],rootCount=miss,
    roots=support['failures'],donorCounts={k:read(Q/'review'/k/'done.json')['totals']for k in ('Droot','Dfight')})}
 tables={'strata.csv':data['strata'],'root-strata.csv':groups,'reference.csv':dose,'donor.csv':donors,'blocks.csv':blocks,
   'production.csv':times,'dev.csv':read(X/'sweep.json')+read(X/'nominations.json'),
   'cost.csv':[dict(tag=w,arm=k,**v)for w,s in cost.items()for k,v in s.items()],
   'effects.csv':[dict(contrast=k,measure=m,A=v['treat'],base=v['ref'],**v['diff'],**{'ratio_'+a:b for a,b in v.get('ratio',{}).items()})for k,h in data['pairs'].items()for m,v in h['stats'].items()]}
 for path,v in files.items():put(X/path,v,level=7)
 for path,v in tables.items():table(X/path,v)
 shrink(DEV+['roots','fights'])
 sizes={k:fh(X/k)for k in list(files)+list(tables)+[p.name for p in X.glob('log-*.gz')]}
 put(Q/'summary.json',dict(at=now(),seconds=clock()-t,proof=sizes,condition=tag,trace=flow))
 print(now(),round(clock()-t),gate,[(k,v['stats']['hp']['diff'])for k,v in data['pairs'].items()])
def run(mode,*args):
 lock=read(X/'protocol.json')
 if mode=='rootreader':
  import rootreader
  rootreader.run(*args)
 elif mode=='extras':
  import supplement
  supplement.run()
 elif mode=='bind':
  for k in args:bind(k,lock)
 elif mode=='publish':publish(*args)
 else:raise ValueError(mode)
