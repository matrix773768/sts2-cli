"""Public stateless reward choices. Only invoked inside od_models.qualify=='candidate'."""
from base2 import *
def view(q):
 p=q['public'];opts=q['decision']['candidates']
 assert [o['id']for o in opts]==[0,1,2,3]
 names=[c['kind']+'+'*c['level']for c in [o['projection']['deck'][-1]for o in opts[:3]]]
 return p,names,q['decision']['base']
def select(cfg,q):
 p,c,b=view(q)
 if p['act']not in cfg['acts']:return b
 if cfg['rule']=='none':return 3
 if cfg['rule']=='fixed':
  d=cfg['prefs'][str(p['act'])]
  s=[d.get(x,d.get(x.rstrip('+'),0))for x in c]+[0]
  return s.index(max(s)) if max(s)>0 else 3
 from extra2 import online
 return online(cfg,q)
def cold(cfg,q):
 p=q['public'];b=q['decision']['base']
 if p['act']not in cfg['acts']:return b
 if cfg['rule']=='none':return 3
 if cfg['rule']=='fixed':
  table=cfg['prefs'][str(p['act'])];z=[]
  for o in q['decision']['candidates'][:-1]:
   c=o['projection']['deck'][-1];k=c['kind'];z.append(table.get(k+'+'*c['level'],table.get(k,0)))
  return max([3,0,1,2],key=lambda j:(z+[0])[j])
 from extra2 import cross
 return cross(cfg,q)
class Player:
 def __init__(self,name):
  self.cfg=lock(name);self.identity=fh(X/(name+'.json'))
 def choose(self,q,k):
  assert k==self.cfg['arm'];return dict(choice=select(self.cfg,q))
 def check(self,q,m,k):
  assert k==self.cfg['arm'] and cold(self.cfg,q)==m['choice']
