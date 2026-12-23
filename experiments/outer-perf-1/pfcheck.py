"""Independent consumer. Reads the entire issue chain and every payload, never starts a game."""
from pfsem import *
from pfhost import affinity,sizes
from statistics import mean,median
def parse(p,h=None,n=None):
 b=p.read_bytes()
 if h:assert len(b)==n and hashlib.sha256(b).hexdigest()==h,p
 return orjson.loads(gzip.decompress(b)if p.suffix=='.gz'else b)
def checked(d,r):
 p=d/r['path'];assert path0(p).is_relative_to(d)
 return parse(p,r['hash'],r['size'])
def register():
 import od1_fence as fence,numpy as np
 gate=read(D/'live/occupancy.json');used=np.unpackbits(np.fromfile(resolve(gate['file'],T),np.uint8))
 xl=read(Y/'registry.gz');reg=read(X/'roster.gz')
 assert reg['previous']==fh(Y/'registry.gz')and reg['gate']==gate['file']['hash']==xl['gate']
 assert gate['covered']==7061144 and gate['streams']==fh(U/'streams.json')
 assert len(used)==gate['bits']and reg['before']==xl['after']
 from od_ids import canon
 rows=reg['worlds']
 early=sum([rows[g]for g in reg['oldRoles']],[])
 assert [v['seed']for v in early]==[d['seed']for d in read(U/'blocks/pilot/000000.gz')['records']]
 new=[x for k,vs in rows.items()if k not in reg['oldRoles']for x in vs]
 other=sum(xl['worlds'].values(),[])
 for v in new+other+early:assert canon(v['seed'])==v
 keys=lambda rows:[n for d in rows for n in (d['seed'],int(d['master'])&0xffffffff)]
 assert len(set(keys(early+new+other)))==2*len(early+new+other)
 assert fence.occupied(used,keys(early)).all() and not fence.occupied(used,keys(new+other)).any()
 assert reg['after']==reg['before']+len(new)*2
 return dict(OD1=gate['covered'],XL=len(other),reused=len(early),new=len(new),after=reg['after'],disjoint=True,training=0)
