"""Extract immutable public facts. Post means a natural screen. Card means choice-time projection."""
from foundation import *
sys.path.append(str(H))
from contract import Evidence
CARD=set('affliction base_cost block card_type cost cost_modifiers damage enchantments keywords kind level replay tags target variables'.split())
BASIC='boss cap deck floor gold hp map max moves phase pos potions relics slots'.split()
PRED=set(BASIC+['act','region','ascension','boss_visible'])
PERMANENT='deck hp max gold relics potions potion_slots belt'.split()
def physical(r):
 return [i for i,k in enumerate(r['menu'])if i!=r['mask']and k.startswith('PickCardReward')]
def evidence(a):
 w=a['world'];m=w['act2_milestones']
 t=[x['step']*4+2 for x in w['od_entries']if x['act']==2]
 assert len(t)<=1
 def cleared(i):
  v=m.get('boss'+str(i))
  return 4*v['step']-1 if v else None
 return Evidence(cleared(1),next(iter(t),None),cleared(2),4*w['steps'],dict(Death='death',Boss2Clear='win',ActionLimit='unresolved')[a['status']])
def visible(changes,t):
 for j,info in reversed(changes):
  if j<=t:return j,*info
 raise AssertionError('missing initial observation')
def state(ledger,v,at,changes):
 p={k:ledger[k]for k in BASIC}
 rev,act,boss=visible(changes,at)
 assert act==v['act'] and p['boss']==v['boss']and (not p['boss']or p['boss']==boss)
 p.update(boss=boss,boss_visible=boss is not None,act=act,region=v['region']if act==1 else 'Hive',ascension=v['ascension'])
 return p
def reason(r):
 if r['opts']:return 'frozen_extended'
 keys={k for k,qty,active in r['ov_pre']['native_counters'] if active}
 if 'BookOfFiveRings'in keys:return 'five_rings'
 if 'LuckyFysh'in keys and keys.intersection(['Ectoplasm','BowlerHat','DragonFruit']):return 'fysh_listener'
 if r['ov'].get('reason')=='card_projection_unavailable':return 'special_screen_or_unverified_hook'
 return 'no_legacy_projection'
def selection(n,states,members):
 common=[i for i,(_,k,_)in enumerate(members)if k!='card']
 chosen=[i for i,(_,k,j)in enumerate(members)if k=='card' and j>=0 and states[i]]
 return sorted(random.Random(int(sig(['general24',n]),16)).sample(common,min(24,len(common)))),chosen
def build(a,y):
 w=a['world'];ev=evidence(a);changes=y['changes']
 assert all(set(c)==CARD for c in w['cards'])
 data=[];which=[];supervision=[];menus=[];active=[];fights=[];legacyGap=Counter();counts=Counter()
 def add(t,k,i,actual,s,at):
  if at>=ev.end:return
  which.append([t,k,i]);data.append(s);supervision.append(ev.supervision(at,actual=actual));active.append(actual)
 for r in w['rows']:
  t=r['step'];v=r['ov_pre'];act=v['act']
  pre=state(r['pre'],v,t,changes)
  add(t,'pre',-1,True,pre,t*4)
  counts[f"act{act}/decision"]+=1
  if pre['boss_visible']and not v['boss']:legacyGap[f'{act}/pre']+=1
  actions=physical(r)
  if actions or v['phase']=='CardReward':
   n=r['action'];skip=next((i for i in actions if 'None'in r['menu'][i]),None)
   assert len([i for i in actions if 'None'in r['menu'][i]])<=1
   info=reason(r)
   menus.append(dict(t=t,act=act,legal=actions,skip=skip,chosen=n,projection=info,boss=pre['boss']))
   counts[f"act{act}/menu"]+=1
   if n==skip:counts[f"act{act}/skip"]+=1
   if r['opts']:
    assert n in actions and len(r['opts'])==len(r['menu'])
    for i in actions:
     alt=r['opts'][i]
     assert alt['phase']=='AfterCardChoice'and not alt['moves']
     values=dict(pre,phase='AfterCardChoice',moves=[],deck=alt['deck'],gold=alt['gold'])
     add(t,'card',i,n==i,values,4*t+1)
     if pre['boss_visible']and not alt['boss']:legacyGap[f'{act}/candidate']+=1
    counts[f'act{act}/projected']+=1
    if n==skip:counts[f'act{act}/skipProjected']+=1
  post=state(r['post'],r['ov_post'],t+1,changes)
  add(t,'post',-1,True,post,4*(t+1))
  if post['boss_visible']and not r['post']['boss']:legacyGap[str(post['act'])+'/post']+=1
  if r['post']['hp']!=r['ov_post']['hp']:counts['combatLiveHP']+=1
 for i,f in enumerate(w['ov_fights']):
  z=w['settled'][i]if i<len(w['settled'])else None
  t=f['step'];entry=f['entry'];_,act,boss=visible(changes,t)
  fights.append([t,act,boss,f['floor'],f['room'],f['enc'],z['entry']if z else entry['hp'],z['hp']if z else None,z['win']if z else None])
 general,chosen=selection(a['seed'],active,which)
 assert data and general
 view=dict(schema='public-od1/v1',states=data,cards=w['cards'],maps=w['maps'])
 labels=dict(y=ev.ledger(),events=[ev.clear1,ev.reach2,ev.clear2,ev.end],index=which,supervision=supervision,common=general,selected=chosen)
 meta=dict(menus=menus,changes=changes,counts=counts,gap=legacyGap,fights=fights)
 return view,labels,meta
def make(ref,old=False):
 import od1_replay as replay
 if ref[2].endswith('.json'):return None
 before=time.process_time_ns()
 p=(V if old else U)/ref[2]
 assert fh(p)==ref[3]and p.stat().st_size==ref[4];a=read(p)
 y=replay.observe(a);view,lab,meta=build(a,y);cross=replay.cross(a)
 q=U/'parts'/('old'if old else Path(ref[2]).parts[0])/str(ref[0])
 files={}
 for k,z in [('inputs',view),('labels',lab),('index',meta)]:
  f=q.with_name(q.name+'.'+k+'.gz');put(f,z);files[k]=bind(f)
 return dict(files=files,rescore=cross,observed=sig(y),cpu=time.process_time_ns()-before)
