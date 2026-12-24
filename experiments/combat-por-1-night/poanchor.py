"""Estimate one local allocation price, from *reached* post-enemy endpoints only.
This is an association used to allocate native expansions. Never a dominance certificate.
"""
from pobase import *
def estimate(ends,values):
 # Prior: half an HP for one damage. Match resource inventory and public stage.
 # Fit differences, giving more weight to pairs without changed powers or known draw order.
 rows=[]
 for b,v in zip(ends,values,strict=True):
  assert not b.get('terminal')and b['phase']=='PlayerTurnStart' and math.isfinite(v)
  identity=(b['potions'],b['potion_slots'],b['max_hp'],b['round'],[e['kind']for e in b['enemies']if e['hp']>0])
  context=(b['powers'],b['top'],b['bottom'],[e['powers']for e in b['enemies']])
  rows.append((identity,context,b['hp'],-sum(max(0,e['hp'])for e in b['enemies']),v))
 xx=64.;xy=32.;valid=0;close=0
 for i,(key,s,h,d,u)in enumerate(rows):
  for k,t,j,e,v in rows[:i]:
   dx=d-e
   if k!=key or not dx:continue
   w=1. if s==t else .20
   dy=max(-18.,min(18.,u-v-(h-j)))
   xx+=w*dx**2;xy+=w*dx*dy
   valid+=1;close+=int(s==t)
 price=max(2,min(20,int(round(12*xy/xx))))
 return dict(price=price,matches=valid,close=close,xx=xx,xy=xy)
class Feedback:
 def __init__(self,live):
  self.live=live;self.records=[]
 def wrap(self,score,extra,clocks):
  def quote(q):
   if 'por_anchor'not in q:return extra(q)
   rows=q['por_anchor'];assert 3<=len(rows)<=12
   lane=('B40'if q['act']==1 else self.live.W)if q['room']in ('Elite','Boss')else'JB'
   t=clock();_,values=self.live.nv.LAB.lanes[lane].score(dict(c_menu=rows,deck=q['deck']))
   regression=estimate([x['end']for x in rows],values)
   if q.get('version')==4:
    gap=max(values)-min(values)
    weights=[round(85*max(0.,min(1.,(v-max(values)+min(gap/2,4.))/4.)))for v in values]
    regression['extra']=weights
   self.records.append(dict(step=q['step'],tick=q['transitions'],lane=lane,cost=clock()-t,
     indices=q['ids'],paths=[x['actions']for x in rows],values=values,**regression))
   return dict(price=regression['price'],extra=weights)if q.get('version')==4 else regression['price']
  return score,quote,clocks
