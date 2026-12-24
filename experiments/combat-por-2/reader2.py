"""Standalone raw verification. Never imports the generator. Independent option and seed reductions."""
from pobase import *
import poread,gc
def dials(w,z):
 p=w['por'];ct=Counter()
 steps={t['step']:t for t in w['search_log']}
 for j,t in steps.items():
  q=t['stats'];ct['physical']+=q['steps'];ct['dup']+=q['duplicates']
  assert q['steps']<=max(96,p.get('cap',0)) or p['mode']==0
  ends=set();reveals=set()
  for x in t['options']:
   path=tuple(x['actions']);ends.add(path)
   if x['end'].get('terminal'):ct['realEnd']+=1
   else:
    assert x['end']['phase']=='PlayerTurnStart'
    ct['C']+=1
  for x in t['prefixes']:
   if 'event' not in x:continue
   path=tuple(x['prefix']+[x['reveal_action']])
   assert path not in ends
   reveals.add(path)
   ct['deep' if len(path)>1 else 'instant']+=1
   ct[x['event']]+=1
  for path in ends:
   assert all(path[:b] not in reveals for b in range(1,len(path)+1))
  ct['roots']+=1;ct['roomsWithEvents']+=int(bool(reveals))
  ct['reference']+=int(t['has_reference']);ct['noOptions']+=int(not t['count'])
  ct['eligibleMenu']+=int(t['legal']>1)
  ct['physicalBudget']+=int(q['steps']==p['cap'])
  ct['errors']+=q['invalid']
  ct['known']+=q['known_draws']
  if 'co'in t:ct['hard']+=1
  if 'scores'in t:
   ct['scored']+=len(t['scores']);ct['lists']+=1
 for k in ['b','c']:
  for r in z[k+'_receipts']:
   ct[k+'Invoked']+=1;ct[k+'Applied']+=int(r['applied'])
   for v in r['samples']:
    ct[k+'Physical']+=v['physical']
 for d in p.get('additional',[]):
  j=d['step'];lane='contest'if 'option'in d else 'free'
  duel=lane=='contest'
  ct[lane+'Calls']+=1;ct[lane+'Menu']+=d['width']
  ct[lane+'Admit']+=len(d['actions'])-int(duel)
  ct[lane+'Priced']+=sum(y is not None for y in d['values'][int(duel):])
  changed=d['chosen']!=d['actions'][0]
  ct[lane+'Changed']+=changed
  if changed:
   assert w['tape'][j]==d['chosen']
   ct[lane+'Played']+=1;ct[lane+'Reopen']+=int(j+1 in steps)
  if duel:ct[lane+'Reveal']+=len(d['actions'])-1
  else:
   actions={o['reveal_action']for o in steps[j]['prefixes']if 'event'in o and not o['prefix']}
   ct[lane+'Reveal']+=len(actions.intersection(d['actions']))
  for batch in d['samples'][int(duel):]:
   for v in batch:ct[lane+'Physical']+=v['physical']
 return ct
