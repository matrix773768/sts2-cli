"""Offline effect reader. Never consulted by policy, candidate nomination, or dose."""
from pobase import *
import tgmetrics as m,tgread,tgpairs,gc
def trajectory(r):
 return [(x['step'],x['b']['round'],x['menu'][x['ix']],x['event'],x['ids'][2])for x in r]
def audit(w,root,plan):
 cut=root['at'];t=w['tg'][cut:];s=t[0];enc=root['enc'];goal=root['goal'];t0=s['b']['round'];alive=set(root['alive']);f=w['settled'][0];win=int(f['win'])
 assert t0==root['turn']and sig([s['b'],s['ids'],s['menu'],s['mask']])==root['public']
 assert enc==f['enc']and w['tape'][cut:cut+len(plan)]==plan
 mill=enc=='DECIMILLIPEDE_ELITE';sides=[];facing=[];line=[];threat=[];deaths=[];rise=[];revived=set()
 hp=Counter();use=Counter();total=Counter();inTurn=Counter();active=None;post=None;added=set();lost=set();kinds={};changed=set()
 last=0;nextEnergy=None;endEnergy=None;firstAttack=999999;repairs=[];positions={}
 for u,r in enumerate(t):
  q=r['b'];turn=q['round']-t0;player=True;n=r['step'];ids=r['ids'][1]
  hits=m.action(r);status=hits.get('target')
  if n<cut+len(plan):
   if 'cardUid'in hits:line.append(('card',hits['cardUid'],hits['card']))
   else:line.append(('action',hits['action']))
  if hits['action']=='EndTurn':
   if turn==1:nextEnergy=q['energy']
   if turn==0:endEnergy=q['energy']
  if hits['action'].startswith('DrinkPotion'):use[turn]+=1
  for uid,e in zip(ids,q['enemies']):
   if uid not in alive and e['hp']>0:added.add(uid)
   if uid in kinds and e['kind']!=kinds[uid]:changed.add(uid)
   kinds[uid]=e['kind']
   if uid in positions and positions[uid]<=0 and e['hp']>0:revived.add(uid)
   positions[uid]=e['hp']
  if r['ids'][2]!=-1:
   after=t[u+1]['ids'][2]if u+1<len(t)else -1
   sides.append([n,turn,r['ids'][2],after,status,r['post']['n']['id'],r['post']['n']['used']])
  for what,z,life,before,facingNow,lifeBoard,ai in r['effects']:
   living=dict(lifeBoard)
   if what==1:
    player=False;active=z
    if turn==1:firstAttack=min(firstAttack,n)
    threat.append([n,turn,z,ai,facingNow,life,None,0])
   elif what==2:
    if active==z:threat[-1][6]=max(0,life)
    active=None
    if ai=='REATTACH' and living.get(z,0)>0:
     rise.append([n,turn,z,living[z]]);revived.add(z)
   elif what in (3,4):
    loss=max(0,max(0,before)-max(0,life));hp[turn]+=loss
    if active!=None:threat[-1][-1]+=loss
   elif what==5 and z in kinds:
    deaths.append(dict(step=n,turn=turn,uid=z,other=lifeBoard,player=player,phase=q['phase'],action=hits['action'],before=before,ai=ai,
     energyBefore=q['energy'],handBefore=[a['kind']for a in q['hand']],commit=n<cut+len(plan),
     nextMove=s['ai'] if n==cut else r['ai']))
   for k,v in living.items():
    if positions.get(k,1)<=0 and v>0:revived.add(k)
    positions[k]=v
  if turn<=1:lost.update(alive-set(ids))
  last=turn
 # One physical EndTurn may include the next draw, after the C pre-draw checkpoint.
 # Anchor the timing in the independently verified settlement, not the menu index.
 boundaries={i:q for i,q in f['cs']}
 for d in deaths:
  j=d['step'];r=w['tg'][j];q=boundaries.get(j)
  if q and d['uid']in r['ids'][1]and d['uid']not in revived:
   ix=r['ids'][1].index(d['uid'])
   if ix<len(q['enemies']) and q['enemies'][ix]['kind']==r['b']['enemies'][ix]['kind'] and q['enemies'][ix]['hp']>0:
    assert q['round']>d['turn']+t0
    d.update(commit=False,turn=q['round']-t0,postDraw=True,boundaryHP=q['enemies'][ix]['hp'])
 dead=[d for d in deaths if d['uid']in alive]
 # A temporary collapse cannot count as attrition. Use actual whole-room victory time for segments.
 permanent=[]
 if not mill:
  for d in dead:
   u=d['uid']
   if u not in changed and u not in revived and positions.get(u,0)<=0:permanent.append((d['turn'],u,d['step']))
 elif win:
  permanent=[(last,k,t[-1]['step'])for k in sorted(alive)]
 # Precommit chosen UID remains unchanged even on an early player death.
 eligible=[z for z in permanent if z[0]<=1]
 disappeared=(lost-{z['uid']for z in dead})
 if win and not dead and not mill:disappeared.update(alive)
 a=dead[0]if dead else None
 phase=None
 if mill:
  if not win:phase='failedBefore'if not a else 'failedAfter'
  elif not a:phase='missing'
  elif last==a['turn']:phase='sameTurn'
  elif not rise:phase='beforeRise'
  else:phase='afterRise'
 note=dict(hp=max(0,f['hp']),win=win,turns=last,drinks=f['potions'],gross=sum(hp.values()),loss0=hp[0],loss1=hp[1],
   nextLoss=hp[0]+hp[1],potions2=use[0]+use[1],nextEnergy=nextEnergy,endEnergy=endEnergy,first=dead[0]['uid']if dead else None,
   goal=goal,current=int(any(u==0 for u,_,_ in permanent)),any2=int(bool(eligible)),goal2=int(any(u==goal for _,u,_ in eligible)),
   beforeEnemy=int(any(r<1 or r==1 and k<firstAttack for r,_,k in permanent)),knock0=int(bool(a and a['turn']==0)),
   early=int(any(d['uid']==goal and d['commit']for d in dead)),eventual=int(any(d['uid']==goal for d in dead)),
   summon=sorted(added),exit=sorted(disappeared),phaseChange=sorted(changed),recovered=sorted(revived),
   firstKnock=None if not a else [a['step'],a['turn']],firstPermanent=permanent[0]if permanent else None,
   order=[z['uid']for z in dead],line=line,phase=phase,revivals=len(rise),segmentHp=[v[-1]for v in rise],enemyLoss=sum(x[-1]for x in threat),
   beforeRise=int(bool(phase in ('sameTurn','beforeRise'))),rotations=sum(a!=b and b>=0 for n,r,a,b,*_ in sides),firstLoss=sum(x[-1]for x in threat if not x[1]),
   goalDamage=sum(x[-1]for x in threat if x[2]==goal),facing=sides,moves=threat,deaths=deaths,rise=rise)
 return note
