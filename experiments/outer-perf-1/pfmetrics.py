"""Join non-overlapping job clocks and physical events. Timers with different clocks never add."""
from pfscore import *
from statistics import mean,median
from pfcheck import job,meter
from functools import lru_cache
SCREENS=['U','P','H','Hq','repeat','windowA','windowB']
ORDER=['B1','C1','C2','B2','C3','B3','B4','C4']
def quant(a,p):
 v=sorted(a);return v[max(0,math.ceil(len(v)*p)-1)]
def distribution(a,unit,fmt=6):
 return dict(unit=unit,n=len(a),mean=round(mean(a),fmt),p50=round(median(a),fmt),p95=round(quant(a,.95),fmt),p100=round(max(a),fmt))
def data(tags):return {t:audited(t)for t in tags}
def summarize(group,records):
 rows=[a['summary']for a in records];blocks=sum([a['blocks']for a in records],[]);jobs=sum([a['jobs']for a in records],[])
 def total(k):return sum(v[k]for v in rows)
 issued=total('issued');n=total('n');sec=total('seconds');full=total('full');cpu=total('cpu')
 f=sum(x['counts']['fights']for x in rows)
 tails=[s for s in blocks if s['idx']>=1]if max(s['idx']for s in blocks)>0 else []
 if len(tails)>4:tails=tails[-4:]
 rsec=total('rspan')
 assert len(set(v['digest']for v in rows))==1
 cum=Counter()
 for v in rows:cum.update(v['counts'])
 return dict(group=group,config=rows[0]['digest'][:12],arms=len(rows),blocks=len(blocks),epochs=total('epochs'),issued=issued,qualified=n,unresolved=issued-n,
   publish_s=sec,rate=n/sec,materialization_s=rsec,materialization_rate=n/rsec,job_s=full,job_rate=n/full,tail_blocks=len(tails),
   tail_rate=sum(v['ok']for v in tails)/sum(v['span']for v in tails)if tails else None,
   launch_overhead_s=sum(x['first']-min(j['start']for j in a['jobs'])for a,x in zip(records,rows)),
   drain_and_job_close_s=sum(max(j['end']for j in a['jobs'])-x['last']for a,x in zip(records,rows)),
   battles_per_s=f/sec,cpu_s=cpu,cost=cpu/n,core_load=cpu/full,**cum,
   max_job_commit=max(j['peak']for j in jobs),max_live=max(j['live']for j in jobs),min_free=min(j['free']for j in jobs),min_ram=min(j['ram']for j in jobs),
   total_io_in=sum(j['read']for j in jobs),total_io_out=sum(j['write']for j in jobs),
   **{k:sum(j[k]*j['seconds']for j in jobs)/full for k in ['P','E','systemOther','clockMHz']},
   content=total('bytes'),allocation_bound=total('allocatedMax'),bytes_per_k=total('allocatedMax')*1000/n)
def visibility(alltags):
 d=[]
 for tag in alltags:
  base=run_path(tag)
  for p in sorted((base/'slots').glob('*')):
   w=read(p/'worker.json')
   c=[read(f)for f in p.glob('*.json')if f.name!='worker.json']
   sub=[x for x in c if x['exe']!='ver']
   d.append(dict(tag=tag,epoch=w['epoch'],kind=w['kind'],slot=w['slot'],pid=w['pid'],initial=w['before'],set=w['mask'],
     readback=w['actual'],native=len(sub),distinct=','.join(map(str,sorted(set(x['actual']for x in sub)))),setup=w['end']-w['begin'],evidence=sig(c)))
 return d
def samples(tag):
 for p in sorted((run_path(tag)/'blocks').glob('*.gz')):
  for r in read(p)['records']:yield r['time']
