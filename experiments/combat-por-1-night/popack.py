"""One C batch per natural B/C quote request, independent of actor bypass.
Only normalize() calls for FirstC rows are coalesced. Each row keeps its own board and key.
"""
from pobase import *
class Batches:
 def __init__(self,live,cfg):
  self.live=live;self.cfg=cfg;self.stats=Counter()
 @contextlib.contextmanager
 def pack(self,name,raw,keep):
  lane=self.live.nv.LAB.lanes[name];call=lane.score
  boards=[r['chance_endpoint']['board']for r in raw if r['status']=='FirstC']
  if len(boards)<2:yield;return
  seen=0;out=None;deck=None
  def serve(q):
   nonlocal seen,out,keep,deck
   if keep:
    keep=False
    return call(q)
   assert len(q['c_menu'])==1 and q['c_menu'][0]['end']==boards[seen]
   if out is None:
    deck=q['deck'];t=clock()
    _,out=call(dict(c_menu=[dict(end=b)for b in boards],deck=deck))
    assert len(out)==len(boards)
    self.stats['batch_seconds']+=clock()-t;self.stats['batches']+=1;self.stats['items']+=len(out)
   assert q['deck']==deck
   v=out[seen];seen+=1
   if self.cfg.get('compare'):
    old=call(q)
    self.stats['disagree']+=int(old[1][0]!=v)
    self.stats['maxDelta']=max(self.stats['maxDelta'],abs(old[1][0]-v))
    return old
   return 0,[v]
  try:
   lane.score=serve;yield
   assert seen==len(boards)
  finally:lane.score=call
 def wrap(self,score,extra,clocks):
  def menu(q):
   if q.get('chance_samples'):
    name=('B40' if q['act']==1 else self.live.W)if q['room']in ('Elite','Boss')else 'JB'
    with self.pack(name,q['chance_samples'],True):return score(q)
   return score(q)
  def more(q):
   if 'first_quotes'in q:
    rows=[r for m in q['first_quotes']for r in m['rows']]
    with self.pack('JB',rows,False):return extra(q)
   return extra(q)
  return menu,more,clocks
def monitor(live):
 d=Counter()
 for name,lane in live.nv.LAB.lanes.items():
  def hook(_,inputs,output,name=name):
   d[name+'/calls']+=1;d[name+'/batch']+=len(inputs[0])
  lane.sc.model.head[-1].register_forward_hook(hook)
 return d
