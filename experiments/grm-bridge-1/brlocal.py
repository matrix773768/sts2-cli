"""Research-only local programmes. Matched native seeds, no action from this code enters the player."""
from brbase import *
from brphysical import root,specs
from brpanel import helper
import re
def token(c):return sig([c['kind'],c['level'],c['enchantments']])
def hand(s):return [token(c)for c in s['board']['hand']]
def eligible(s,card):
 if not s['board']or hand(s).count(card)!=1:return None
 idx=hand(s).index(card)
 return next((i for i,a in enumerate(s['legal'])if f'PlayCard {{ hand_idx: {idx},'in a and s['mask']!=i),None)
def close_frame(x):
 b=x['board']
 return x['legal'].index('EndTurn')if b and 'EndTurn'in x['legal']else None
def stats(x,y):
 def hp(bb):return sum(max(0,e['hp'])for e in bb['enemies'])
 if not y['board']:return None
 p=x['board'];v=y['board']
 return [hp(p)-hp(v),v['block']-p['block'],v['energy']-p['energy'],v['hp']-p['hp']]
def exp(call,q,x,order):
 path=[];y=x
 for card in order:
  k=eligible(y,card)
  if k is None:return None
  path.append(k)
  frames=call(dict(combat=q,actions=path))
  if isinstance(frames,dict):return None
  y=frames[-1]
  if not y['board']or y['board']['turn']!=1:return None
 v=stats(x,y);k=close_frame(y)
 if k is None:return None
 w=call(dict(combat=q,actions=[*path,k]))
 if isinstance(w,dict):return None
 assert w[-2]['legal'][k]=='EndTurn'and w[0]==x
 return dict(actions=path+[k],beforeEnd=v,afterEnd=sig(w[-1]),post=w[-1]['board']['phase']if w[-1]['board']else 'settled')
def run(k,n):
 call=helper()
 rows=[];anchors=[];test=[];failed=Counter();allcases=[]
 for i in range(n):
  task=read(root(k,i,'tasks'));z=read(root(k,i));assert z['plan']==fh(root(k,i,'tasks'))
  for (g,j,q,state,names),fight in zip(specs(task),z['rows'],strict=True):
   a=int(names[0])
   if a==3:continue
   assert sig(q)==fight['req']
   h=call(dict(combat=q,actions=[]))[0]
   assert sig(h['board'])==fight['board']
   d=state['deck'];c=d[-1];u=token(c)
   distinct=Counter(map(token,d))
   row=dict(menu=i,index=a,key=j,act=state['act'],size=len(d),candidate=c['kind'],duplicate=distinct[u]>1)
   if row['duplicate']:failed['ambiguous instance']+=1;continue
   opp=[b for b in d[:-1]if distinct[token(b)]==1]
   rng('random-neighbour',k,i,a).shuffle(opp)
   for b in opp[:4]:
    v=token(b);co=u in hand(h)and v in hand(h)
    data=dict(row,other=b['kind'],available=u in hand(h),both=co,legal=eligible(h,u)is not None,legalBoth=all(eligible(h,cc)is not None for cc in [u,v]),abstractUniform=20/(len(d)*(len(d)-1)),costConflict=None,paired=False)
    if co:
     y=h['board'];price=[y['hand'][hand(h).index(cc)]['cost']for cc in (u,v)]
     data['costConflict']=int(sum(price)>y['energy'])if min(price)>=0 else None
     r=[exp(call,q,h,keys)for keys in [[],[u],[v],[u,v],[v,u]]]
     if all(r[:3])and any(r[3:]):
      best=next(x for x in r[3:]if x)
      mix=np.array(best['beforeEnd'])-np.array(r[1]['beforeEnd'])-np.array(r[2]['beforeEnd'])+np.array(r[0]['beforeEnd'])
      data.update(paired=True,damage=int(mix[0]),block=int(mix[1]),energy=int(mix[2]),hp=int(mix[3]),trade=bool(min(mix)<0))
     allcases.append(dict(id=[i,j,a],other=v,root=fight['board'],paths=r))
    rows.append(data)
   if len(test)<8:
    # Verify a legal one-step resource projection against the native actual turn action.
    for card in h['board']['hand']:
     v=token(card);idx=eligible(h,v)
     if idx is None or card['cost']<0 or card['card_type']!='Attack' or card['kind']!='StrikeIronclad':continue
     result=exp(call,q,h,[v])
     if not result:continue
     test.append(dict(id=[i,j,a],path=result,expected=-card['cost'],observed=result['beforeEnd'][2]))
     break
   if len(anchors)<6:
    pos=[i for i,s in enumerate(fight['tape'][:22])if s is not None]
    use=fight['tape'][:min(len(pos),10)]
    states=call(dict(combat=q,actions=use))
    if not isinstance(states,list):continue
    for b,id0 in enumerate(use):
     if states[b]['legal'][id0]=='EndTurn':
      anchors.append(dict(menu=i,key=j,pick=a,query=q,actions=use[:b+1],states=states[:b+2],full=fight['boundary']))
      break
 assert any(a['expected']==a['observed']for a in test)and len(anchors)>0
 put(U/f'local/{k}.gz',dict(anchors=anchors,cases=allcases,resource=test))
 tab('local-'+k,rows)
 z=dict(records=len(rows),fullMenus=n,exclusions=failed,co=sum(x['both']for x in rows),paired=sum(x['paired']for x in rows),opportunity=float(np.mean([x['abstractUniform']for x in rows])),conflicts=sum(x['costConflict']==1 for x in rows),displacement=sum(x.get('trade',False)for x in rows),resource=test)
 put(X/f'local-{k}.json',z)
 print(len(rows),len(anchors),len(allcases),z['paired'],z['conflicts'],now())
if __name__=='__main__':
 with job():run(sys.argv[1],int(sys.argv[2]))
