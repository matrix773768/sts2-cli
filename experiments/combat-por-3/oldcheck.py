"""Replay original PHYSICAL prefixes. No new policy decision can dodge the tested step."""
from pobase import *
WIDE=PARENT

def donor(s):
 p=P1Q/'runs/Donor1'
 z=read(p/'rows/L'/f'{s}.json')
 return read(resolve(z['artifact'],p))['payload']

import polab,poentry
def oldrow(item):
 x=read(resolve(item['new'],PQ/'prior/b/fault'))
 d=poentry.encounter(donor(x['seed']),11)['prefix'] if item['idx'] is not None else []
 start=x['last']['step'];rows=[]
 for step,b,i,u,q,goal in x['snapshots']:
  if step<start:continue
  assert x['tape'][step]==i
  job=polab.live.nv.fight_job(x['seed'],d+x['tape'][:step],dict(floor=0,enc=x['room'],boss=0,room="Elite"))
  del job['floor']
  job.update(act=2,por=dict(WIDE,classify=i),open=True,search=True,profile1=True,measure_prefix=False)
  polab.pc={}
  a=polab.ww.lab.bridge.run(job,None,None,Counter())[0]
  assert a['world']==x['seed']and a['binding2']==u and a['board2']==b
  rows.append([step,i,u,a['step2'],sig(b)])
  if a['step2'] in ('mechanism_rng','unknown_draw'):break
  assert a['step2']=='deterministic',rows[-1]
 assert rows and rows[-1][3]=='mechanism_rng',rows
 return dict(s=x['seed'],record=item['new'],old=item['old'],trigger=rows[-1][2]['card'],seen=rows,before=start,last=x['step'])
def run(label,build):
 items=read(PQ/'prior/b/fault/done.json')
 path=Q/'fixed'/label
 polab.prepare(path,build,items)
 with ProcessPoolExecutor(1,initializer=polab.boot,initargs=(path,))as pool:
  out=[]
  for v in pool.map(oldrow,items):
   out.append(v);print(v['s'],v['trigger'],v['seen'][-1][0])
 assert out==read(PD/'trigger.json')
 put(path/'fixed.json',out)
 check()
 with ProcessPoolExecutor(1,initializer=polab.boot,initargs=(path,))as pool:
  z=list(pool.map(parity,[(0,0),(1,12),(20,4),(8,0),(65,13)]))
 put(path/'cold.json',z)
 print('cold',z)
def donor2(i):
 k=read(PQ/'runs/AD/rows'/f'{i}.gz')[0]['arm']
 return prev('AD',i,k,0)
def parity(v):
 import pocold,poread
 i,j=v
 a=prev('AF',i,'Safe',j)
 b=poentry.encounter(donor2(i),j)
 other=poentry.battle(b,PARENT)
 for d in [other,a]:poread.one(d,PARENT,len(b['prefix']),True)
 d1=pocold.core(other);d2=pocold.core(a)
 assert d1==d2,pocold.field_diff(d1,d2)
 put(polab.base/f'replay{i}.gz',polab.encode(other))
 return [i,j,sig(d1),len(d1)]
