"""Post-reveal descriptive reader. Re-read all raw confirmation starts and matched L/Wide entries.
No game, pricing, branch search, weight, host or primary analysis code imported.
"""
from pobase import *
import multiprocessing as mp
from statistics import fmean
def fetch(ticket,path):
 f=path/ticket['path'];b=f.read_bytes()
 assert len(b)==ticket['size'] and sha(b)==ticket['hash']
 return orjson.loads(gzip.decompress(b))
def record(a):
 w=a['world']
 s=dict(win=int(w['status']=='Boss2Clear'),hp=w['ov_end']['hp'],act=w['ov_end']['act'],steps=len(w['tape']),
  act1=int(w['ov_end']['act']==2),entry1=0,entry2=0,clear1=0,clear2=0,rooms=len(w['ov_fights']),
  cap=int(w['status']=='Truncated'),potions=sum(t['potions']for t in w['settled']),actions=sum(len(t['actions'])for t in w['settled']))
 assert a['seed']==w['world'] and a['verified'] and len(w['settled'])<=s['rooms']<=len(w['settled'])+1
 closed={x['entry_step']:x for x in w['settled']}
 for f in w['ov_fights']:
  if f['room']!='Boss':continue
  e=f['entry'];act=str(e['act']);t=closed.get(f['step'])
  assert not s['entry'+act]
  s['entry'+act]=1;s['pre'+act]=e['hp'];s['drugs'+act]=len(e['potions']);s['boss'+act]=f['enc']
  if t:
   # Pre-battle outer projection can precede e.g. Blood Vial. Keep both measurements.
   assert 0<t['entry']<=t['before'][0] and t['enc']==f['enc'] and f['floor']==t['floor']
   s['in'+act]=t['entry']
   s['clear'+act]=int(t['win']);s['out'+act]=t['hp']
 if w['status']!='Truncated':assert s['clear1']==s['act1']and s['clear2']==s['win']
 if s['cap']:
  idx=w['ov_fights'][-1]['step'];x=w['search_log']
  s['lastRoom']=w['ov_fights'][-1]['enc'];s['lastN']=s['steps']-idx
  s['lastRoot']=x[-1]['step'];s['lastRank']=x[-1]['baseline_binding']['card']
  s['tailMenu']=str(w['tape'][-12:]);s['lastTurn']=x[-1]['turn']
 return s
def quote(a):
 w=a['world'];st=Counter()
 for x in w['por'].get('additional',[]):
  tag='contest' if 'option'in x else 'free'
  y=x['values'];u=x['actions'].index(x['chosen'])
  assert x['chosen']==w['tape'][x['step']] and len(x['keys'])==2
  st[tag+'_n']+=1
  st[tag+'_alt']+=len(y)-1
  st[tag+'_changed']+=int(u>0)
  if u:
   gap=y[u]-y[0];assert gap>x['margin']
   v0=[v['quote']for v in x['samples'][0]]or [y[0]]*2
   v1=[v['quote']for v in x['samples'][u]]
   gap2=[b-c for b,c in zip(v1,v0,strict=True)]
   assert math.isclose(fmean(gap2),gap,rel_tol=1e-5,abs_tol=1e-5)
   st[tag+'_both']+=int(min(gap2)>0)
   st[tag+'_bothMargin']+=int(min(gap2)>x['margin'])
   st[tag+'_opposed']+=int(min(gap2)<0)
   st[tag+'_gap']+=gap
   st[tag+'_hard']+=int(x['room']in ('Elite','Boss'))
   act=x['samples'][u][0]['actions'][0][2].split(' ')[0]
   st[tag+'_'+act]+=1
 for k in 'bc':
  for x in a['result'][k+'_receipts']:
   for r in x['samples']:
    st[k+'_actions']+=int(r['physical'])
    if not r['verified']:st[k+'_'+r['failure']]+=1
 for x in w['por'].get('additional',[]):
  for y in x['samples']:
   for r in y:
    st['d_actions']+=int(r['physical'])
    if not r['verified']:st['d_'+r['failure']]+=1
 return st
def stage(z,d,c):
 if 'por_replaced'in z:return 'contest'
 if 'chance_override'in z:return 'B'
 if 'chosen'in z:return 'plan'
 if 'first_override'in z:return 'C'
 if z['step']in d:return 'D'if d[z['step']]['chosen']!=z['actor']else 'Dkeep'
 if z['step']in c:return 'Ckeep'
 return 'base'
