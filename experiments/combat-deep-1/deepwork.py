"""One locked sequence. Only anonymous technical totals are returned during production."""
from pobase import *
import deepdev as dev,deepplan as plan,deepnative as nd,deepread as reader,deepcert,poentry,polab,gc
ROOT_ARMS=['P','D1','Sync','Race','Top','Small','RaceS','TopS','SmallS','m1','m2','m4','m8','m16','Pre','Top4','Top4S','Race4','Race4S']
ARMS=['P','Width','Top','Fresh','Carry']
def start(label):
 global spec
 spec=read(Q/'protocol.json')
 assert fh(Q/'protocol.json')==fh(X/'protocol.json')and fh(Q/'roster.gz')==spec['roster']
 assert spec['natural'] is False and spec['build']==polab.engine('d1')
 for k,h in spec['scripts'].items():assert fh(HERE/k)==h,k
def slim(f,root,z):
 dev.compact(f,z)
 return bind(f,root)
def grab(root,r):return dev.unpack(resolve(r,root))
@lru_cache(1)
def ids():return read(Q/'roster.gz')['worlds']
def uid(role,i):
 z=ids()[role][i]
 assert role in ('root','fight')
 return z['seed']
def select(role,i,a):
 # Eligibility from the parent trajectory only. No win, HP outcome or proposed change test.
 w=a['world'];tickets=[]
 for j,f in enumerate(w['settled']):
  if role=='fight':tickets.append([j,None,None])
  else:
   at=f['entry_step'];end=at+len(f['actions'])
   tickets.extend([j,k,t['step']-at]for k,t in enumerate(w['search_log']) if at<=t['step']<end)
 key=nd.coord('uniform-ticket',role,i,a['seed'])
 return dict(n=len(tickets),key=key,pick=random.Random(key).choice(tickets) if tickets else None)
def material(source):
 if source.is_file():
  v=read(source)
  for a in v.get('arms',{}).values():
   if 'artifact'in a:resolve(a['artifact'],polab.base)
  return v
def supply(i,role,args,res):
 seed=args['seed'];arm=args['donor']
 c=dev.cfg(arm);check(res)
 a=polab.full(seed,c)
 assert a['verification']=='FULL'and a['verified']
 m=dev.met(a,c)
 item=select(role,i,a)
 f=polab.base/'traces'/f'{i}.br'
 t=slim(f,polab.base,a)
 return dict(i=i,seed=seed,role=role,donor=arm,arms={arm:dict(m,artifact=t,service=a['service_s'])},ticket=item,status='ok')
def supplier(role,i):
 p=Q/'runs'/('supply'+role);r=read(p/'index'/f'{i}.gz')
 if r['status']!='ok'or not r['ticket']['pick']:return r,None,None
 a=grab(p,r['arms'][r['donor']]['artifact'])
 assert r['ticket']==select(role,i,a)and a['seed']==r['seed']
 b=poentry.encounter(a,r['ticket']['pick'][0])
 return r,a,b
def root(i,role,args,res):
 r,a,b=supplier(role,i)
 if b is None:return dict(i=i,status='absent',arms={})
 j,k,at=r['ticket']['pick']
 v=poentry.battle(b,dict(PARENT,inspect=True))
 if not v['verified']:return dict(i=i,status=v['status'],arms={})
 assert poentry.parity(a,j,v)
 w=v['world'];kk=next(x for x,z in enumerate(w['search_log'])if z['step']==at)
 assert a['world']['search_log'][k]['step']==at+len(b['prefix'])
 stat=dev.met(v,PARENT,len(b['prefix']),True)
 cpu=polab.live.arena.cpu()
 x,m=plan.offline(v,kk,b)
 effort=(polab.live.arena.cpu()-cpu)/1e9
 proof=deepcert.inspect(b,m.tape,x)
 assert set(x['choice'])==set(ROOT_ARMS)
 data=dict(a=v,x=x,k=kk,proof=proof)
 f=polab.base/'traces'/f'{i}.br';rec=slim(f,polab.base,data)
 return dict(i=i,j=j,k=kk,at=at,seed=r['seed'],role=role,entry=b['hash'],pub=x['public'],M=len(x['book']['pool']),
     arms={'matrix':dict(artifact=rec,effort=effort,elapsed=x['seconds'],proof=proof,parent=stat)},stop=x['stop'],status='ok')