def task(t):
 tag,i,seed,stamp,isfight,arms=t
 root=Q/'runs'/tag
 data=read(root/'rows'/f'{i}.gz')
 rows=[];proof=[];ports={};keep={}
 for r in data:
  assert r['code']==stamp and r['seed']==seed and r['i']==i
  name=r['arm'];path=resolve(r['artifact'],root);obj=read(path)
  assert obj['seed']==seed and obj['code']==stamp and obj['cfg']==arms[name]
  assert r['items']==obj['row']['items']and len(r['items'])==len(obj['entries'])
  units=[];calls=Counter()
  for n,(a,x)in enumerate(zip(obj['entries'],r['items'])):
   assert a['seed']==seed and x['ok']==a['verified']
   if not a['verified']:
    assert a['status']in ('ActionLimit','native')
    units.append(dict(ok=False,reason=a['status'],id=n));continue
   c=poread.one(a,arms[name],a.get('offset',0),isfight)
   if name!='Official':assert not c['combat']and a['world']['por']['counts'][0]==0
   calls.update(c)
   w=a['world'];z=a['result'];m=w['settled']
   tape=w['tape']
   assert sig(tape)==x['tape'] and sum(f['potions']for f in m)==x['potions']
   assert x['roots']==len(w['search_log']) and x['status']==a['status']
   dial=dials(w,z)
   assert dial['physical']==x['stepsOpen'] and x['deep']==dial['deep'] and x['direct']==dial['instant']
   hp=w['ov_end']['hp'];win=int(a['status']=='Boss2Clear')
   if isfight:
    f,=m;hp=f['hp'];win=int(f['win'])
    assert n==x['id'] and f['entry']==x['entry']
    k=(sig(w['audit_root_public']),x['position'],a['offset'],sig(f['before']))
    assert k==ports.setdefault(n,k)
    assert sig(w['audit_root_public'])==x['root']
   assert x['hp']==hp and x['win']==win
   if not isfight:
    assert x['act1']==(w['ov_end']['act']==2)
    assert x['boss2']==int(any(g['room']=='Boss'and g['entry']['act']==2 for g in w['ov_fights']))
   assert math.isclose(x['cpu'],a['cpu']*1e-9)
   ext=w['por'].get('light',{})
   if ext:
    assert ext['stats']==x['light']and ext.get('route',[])==x['route']
    assert ext['stats'][15]==0
    if arms[name].get('planner')==2:
     rt=ext['route']
     assert rt[4]+rt[6]==dial['physical']
     assert rt[22]<=rt[18]
   u=dict(ok=True,id=n,hp=hp,win=win,drinks=x['potions'],status=a['status'],cpu=x['cpu'],actions=len(tape),fights=len(m),dial=dial)
   if isfight:u.update(room=f['room'],act=x['act'],name=f['enc'],boss=f['boss'],targets=x['targets'],turns=len(f['cs']),entry=f['entry'])
   else:u.update(act1=x['act1'],boss2=x['boss2'])
   units.append(u)
  assert dict(calls)==r.get('check',dict(calls))
  proof.append(dict(arm=name,donor=r['donor'],hash=r['artifact']['hash'],n=len(units),calls=calls,items=units))
  del obj
 return [i,seed,proof]
def init():
 gc.disable()
 import pohost
 pohost.affinity(m=65535)
def run(tag,*stages):
 p=Q/'review'/tag
 assert tag.isalnum()and not p.exists()
 reg=read(Q/'roster.gz')['worlds'];timer=clock()
 tracks={}
 with ProcessPoolExecutor(7,initializer=init)as pool:
  for st in stages:
   start=clock()
   taskfile=Q/'plans'/f'{st}.json'
   j=read(taskfile);h=fh(taskfile)
   head=read(Q/'runs'/st/'done.json')
   assert head['n']==head['ok']==len(j['ids'])
   work=[(st,i,reg[j['role']][i]['seed'],h,bool(j['origin']),j['arms'])for i in j['ids']]
   assert [x[2] for x in work]==j['seeds']
   cp=[];tots=Counter();n=0
   for row in pool.map(task,work,chunksize=1):
    if len(cp)%32==0:
     check(2e9);progress('independent',tag=tag,stage=st,done=n,n=len(work))
    cp.append(row);n+=1
    for arm in row[2]:tots.update(arm['calls'])
    if len(cp)==64 or n==len(work):
     put(p/st/f'{n}.gz',cp,level=3);cp=[]
   assert tots['fights']==head['fights']and tots['roots']==head['roots']
   tracks[st]=dict(n=n,counts=tots,seconds=clock()-start)
   print(now(),st,n,tots['raw'],tots['combat'],tots['submitted'],round(clock()-start,3))
 put(p/'done.json',dict(seconds=clock()-timer,tracks=tracks))
def fetch(tag,st):
 p=Q/'review'/tag/st
 for f in sorted(p.glob('*.gz'),key=lambda x:int(x.stem)):
  yield from read(f)