def divergence(a,b,seed,j,tag):
 assert a['world']['audit_root_public']==b['world']['audit_root_public']
 w=a['world'];z=b['world']
 left=w['settled'][0];right=z['settled'][0]
 assert left['entry']==right['entry']and left['before']==right['before']and left['enc']==right['enc']
 x=w['tape'];y=z['tape']
 info=dict(seed=seed,idx=j,tag=tag,enc=left['enc'],room=left['room'],act=w['ov_fights'][0]['entry']['act'],
     a=left['hp'],b=right['hp'],won=int(right['win'])-int(left['win']),hp=right['hp']-left['hp'],pot=right['potions']-left['potions'],
     entry=left['entry'],prefix=a['offset'],trace=int(bool(w['por']['public'])))
 if x==y:
  assert not info['hp']and not info['won']and not info['pot']
  return dict(info,L='same',Wide='same',root='same')
 k=next(i for i,(t,u)in enumerate(zip(x,y))if t!=u)
 roots=[];info['step']=k
 for arm,r in [('L',a),('Wide',b)]:
  v=r['world'];u=next(q for q in reversed(v['search_log'])if q['step']<=k)
  d={p['step']:p for p in v['por'].get('additional',[])if 'option'not in p}
  c={p['step']for p in r['result']['c_receipts']}
  roots.append(u['step'])
  info[arm]=stage(u,d,c);info[arm+'Step']=u['step'];info[arm+'Choice']=v['settled'][0]['actions'][k][2]
  info[arm+'Options']=u['count'];info[arm+'Lead']=u['baseline_binding']['card']
  info[arm+'At']=v['tape'][k]
 info['root']='now'if roots==[k,k]else 'queued' if roots[0]==roots[1]else 'asynchronous'
 return info
def part(params):
 tag,i,rows=params;path=Q/'runs'/tag;out=[]
 for k,ok,s,ref in rows:
  if not ok:
   out.append(dict(order=i,arm=k,seed=s,tag=tag,unresolved=True))
   continue
  d=fetch(ref,path);a=d['payload']
  assert d['arm']==k and a['seed']==s and d['research']==tag
  out.append(dict(order=i,arm=k,seed=s,tag=tag,unresolved=False,counters=quote(a),**record(a)))
 return out
def battle(q):
 tag,s,idx,r,t=q
 p=Q/'runs'/tag
 a=fetch(r,p);b=fetch(t,p);g=[]
 assert a['arm']=='L'and b['arm']=='Wide'
 for j,(u,v)in enumerate(zip(a['duels'],b['duels'],strict=True)):
  if u['verified']and v['verified']:g.append(divergence(u,v,s,j,tag))
 return g
def pin(num):
 info=ctypes.WinDLL('kernel32')
 with num.get_lock():slot=num.value;num.value+=1
 assert info.SetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.c_size_t(255 if slot<4 else 65535))
def one(pool,t):
 tag=t['tag'];target=Q/'journey'/tag
 if (target/'done.json').exists():return
 base=Q/'runs'/tag
 assert fh(base/'data.gz')==read(Q/'review'/tag/'done.json')['link']
 z=read(base/'data.gz')
 if t['kind']=='porun':
  work=[(tag,y['id'],[(y['arm'],y['ok'],y['seed'],y.get('artifact'))]) for y in reversed(z)];fn=part
 else:
  a={y['seed']:y for y in z if y['arm']=='L'and 'artifact'in y}
  work=[(tag,y['seed'],y['id'],a[y['seed']]['artifact'],y['artifact'])for y in reversed(z)if y['arm']=='Wide'and y['seed']in a];fn=battle
 start=clock();units=[];count=0
 for j in range(0,len(work),64):
  if paused():raise RuntimeError('stop')
  check(0,1300)
  f=target/f'part{j}.gz'
  if not f.is_file():
   g=[v for a in pool.map(fn,work[j:j+64])for v in a];put(f,g)
  else:g=read(f)
  units.append(bind(f,target));count+=len(g)
  progress('post-analysis',tag=tag,n=min(j+64,len(work)),total=len(work),host=health())
 put(target/'done.json',dict(group=tag,chunks=units,records=count,elapsed=clock()-start))
 print(tag,count,round(clock()-start,1))
def run(*args):
 protocol=read(X/'protocol.json')
 assert read(X/'results.json')['protocol']==fh(X/'protocol.json')
 reg=[t for t in protocol['steps']if not t['tag'].startswith('Donor')]
 start=clock()
 with ProcessPoolExecutor(7,initializer=pin,initargs=(mp.Value('i',0),))as pool:
  for t in reg:one(pool,t)
 print(now(),clock()-start)
