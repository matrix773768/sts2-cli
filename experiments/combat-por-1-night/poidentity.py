"""Research adaptation of OuterRoute.session.run_full for nonstandard open dose and no Actor.
All actual, public, trigger and independent proof calls use the frozen originals.
"""
from pobase import *
def hard(c,tag):
 assert c['mode']==2
 # RL and ALL share exactly the same H edges and F near-maximum selection.
 # RL dispatch omits the trained Actor parameter entirely from the native request.
 return ('RL',c.get('cap')or 96,tag)
def check(w,c):
 cap=c.get('cap')or 96
 assert 1<=cap<=384 and w['por']['mode']==2 and w['por']['counts'][0]==0
 assert w['por']['cap']==c.get('cap',0)
 entries={s['step']:s for s in w['ov_fights']}
 for r,z in zip(w['por']['roots'],w['search_log'],strict=True):
  i=entries[r[0][1]]
  hard=i['entry']['act']==2 and i['room']in ('Elite','Boss')
  assert ('co'in z)==hard and z['stats']['steps']<=cap
  if hard:
   assert z['co']['actor']==0 and z['co']['limit']==cap and not any(z['co']['calls'])
 return True
def research(live,seed,c):
 import prefix8
 n=live.nv.LAB
 live.paired.select(live.W)
 n.co=hard(c,live.TAG)
 n.extract={};n.od_inputs=[];n.od_cost=0
 from OuterRoute import session as api
 n.arm=api.ARM
 start=live.arena.cpu()
 a=n.evaluation_world(seed,'Adapt')
 assert a['verified']and a['verification']=='FULL',(seed,a['status'],a.get('error'))
 a.update(lanes=dict(n.calls),network=n.ids[live.W],policy_ns=n.policy_ns,od_ns=n.od_cost)
 assert live.service1.valid(a,live.W)
 w=a['world'];reader=live.paired.TRACE
 if a['status']=='ActionLimit':
  reader.p.stdin.write(orjson.dumps(dict(seed=seed,tape=w['tape']))+b'\n')
  reader.p.stdin.flush();prefix8.check(w,orjson.loads(reader.p.stdout.readline()))
 elif a['status']in ('Death','Boss2Clear'):
  live.rp_collect.same(w,reader.run(seed,w['tape']))
 else:raise RuntimeError((seed,a['status']))
 check(w,c)
 a.update(inputs=n.od_inputs,cpu=live.arena.cpu()-start,
     research_policy=dict(family='COMBAT-POR-1',config=c,head=live.TAG,actor=None,hard='RL',value=live.W))
 return a