def outcome(v):
 w=v['world'];f,=w['settled']
 return dict(hp=f['hp'],win=int(f['win']),potions=f['potions'],turns=len(f['cs']),actions=len(f['actions']),entry=f['entry'],
    signature=sig(w['tape']),counters=w['ov_end']['native_counters'],actor=w['por']['counts'][0],limit=int(v['status']=='ActionLimit'))
def fight(i,role,args,res):
 r,a,b=supplier(role,i)
 if b is None:return dict(i=i,status='absent',arms={})
 start=clock();arms={};p=polab.base
 for name in dev.order(ARMS,i):
  check(res)
  cfg=args['arms'][name];f=p/'traces'/str(i)/(name+'.br')
  if f.exists():v=dev.unpack(f)
  else:
   v=poentry.battle(b,cfg)
   dev.compact(f,v)
  assert v['seed']==r['seed']
  if not v['verified']:arms[name]=dict(status=v['status'],artifact=bind(f,p));continue
  m=dev.met(v,cfg,len(b['prefix']),True)
  if r['donor']=='P'and name=='P':assert poentry.parity(a,b['idx'],v)
  cert=deepcert.audit_live(v,b)
  arms[name]=dict(m,status='ok',result=outcome(v),proof=cert,artifact=bind(f,p))
 return dict(i=i,seed=r['seed'],donor=r['donor'],j=b['idx'],entry=b['hash'],role=role,room=b['room'],act=b['act'],enc=b['enc'],
       arms=arms,status='ok',elapsed=clock()-start)
def trial(b,tape,path,k,at,stamp,key):
 cfg=dict(PARENT,tx_key=key,tx_at=at,tx_force=tape+path,tx_offset=len(b['prefix']))
 a=poentry.battle(b,cfg);w=a['world']
 if not a['verified']:return a,dict(status=a['status'])
 assert w['tape'][:at+len(path)]==tape+path
 assert w['depth']['root']==stamp and w['por']['paid'][7][0]==at+len(path)
 assert not w['search_log'] or w['search_log'][0]['step']==at+len(path)
 m=dev.met(a,cfg,len(b['prefix']),True)
 return a,dict(status='ok',result=outcome(a),meta=m)
def lanes(i,b,tape,stamp,choices,pathmap,count,domain,res):
 p=polab.base;at=len(tape);mapping={}
 for name,index in choices.items():mapping.setdefault(tuple(pathmap[index]),[]).append(name)
 rows={};check(res)
 for k in range(count):
  key=nd.coord(domain,i,b['hash'],at,k)
  for index,(q,names) in enumerate(mapping.items()):
   f=p/'traces'/str(i)/f'{k}-{index}.br';token=f'{k}-{index}'
   if f.is_file():
    item=dev.unpack(f);assert item['key']==key and item['path']==list(q) and names==item['names']
    z=item['row']
   else:
    a,z=trial(b,tape,list(q),k,at,stamp,key)
    dev.compact(f,dict(key=key,names=names,path=q,row=z,a=a))
   rows[token]=dict(k=k,key=key,names=names,path=q,artifact=bind(f,p),**z)
 return rows
def value(i,role,args,res):
 srcdir=Q/'runs/root';record=read(srcdir/'index'/f'{i}.gz')
 if record['status']!='ok':return dict(i=i,arms={},status='absent')
 r,a,b=supplier('root',i)
 y=grab(srcdir,record['arms']['matrix']['artifact'])
 x=y['x'];w=y['a']['world'];at=x['step'];tape=w['tape'][:at]
 assert b['hash']==record['entry']and x['public']==record['pub']
 rows=lanes(i,b,tape,w['depth']['obs'][at],x['choice'],[m['path']for m in x['book']['pool']],args['eval'],'evaluation',res)
 return dict(i=i,role=role,arms=rows,status='ok',seed=r['seed'],entry=b['hash'])
def risk(i,role,args,res):
 r,a,b=supplier('fight',args['i'])
 old=Q/'runs/fight';arm=args['arm']
 z=read(old/'index'/f"{args['i']}.gz")
 y=grab(old,z['arms'][arm]['artifact']);w=y['world'];j=args['step']
 event=next(u for u in w['por']['decisions']if u['step']==j)
 cert=event['certificate'];assert cert['waived']and event['index']!=cert['cert']
 tape=w['tape'][:j]
 choices={'due':cert['cert'],'risk':event['chosen']}
 paths=[s['path']for s in event['book']['pool']]
 rows=lanes(i,b,tape,w['depth']['obs'][j],choices,paths,args['eval'],'waiver-'+str(args['i'])+'-'+str(j),res)
 for v in rows.values():
  if 'due'in v['names']and v['status']=='ok':
   assert v['result']['hp']==cert['hp'] and v['result']['win']
 return dict(i=i,role=role,arms=rows,status='ok',seed=r['seed'],episode=args)