def verify(job):
 gc.disable()
 p,(n,x,prior,lanes,domain)=job
 g=read(p/'index'/f'{n}.gz')
 z=[];expected=tgpairs.nominate(x,domain)
 assert len(g)==len(lanes)*len(expected)
 starts={}
 for k,(number,l,r,status,ref)in enumerate(g):
  assert number==n and lanes[k//len(expected)]==l and r==k%len(expected)
  row=read(resolve(ref,p));a=row['record'];cfg=row['cfg'];plan,roles=expected[r]
  assert row['plan']==plan and row['roles']==roles and row['root']==n and row['lane']==l
  assert cfg['tx_force']==prior+plan and a['seed']==x['seed']and cfg.get('tx_key')==(tgpairs.salt(x,domain,l)if l>=0 else None)
  assert row['j']==x['j']and row['i']==x['i']and status==a['status']
  y=tgread.row(x['i'],x['j'],'P',row)
  result=dict(n=n,lane=l,r=r,roles=roles,key=cfg.get('tx_key'),status=status,raw=ref,ok=y['ok'],plan=plan,seed=x['seed'],enc=x['enc'])
  if y['ok']:
   w=a['world'];t=w['tg'];cut=x['at']
   assert w['tape'][:cut+len(plan)]==prior+plan and not any(m.cut(q)for q in t[cut:cut+len(plan)-1])
   assert all(q['step']>=cut+len(plan)for q in w['search_log'])
   pre=sig([v['b']for v in t[:cut+1]]);assert starts.setdefault('p',pre)==pre
   eff=audit(w,x,plan)
   assert y['hp']==eff['hp'] and y['drinks']==eff['drinks']
   result.update(eff,proof=y['proof'],submitted=y.get('submitted',0),cpu=y['cpu'],suffix=y['tape'])
   for role in roles:
    if role in ('P','lead','replacement'):continue
    h=x['proposed'][role]
    if h['end']=='win':assert eff['win'] and y['hp']==h['hp']
    if role=='kill':assert eff['early']
    if role=='wait':assert not eff['early'],(n,l,eff['firstKnock'],eff['deaths'][:1])
  z.append(result)
 return z
def run(tag,workers='5'):
 p=Q/'paired'/tag;g=read(p/'cases.gz');res=[]
 with ProcessPoolExecutor(int(workers))as pool:
  for n,items in enumerate(pool.map(verify,[(p,x)for x in g]),1):
   res.extend(items)
   if n%16==0:check();progress('local proof reader',tag=tag,n=n,total=len(g))
 assert len(res)==len(read(p/'results.gz'))
 put(Q/'read'/f'local-{tag}.gz',res)
 print(tag,len(res),Counter(q['status']for q in res),sum(q.get('submitted',0)for q in res))
