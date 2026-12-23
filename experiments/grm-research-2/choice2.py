"""Fresh-stream competitor. Inputs to the player are ordinary public queries only."""
from base2 import *
from rules2 import view,select,cold
class Policy:
 def __init__(self,name):
  self.cfg=cfg=lock(name);self.identity=fh(X/(name+'.json'))
  self.early=cfg['early'];self.late=cfg['late'];self.reset()
  assert self.early in ['gate','always','off','stable','card']and self.late in ['off','dom','wide']
  other={'gate':'stable','stable':'stable','card':'card'}.get(self.early)
  if other:self.rank=lock(other)
  if self.late=='wide':self.rare=lock('wide')
 def reset(self):self.seen=False;self.done=False
 def live(self,q):
  p,c,b=view(q);names=[v.rstrip('+')for v in c]
  if q['after']:
   if self.done:return b
   self.done=True
   if self.late=='wide':return select(self.rare,q)
   if self.late=='dom'and 'Dominate'in names:return names.index('Dominate')
   return b
  if self.early in ['card','stable']:return select(self.rank,q)
  if p['act']!=1 or self.seen or self.early=='off'or 'Tremble'not in names:return b
  if any(x['kind']=='Tremble'for x in p['deck']):return b
  self.seen=True;i=names.index('Tremble')
  return i if self.early=='always'or select(self.rank,q)==i else b
 def reference(self,q):
  d=q['decision'];p=q['public'];b=d['base'];a=self.cfg['early']
  items=[(u['id'],u['projection']['deck'][len(p['deck'])]['kind'])for u in d['candidates'] if u['id']!=3]
  if q['after']:
   assert p['floor']==16 and p['act']==1
   if not self.done:
    self.done=True
    action=self.cfg['late']
    if action=='dom':return next((i for i,k in items if k=='Dominate'),b)
    if action=='wide':return cold(self.rare,q)
  elif a in ('stable','card'):return cold(self.rank,q)
  elif a!='off'and not self.seen and p['act']==1:
   slots=[i for i,k in items if k=='Tremble']
   if slots and 'Tremble'not in {v['kind']for v in p['deck']}:
    self.seen=True
    if a=='gate'and cold(self.rank,q)!=slots[0]:return b
    return slots[0]
  return b
 def choose(self,q,k):
  assert k==self.cfg['arm']
  return dict(choice=self.live(q))
 def check(self,q,m,k):
  assert k==self.cfg['arm'] and self.reference(q)==m['choice']
