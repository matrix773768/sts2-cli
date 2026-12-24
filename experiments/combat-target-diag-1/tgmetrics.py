"""Independent Python adapter of the v4 reference. Handles a legal set per selected instance."""
from pobase import *
import re
sys.path.append(str(X/'handoff'))
from focus_reference import classify
ORD=set('StrikeIronclad TwinStrike PerfectedStrike Anger IronWave Spite Unrelenting Hemokinesis Bludgeon BodySlam GiantRock Rampage SetupStrikeCard PommelStrike SwiftStrike MindBlast AshenStrike UltimateStrike Slice Shiv DingyDagger'.split())
ACTION=re.compile(r'(PlayCard|DrinkPotion) \{ (?:hand_idx|potion_slot): (\d+), target: (?:Some\((\d+)\)|None) \}')
def action(r,j=None):
 if j is None:j=r['ix']
 z=r['menu'][j]
 m=ACTION.fullmatch(z)
 if not m:return dict(kind='other',action=z)
 typ,h,t=m.groups();h=int(h);b=r['b']
 p=typ=='DrinkPotion'
 c=b['hand'][h]if not p else None
 u=b['potions'][h]if p and h<len(b['potions'])else 'potion'if p else c['kind']
 cid='belt'+str(h) if p else r['ids'][0][h]
 item=dict(kind='special'if t else 'other',card=u,cardUid=cid,action=z)
 if t is None:return item
 target=str(r['ids'][1][int(t)])
 ls=[]
 for n,y in enumerate(r['menu']):
  k=ACTION.fullmatch(y)
  if n!=r['mask'] and k and k[1]==typ and int(k[2])==h and k[3] is not None:
   ls.append(str(r['ids'][1][int(k[3])]))
 assert target in ls and len(ls)==len(set(ls))
 item.update(target=target,legal=ls,slot=int(t),context=bool(b['enemies'][int(t)]['powers']or b['powers']),attack=not p and c['card_type']=='Attack')
 if item['attack']and u in ORD:item['kind']='ordinary'
 return item
def ev(a,wide=False):
 if wide and a.get('attack'):return dict(a,kind='ordinary')
 return a
def cut(r):
 return r['event']in ('unknown_draw','mechanism_rng','C')
def series(rows,wide=False,phase=False):
 events=[];last=None
 for r in rows:
  b=r['b']
  if last and (b['round']!=last['b']['round']or phase and ([e['kind']for e in b['enemies']]!=[e['kind']for e in last['b']['enemies']]or r['ids'][1]!=last['ids'][1])):events.append(dict(kind='turn'))
  events.append(ev(action(r),wide))
  if cut(r):events.append(dict(kind='reveal'))
  last=r
 return classify(events)
def auditsteps(w,cfg):
 rows=w['tg']
 assert len(rows)==len(w['tape']) and rows
 assert [r['ix']for r in rows]==w['tape']
 for wide in [False,True]:
  key='w'if wide else 'n';prev=None;seg=[];forced=0
  for j,r in enumerate(rows):
   assert j==r['step'] and r['mask']!=r['ix']
   if not prev or cut(prev) or r['b']['round']!=prev['b']['round']:seg=[]
   d=classify(seg)
   def checkstate(m,proof):
    assert proof['changes']==m['used'] and proof['forced']==m['forced']
    assert (None if not proof['log']else int(proof['log'][-1]['current']))==m['id']
   checkstate(r['prior'][key],d)
   seg.append(ev(action(r),wide));z=classify(seg);checkstate(r['post'][key],z)
   if cfg.get('changes')!=None and wide==bool(cfg.get('wide')):assert z['changes']<=cfg['changes']
   nxt=r['queue']
   assert nxt==w['tape'][j+1:j+1+len(nxt)] and not (nxt and cut(r))
   prev=r
 return True
def decision(w,t):
 j=t['step'];ix=t.get('chance_override',t.get('chosen'))
 if ix is None:path=[w['tape'][j]]
 else:
  ix=t.get('ending_recovery',{}).get('executed',ix);path=t['options'][ix]['actions']
 return dict(start=j,actor=t['actor'],n=t['count'],selected=ix,commit=path,lead=w['tape'][j],quote=t.get('por_decision',t.get('first_override')),over=t.get('chance_override'),co=t.get('co',{}).get('local'))
def delta(x,y,u,v):
 a,b=x['world'],y['world']
 def plans(w):
  leaders={}
  for t in w['search_log']:
   h=decision(w,t)
   for k in range(len(h['commit'])):leaders[t['step']+k]=h
  return leaders
 left,right=plans(a),plans(b)
 first=None;edge=None
 for j,(p,q)in enumerate(zip(u,v)):
  assert p['b']==q['b']and p['menu']==q['menu']and p['ids']==q['ids']
  if first is None and (left[j]['commit']!=right[j]['commit']or left[j]['start']!=right[j]['start']):first=j
  if p['ix']!=q['ix']:
   aa=action(p);bb=action(q)
   kind='target only'if 'target'in aa and 'target'in bb and aa['cardUid']==bb['cardUid']else 'different action'
   edge=dict(step=j,kind=kind,left=aa,right=bb,planA=left[j],planB=right[j],board=sig([p['b'],p['menu']]),
    reveal=p['event']in ('unknown_draw','mechanism_rng')or q['event']in ('unknown_draw','mechanism_rng'),
    reopened=left[j]['start']==j or right[j]['start']==j)
   break
 assert edge
 return dict(commit=first,**edge)
def code(v):
 if 'chance_override'in v:return 'B'
 if 'first_override'in v:return 'C'
 if 'por_decision'in v:return 'contest'if 'por_replaced'in v else 'free'
 if 'chosen'in v:return 'queue'
 return 'fallback'
