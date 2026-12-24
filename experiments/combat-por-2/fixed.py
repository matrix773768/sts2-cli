"""Replay original PHYSICAL prefixes. No new policy decision can dodge the tested step."""
from pobase import *
from prior import donor,WIDE
import polab,poentry
def oldrow(item):
 x=read(resolve(item['new'],Q/'prior/b/fault'))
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
 items=read(Q/'prior/b/fault/done.json')
 path=Q/'fixed'/label
 polab.prepare(path,build,items)
 with ProcessPoolExecutor(1,initializer=polab.boot,initargs=(path,))as pool:
  out=[]
  for v in pool.map(oldrow,items):
   out.append(v);print(v['s'],v['trigger'],v['seen'][-1][0])
 put(path/'fixed.json',out)