def distributions(groups):
 layers=[];rooms=[];buckets=[]
 for k,g in groups.items():
  a=defaultdict(list);room=defaultdict(list)
  for record in g:
   z=record['summary'];tag=z['tag']
   for s,v in zip(record['worlds'],samples(tag),strict=True):
    assert v['r']['seed']==s['seed']
    for stage,t in v.items():
     for part,v0 in dict(wait=t['begin']-t['sent'],service=t['end']-t['begin'],result=t['recv']-t['end'],python_cpu=t['pyCpu']).items():a[stage+'.'+part].append(v0)
    a['world.latency'].append(max(d['recv']for d in v.values())-v['r']['sent'])
    for name in ['cpu','model','outer','full','service','actual','outside','B','C','receipts','save','search','compress']:
     if name in v['r']:a['world.'+name].append(v['r'][name])
    for name,t in s['timing'].items():a['host.'+name].append(t)
    for name in ['fights','roots','steps','actions','transitions','b','c']:a['n.'+name].append(s[name])
    for act,kind,*features in s['rooms']:room[act,kind].append(features)
   for block in record['blocks']:
    for name in ['publish','gap','overlap','afterR','rTail','qTail','vTail','zTail','rIdle','qIdle','vIdle','zIdle']:a['block.'+name].append(block[name])
  for v,l in a.items():layers.append(dict(group=k,timer=v,**distribution(l,'count'if v.startswith('n.')else 's')))
  for (act,kind),l in sorted(room.items()):
   for f,x in zip(['steps','roots','transitions','branch_generation_s'],zip(*l),strict=True):
    rooms.append(dict(group=k,act=act,kind=kind,timer=f,total=sum(x),**distribution(x,'s'if f.endswith('_s')else 'count')))
 return layers,rooms
def tracks(alltags):
 rows=[]
 for tag,rec in alltags.items():
  bs=rec['blocks'];c=rec['summary']['config']
  for i,b in enumerate(bs):
   j=i-c['buffer']+1
   inflight=sum(z['bytes']for z in bs[max(0,j):i+1]if z['end']>b['first'])
   z=dict(b,rate=b['ok']/b['span'],payloadBound=inflight,swap=int(i>0 and i%c['cycle']==0))
   rows.append(z)
 return rows
def windows(doc,width=4):
 b=doc['blocks'];out=[]
 for j in range(0,len(b)-width+1):
  w=b[j:j+width];dt=w[-1]['end']-w[0]['start'];q=sum(x['ok']for x in w)
  out.append(dict(first=j,last=j+width-1,qualified=q,seconds=dt,rate=q/dt,publish=sum(x['publish']for x in w)))
 return out
def render(tags):
 docs=data(tags)
 groups={k:[docs[k]]for k in tags if k not in ORDER}
 for arm in ('B','C'):
  if all(t in tags for t in ORDER):groups[arm]=[docs[arm+str(i)]for i in range(1,5)]
 rows=[summarize(group,v)for group,v in groups.items()]
 blocks=tracks(docs)
 layers,rooms=distributions(groups)
 times=[];manifest=[]
 for tag,doc in docs.items():
  z=doc['summary'];t=doc['blocks'];q=doc['jobs']
  times.append(dict(tag=tag,phase='paired' if tag in ORDER else 'screen' if tag in SCREENS else 'sustained' if tag=='steady'else 'engineering',
      issued=z['issued'],qualified=z['n'],first=z['first'],last=z['last'],seconds=z['seconds'],throughput=z['rate'],jobSeconds=z['full'],jobRate=z['fullRate'],
      timeToFirst=t[0]['end']-q[0]['start'],startToIssue=t[0]['first']-q[0]['start'],drainAndExit=q[-1]['end']-t[-1]['end'],cpu=z['cpu'],cores=z['cost'],
      config=z['digest'],panel=z['source'],semantic=z['semantics'],root=z['head'],evidence=fh(Q/f'audits/{tag}.gz')))
  manifest.append(dict(tag=tag,panel=z['panel'],seeds=plans()[z['panel']],config=z['config'],order=z['source'],digest=z['semantics'],input=fh(run_path(tag)/'start.json')))
 return dict(aggregates=rows,blocks=blocks,timers=layers,rooms=rooms,arms=times,bindings=visibility(tags),manifest=manifest)
def dump():
 docs=render(SCREENS+ORDER+['steady'])
 for k,items in docs.items():
  if k=='manifest':put(X/'panels.json.gz',items)
  else:table(X/'tables'/(k+'.csv'),items)
 win=windows(audited('steady'))
 table(X/'tables/steady.csv',win)
 return docs,win
if __name__=='__main__':
 if ARC:raise SystemExit('Read sealed tables or use pfscore.py read')
 with writer():dump()
