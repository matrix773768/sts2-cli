"""Independent heavy reader. Never imports planning, collection, outcome or scoring adapters."""
from pobase import *
import poread,pohost,pofacts,multiprocessing as mp
def affinity(i):
 with i.get_lock():j=i.value;i.value+=1
 pohost.affinity(m=255 if j<4 else 65535)
def validate(row,x,dual):
 c=poread.one(x,row['cfg'],x.get('offset',0),dual)
 w=x['world'];r=x['result']
 rec=dict(seed=x['seed'],status=x['status'],steps=len(w['tape']),potions=c['drinks'],gen=c['generation']*1e-9,
    cpu=x['cpu']*1e-9,policy=x['policy_ns']*1e-9,battle=c['combat'],roots=c['roots'],stepsOpen=c['actions'],bad=r['invalid'],choices=c['menus'],
    submittedB=c['bPassed'],submittedC=c['cPassed'],dSubmitted=c['dPassed'],dRejected=x['proof'].get('extra',{}).get('rejected',0),
    tape=sig(w['tape']),fights=c['fights'])
 if dual:
  f,=w['settled']
  rec.update(room=f['room'],encounter=f['enc'],entry=f['entry'],hp=f['hp'],win=int(f['win']),net=f['entry']-f['hp'],root=sig(w['audit_root_public']))
 else:
  rec.update(hp=w['ov_end']['hp'],win=int(x['status']=='Boss2Clear'),act1=int(w['ov_end']['act']==2))
 return rec,c
def checkfields(rec,row):
 for k,v in rec.items():
  if k in row:assert row[k]==v,(k,v,row[k])
def scan(args):
 path,order,rows,plans=args
 safe(1e9)
 counts={};data=[]
 paired={}
 for r in rows:
  k=r['arm'];seed=r['seed'];z=Counter()
  assert r['code']==plans['binary']and r['cfg']==dict(plans['arms'][k],trace=r['id']<plans['trace'])
  if not r['ok']and 'artifact'not in r:
   assert (path/'rows'/k/f'{seed}.json').exists() or r.get('reason')
   counts[k]=dict(technical=1)
   continue
  ref=r['artifact'];p=path/ref['path']
  assert p==path/'raw'/k/f'{seed}.gz'
  b=p.read_bytes();assert len(b)==ref['size'] and sha(b)==ref['hash']
  v=orjson.loads(gzip.decompress(b))
  assert v['research']==path.name and v['arm']==k and r['code']==v['code']and r['cfg']==v['config']
  dual='duels'in v
  for j,(sample,row)in enumerate(zip(v['duels']if dual else [v['payload']], r['duels']if dual else [r],strict=True)):
   try:
    if not row['ok']:
     assert sample['status']==row['status'] and not sample['verified']
     z['technical']+=1;continue
    m,extra=validate(r,sample,dual);checkfields(m,row)
    if dual:
     assert r['cases'][j]==row['id']
     assert paired.setdefault(j,(m['root'],sample['offset'],row['id'],row['position']))==(m['root'],sample['offset'],row['id'],row['position'])
    assert m['seed']==seed
    z.update(pofacts.details(sample));z.update(extra);z['wins']+=m['win'];z['endingHP']+=m['hp']
    z['actorRoot']+=sample['world']['por']['paid'][1][1]
    z['timeCPU']+=sample['cpu'];z['timePolicy']+=sample['policy_ns']
    z['truncated']+=int(m['status']=='ActionLimit')
    data.append((m['seed'],row['id'],k,m['tape'],m['win'],m['hp']))
   except Exception as e:raise RuntimeError((p,j))from e
  counts[k]=z
  del v
 return dict(order=order,seed=rows[0]['seed'],sig=sig(data),counts=counts)
def review(tag,workers=7):
 path=Q/'runs'/tag
 out=Q/'review'/tag
 h=read(path/'done.json');plan=read(Q/'plans'/f'{tag}.json')
 assert h['fullRoster']and h['hash']==fh(path/'data.gz') and plan==read(path/'start.json')['desc']
 assert plan['allocation']==fh(Q/'allocation.json')and plan['identity']==fh(Q/'identity.json')
 reg=read(Q/'roster.gz')
 assert fh(Q/'roster.gz')==read(Q/'allocation.json')['digest']==fh(X/'roster.gz')
 seen=reg['worlds'][plan['role']]
 assert plan['seeds']==[r['seed']for r in seen[plan['start']:plan['start']+len(plan['seeds'])]]
 rows=read(path/'data.gz');batch=defaultdict(list)
 for r in rows:
  assert plan['seeds'][r['id']]==r['seed']
  batch[r['id']].append(r)
 assert len(batch)==len(plan['seeds'])==h['complete']
 assert len(rows)==len(plan['seeds'])*len(plan['arms'])==h['tickets']
 for i,a in batch.items():assert sorted(z['arm']for z in a)==sorted(plan['arms'])
 binary=read(path/'build.json')['binary']
 assert fh(A/binary['path'])==binary['sha256']
 spec=dict(binary=binary['sha256'],trace=plan['trace'],arms=plan['arms'])
 jobs=[(path,i,batch[i],spec) for i in sorted(batch,reverse=True)]
 start=clock();counts=defaultdict(Counter);pack=[]
 n=mp.Value('i',0)
 with ProcessPoolExecutor(workers,initializer=affinity,initargs=(n,))as pool:
  for j in range(0,len(jobs),64):
   check(1e9,260)
   group=jobs[j:j+64];f=out/(str(j)+'.gz')
   if f.exists():blob=read(f)
   else:
    blob=list(pool.map(scan,group))
    put(f,blob)
   assert [x['order']for x in blob]==[v[1]for v in group]
   pack.append(bind(f,out))
   for x in blob:
    for k,v in x['counts'].items():counts[k].update(v)
   progress('second',tag=tag,n=j+len(group),total=len(jobs),seconds=clock()-start)
 t=clock()-start
 print(tag,len(batch),{k:[v['raw'],v['technical'],v['combat'],v['submitted'],v['wins']]for k,v in counts.items()},round(t,1))
 u=dict(tag=tag,blocks=pack,counts=counts,facts=fh(HERE/'pofacts.py'),check=fh(HERE/'poread.py'),link=h['hash'],at=now(),n=len(batch),seconds=t)
 put(out/'done.json',u)
def run(*tags):
 for name in tags:
  if (Q/'review'/name/'done.json').exists():
   assert read(Q/'review'/name/'done.json')['link']==fh(Q/'runs'/name/'data.gz')
   continue
  review(name)