def payload(arg):
 base,r=arg
 import second
 s,arm,loc,key,n,*_=r['ref'];assert s==r['seed']==r['read']['seed']and arm=='L'and r['read']['hash']==key
 assert r['read']['status']==r['status']and r['ok']==(r['status']in ('Boss2Clear','Death'))
 a=parse(base/loc,key,n);assert loc==f'pilot/{s}-L.gz' and r['status']==a['status']
 second.full(a)
 w=a['world'];pr=a['proof'];assert r['read']['signature']==a['signature']and a['world']['world']==s
 assert r['read']['verification']==('FULL'if r['ok']else 'FULL-prefix')
 assert len(w['tape'])==w['steps']<=2500 and pr['counts']==r['read']['counts']
 extra=checked(base,r['evidence']);e=receipt_core(extra)
 data,lab,meta=[checked(base,r['part']['files'][k])for k in ['inputs','labels','index']]
 assert data['schema']=='public-od1/v1' and data['cards']==w['cards']and data['maps']==w['maps']
 assert len(lab['index'])==len(data['states'])==len(lab['supervision'])==r['audit']['rows']
 assert r['y']==lab['y']==r['audit']['y']
 assert len(meta['fights'])==len(w['ov_fights']) and len(lab['selected'])==r['audit']['taken']
 selected=set(lab['selected']);blocked=0
 for i,((step,kind,idx),label)in enumerate(zip(lab['index'],lab['supervision'],strict=True)):
  if kind=='card':
   assert (i in selected)==(w['tape'][step]==idx)
   if i not in selected:
    assert label==[[None,None,None],[0,0,0]];blocked+=1
 assert blocked==r['audit']['projections']-len(selected)
 calls=Counter()
 for k in 'bc':
  samples=[x for row in e[k]for x in row['samples']]
  from pfquotes import account
  calls[k],rejected=account(e[k],k,pr['counts'])
  if rejected:calls[k+'_rejected']=rejected
 # Additional digest includes Actor call counts, exact menus, every target, full receipts,
 # applied/rejected candidates, original fields, unexecuted projections and masks.
 digests=dict(physical=sig(material_core(a)),receipts=sig(e),published=sig(baseline(r)))
 for k in 'bc':
  for row in e[k]:
   for v in row['samples']:v.pop('native_profile')
 signed=[w['tape'],w['settled'],w['ov_end'],w['act2_milestones'],w['ov_fights'],w['rows'],e['search'],e['b'],e['c'],a['network'],a['lanes'],a['status'],pr['counts']]
 assert sig(signed)==a['signature'],s
 assert w['hard']==[[v['step'],v['co']['actor'],v['co']['limit'],v['stats']['steps']]for v in e['search']if 'co'in v]
 timings=Counter()
 for k in ('pipe_read_and_native_ns','decode_ns','reply_ns','expand_cards_ns','episode_read_decode_ns'):
  timings[k[:-3]]=extra['host'].get(k,0)/1e9
 timings['Cscore']=sum(sum(x.values())for x in extra['host']['C_score'].values())/1e9
 parts=[];work=Counter();log=extra['search']
 for j,f in enumerate(w['ov_fights']):
  end=w['ov_fights'][j+1]['step']if j+1<len(w['ov_fights'])else w['steps']
  act=f['entry']['act'];group=f['room'];room=group if group in ('Boss','Elite')else 'Normal'
  steps=[x for x in log if f['step']<=x['step']<end]
  assert all(('co'in x)==(room in ('Elite','Boss')and act==2) and x['stats']['steps']<=96 for x in steps),(s,j)
  acts=len(w['settled'][j]['actions'])if j<len(w['settled'])else end-f['step']
  transitions=sum(v['stats']['steps']for v in steps)
  gen=sum(v['generation_ns']for v in steps)/1e9
  parts.append([act,room,acts,len(steps),transitions,gen])
  work['actions']+=acts;work['transitions']+=transitions;work['roots']+=len(steps)
 assert work['roots']==len(log) and work['transitions']==e['metrics']['search_steps']
 assert len(w['settled'])==r['read']['battles']
 rr=r['time']['r']
 if not rr.get('restored'):assert rr['fights']==len(parts)and rr['steps']==w['steps']
 return dict(seed=s,status=a['status'],ok=r['ok'],sem=digests,steps=w['steps'],fights=len(parts),rooms=parts,blocked=blocked,**calls,**work,timing=timings,choice=r['audit']['taken'])
def worker():affinity(m=255)
def meter(tag):
 matches=[]
 for p in (Q/'meter').glob('pfrun-*.jsonl'):
  with p.open('rb')as f:line=f.readline()
  if line and orjson.loads(line)['args'][:2]==['pfrun',tag]:matches.append(p)
 return sorted(matches)
def job(p):
 rows=[orjson.loads(l)for l in p.read_bytes().splitlines()]
 assert rows[-1]['drained'] and not rows[-1]['active']and rows[-1]['exit']==0
 u,z=rows[0],rows[-1];sec=z['t']-u['t'];assert sec>0 and all(a['t']<=b['t'] for a,b in zip(rows,rows[1:]))
 cpu=z['user']+z['kernel']
 assert all(healthy(y)for y in rows)
 c=[sum(z['busy'][i:j])-sum(u['busy'][i:j])for i,j in ((0,8),(8,16))]
 return dict(start=u['t'],end=z['t'],seconds=sec,cpu=cpu,cores=cpu/sec,P=c[0]/sec,E=c[1]/sec,systemOther=(sum(c)-cpu)/sec,
    peak=z['jobPeakCommit'],read=z['ioread'],write=z['write'],ram=min(y['ram']for y in rows),free=min(y['free']for y in rows),
    ac=min(y['ac']for y in rows),clockMHz=median([v for y in rows for v in y['MHz']])if z['MHz'] else None,
    processes=z['totalProc'],live=max(v['active']for v in rows),drained=True,log=bind(p,Q))