def production(job):
 gc.disable()
 i,label,role,args,res=job;f=polab.base/'index'/f'{i}.gz'
 if f.exists():return material(f)
 check(res)
 begin=clock()
 try:
  x=dict(supply=supply,root=root,value=value,fight=fight,risk=risk)[label](i,role,args,res)
 except RuntimeError:
  detail=traceback.format_exc()
  if not polab.detach(detail):raise
  put(polab.base/'exceptions'/f'{i}.txt',detail)
  x=dict(i=i,arms={},status='native')
 if i%7==0:gc.collect()
 x['wallTotal']=clock()-begin
 put(f,x);return x
def sacrifices(n):
 cases=[]
 for i in range(n):
  srcdir=Q/'runs/fight';r=read(srcdir/'index'/f'{i}.gz')
  for arm,q in r['arms'].items():
   if not q.get('depth') or q['status']!='ok':continue
   w=grab(srcdir,q['artifact'])['world'];h=[u['step']for u in w['por']['decisions']if (u.get('certificate')or{}).get('waived')]
   cases.extend(dict(i=i,arm=arm,step=t,first=j==0,eval=16)for j,t in enumerate(h))
 return cases
def rehearsal(i):
 gc.disable()
 s=dev.donor(i)['seed']
 x=polab.full(s,dev.cfg('L'if i%2 else'P'));c=dev.met(x,dev.cfg('L'if i%2 else'P'))
 t=select('root',i,x);j,k,at=t['pick'];b=poentry.encounter(x,j)
 v=poentry.battle(b,dict(PARENT,inspect=True));w=v['world']
 if not i%2:poentry.parity(x,j,v)
 else:at=0
 kk=next(k for k,t in enumerate(w['search_log'])if t['step']==at)
 row,m=plan.offline(v,kk,b,K=2,K0=1)
 proof=deepcert.inspect(b,m.tape,row)
 f=polab.base/'traces'/f'{i}.br'
 h=slim(f,polab.base,dict(b=b,v=v,x=row,k=kk,proof=proof))
 z=dict(i=i,arms=dict(src=dict(artifact=h)),meta=c)
 put(polab.base/'index'/f'{i}.gz',z);return z
def preview(i):
 gc.disable()
 y=dev.unpack(Q/'dev/transactions/traces'/f'{i}.br')
 b=y['b'];x=y['x'];w=y['v']['world'];at=x['step'];tape=w['tape'][:at]
 rows=lanes(i,b,tape,w['depth']['obs'][at],x['choice'],[m['path']for m in x['book']['pool']],3,'dev-only',1e9)
 x=dict(i=i,arms=rows)
 put(polab.base/'index'/f'{i}.gz',x);return x
def run(label,*extra):
 if label=='transactions':return dev.loop(label,'d1',list(range(8)),rehearsal,6)
 if label=='preview':return dev.loop(label,'d1',list(range(8)),preview,6,True)
 start(label)
 # Only acceptance after one global precommit; no natural comparison code here.
 old=None
 for tag in ['supplyroot','supplyfight','root','fight','value','risk']:
  if tag==label:break
  old=tag
 else:raise ValueError(label)
 if old:assert (Q/'runs'/old/'done.json').exists()
 role='root'if label in ('root','supplyroot','value')else'fight'
 n=spec['N'][role];res=spec['reserve'][label]
 if label=='risk':
  cases=sacrifices(n);n=len(cases)
  put(Q/'risk-list.gz',cases)
 elif label=='value':assert (Q/'runs/root/done.json').exists()
 jobs=[]
 for i in range(n):
  if label.startswith('supply'):arg=dict(seed=uid(role,i),donor='P'if role=='root'or i%2==0 else'L')
  elif label=='risk':arg=cases[i]
  else:arg=dict(arms=spec['arms'],eval=spec['K_eval'])
  jobs.append([i,'supply'if label.startswith('supply')else label,role,arg,res])
 dev.loop(label,'d1',jobs,production,spec['workers'],label in ('value','risk'),'runs',res)