def reassess(tag,pool):
 begin=clock()
 base=run_path(tag);cfg=parse(base/'start.json');launch=parse(base/'launch.json');done=parse(base/'done.json');g=cfg['config']
 assert cfg['identity']==fh(X/'identity.json')==fh(Q/'identity.json')
 assert cfg['digest']==sig(g)and cfg['sequence']==sig(cfg['keys'])and cfg['keys']==plans()[cfg['panel']]
 assert fh(base/'build.json')==fh(U/'build.json')
 assert all(fh(HERE/k)==h for k,h in cfg['code'].items())
 assert cfg['tag']==tag
 ms=[job(p)for p in meter(tag)];assert ms[0]['start']<=launch['t']and ms[-1]['end']>=done['verify']
 readers={};epochs=sorted((base/'epochs').glob('*.json'))
 assert all(not parse(v)['failed']for v in epochs)
 for d in (base/'slots').iterdir():
  z=parse(d/'worker.json')
  slot=z['slot'];k=z['kind'];assert 0<=slot<g[k]
  expect=(255 if slot<g['P']else 65280 if slot<g['P']+g['E']else 65535)if k=='r'else 65535
  assert z['actual']==z['mask']==expect and z['before']==65535
  subs=[parse(p)for p in d.glob('*.json')if p.name!='worker.json']
  assert all(m['actual']==expect and m['ppid']==z['pid']for m in subs)
  if k=='r':
   assert len([m for m in subs if str(m['exe']).endswith('.exe')])>=6
   assert any(str(m['exe'])==str(A/read(U/'build.json')['binary']['path'])for m in subs)
  readers[z['epoch'],z['pid']]=(k,slot)
 parent=root=prior=fh(base/'start.json');results=[];keys=[];skipped=[];blocks=[];seen=[]
 start=launch['t'];last=start;first=None;times=[];bs=[]
 for i,path in enumerate(sorted((base/'blocks').glob('*.gz'))):
  q=base/'issue'/f'{i:03d}.json'
  u=parse(q);assert u['root']==root and u['prior']==prior and u['index']==i and u['offset']==128*i
  assert path.name==f'{i:03d}.gz'and u['seeds']==cfg['keys'][128*i:128*(i+1)]
  prior=fh(q)
  a=parse(path);info=parse(base/'delivered'/path.with_suffix('.json').name)
  assert a['index']==i and a['issue']==prior and a['parent']==parent and a['root']==root
  assert [r['seed']for r in a['records']]==u['seeds']
  assert info['from_issue']==a['start']==u['t']>=start
  if first is None:first=u['t']
  if i>=g['buffer']:assert u['t']>=bs[i-g['buffer']]['end']
  p=info['publish'];end=info['readback'];assert last<p<end<done['finish']
  blocks.append(bind(path,base));parent=blocks[-1]['hash'];assert parent==info['hash']
  for j,r in enumerate(a['records']):
   assert r['seed']not in seen
   seen.append(r['seed'])
   if r['ok']:keys.append([i,j])
   else:skipped.append([i,j,r['seed'],r['status']])
   t=r['time']
   for k in 'rqvz':
    m=t[k];assert m['seed']==r['seed']and readers[m['epoch'],m['pid']]==(k,m['slot'])
    assert u['t']<=m['sent']<=m['begin']<=m['end']<=m['recv']<=p
   assert t['r']['recv']<=min(t['v']['sent'],t['q']['sent'])and t['v']['recv']<=t['z']['sent']
   times.append(t)
  snap=parse(base/'snapshots'/path.name)
  assert snap['blocks']==blocks and snap['identity']==root and snap['worlds']==keys
  batch=[(base,r)for r in a['records']]
  data=list(pool.map(payload,batch,chunksize=2))
  results.extend(data);assert len(data)==len(batch)and info['ok']==sum(x['ok']for x in data)
  detail={};drain=0;startGen=math.inf
  for k in 'rqvz':
   a1=[r['time'][k]for _,r in batch];wall=sum(y['end']-y['begin']for y in a1)
   stop=max(y['end']for y in a1);beg=min(y['begin']for y in a1);lastbegin=max(y['begin']for y in a1)
   if k=='r':drain=stop;startGen=beg
   detail.update({k+'First':beg,k+'End':stop,k+'Busy':wall,k+'Tail':stop-lastbegin,k+'Wait':sum(y['begin']-y['sent']for y in a1),
     k+'Idle':g[k]*(stop-beg)-wall,k+'Backlog':max(sum(y['sent']<=x['sent']<y['begin']for y in a1)for x in a1)})
  bs.append(dict(tag=tag,idx=i,first=u['t'],start=last,end=end,span=end-last,latency=end-u['t'],gap=max(u['t']-last,0.),overlap=max(last-u['t'],0.),
     publish=end-p,afterR=p-drain,init=startGen-u['t'],n=len(data),ok=info['ok'],bytes=info['size'],**detail))
  last=end
 assert seen==cfg['keys']and done['qualified']==len(keys)and done['head']==parent and done['issued']==len(results)
 assert done['unresolved']==skipped and len(results)==len(set(seen))and len(bs)==len(list((base/'issue').glob('*.json')))==len(list((base/'snapshots').glob('*.gz')))
 sec=last-first;assert math.isclose(sum(z['span']for z in bs),last-start)
 semantics=sig([[v['seed'],v['status'],v['sem']]for v in results])
 n=len(keys);full=ms[-1]['end']-ms[0]['start'];cost=sum(z['cpu']for z in ms)
 count=Counter()
 for v in results:count.update({k:v[k]for k in ['steps','fights','actions','roots','transitions','blocked','choice','b','c']})
 lim=sizes(base)
 z=dict(tag=tag,panel=cfg['panel'],source=cfg['sequence'],digest=cfg['digest'],config=g,head=parent,semantics=semantics,
   issued=len(results),n=n,unresolved=len(skipped),seconds=sec,first=first,last=last,rate=n/sec,full=full,fullRate=n/full,fromLaunch=last-start,
   rspan=max(t['r']['end']for t in times)-min(t['r']['begin']for t in times),cpu=cost,cost=cost/n,readers=len(readers),epochs=len(epochs),counts=count,**lim)
 path=Q/'audits'/(tag+'.gz')
 doc=dict(summary=z,worlds=results,blocks=bs,jobs=ms,source=fh(HERE/'pfcheck.py'))
 if not ARC and not(Q/'closed.json').exists()and not path.exists():put(path,doc)
 elif path.exists():
  old=read(path)
  if old['source']==fh(HERE/'pfcheck_v1.py'):doc['source']=old['source']
  assert old==doc,tag
 print(now(),tag,n,round(sec,3),round(n/sec,4),semantics[:16],round(clock()-begin,3),flush=True)
 return doc
def pairs(a,b):
 l,r=a['summary'],b['summary']
 assert l['source']==r['source']and l['issued']==r['issued']
 for x,y in zip(a['worlds'],b['worlds'],strict=True):
  assert x['seed']==y['seed']
  if x['sem']!=y['sem']:
   home=[run_path(z['tag']) for z in (l,r)];s=x['seed']
   for k,f in [('pilot',material_core),('receipts',receipt_core)]:
    require(*[f(read(d/k/(f'{s}-L.gz'if k=='pilot'else f'{s}.gz')))for d in home],[s,k])
   require(x['sem'],y['sem'],[s,'record'])
 assert l['semantics']==r['semantics'] and l['counts']==r['counts']
 return l['seconds']/r['seconds']
def run(*tags):
 verify()
 with ProcessPoolExecutor(5,initializer=worker)as pool:
  for tag in tags:reassess(tag,pool)
if __name__=='__main__':
 with ProcessPoolExecutor(5,initializer=worker)as pool:
  for tag in sys.argv[1:]:reassess(tag,pool)
