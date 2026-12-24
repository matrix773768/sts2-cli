"""Prospective user change to the M panel. No changes to the locked strategy, criteria or random streams."""
from pobase import *
import deepwork
def amendment():
 original=read(Q/'protocol.json')
 assert fh(Q/'protocol.json')==fh(X/'protocol.json')=='4a01cd907595e73d10d3d5719a4ac81e0368a4102934c53c08ed7f9819dc733c'
 p=Q/'runs/supplyroot';dev=read(p/'start.json')['desc']
 assert not (p/'done.json').exists() and sorted(t.name for t in (Q/'runs').iterdir())==['supplyroot']
 roles=read(Q/'roster.gz')['worlds'];ids=sorted(int(t.stem)for t in (p/'index').glob('*.gz'))
 assert ids==list(range(len(ids))) and len(ids)>=384 and not list(p.rglob('*.partial'))
 hashes=[];size=0
 for i in ids:
  f=p/'index'/f'{i}.gz';x=read(f)
  if i<384:
   assert x['seed']==roles['root'][i]['seed']and x['donor']=='P'
   for arm in x['arms'].values():resolve(arm['artifact'],p);size+=arm['artifact']['size']
  hashes.append(fh(f))
 tier=original['tiers']['M'];assert [tier[k]for k in ('N','K','F')]==[384,8,384]
 t=dict(user='从现在算，改 M 档。384 个同根 × 8 条件，384 个整战入口。暂不做自然确认。',when='2026-12-24T19:44:26+08:00',
   due='2026-12-24T21:44:26+08:00',at=now(),prior=fh(Q/'protocol.json'),reason='time only, before any independent arm contrast',
   panel='prefix, by original position, no new ticket, no substitution',
   preserved=len(ids),heldOut=len(ids)-384,supplyDigest=sig(hashes),first384=sig(hashes[:384]),
   freeze=fh(HERE/'deepaudit.py'),disk=safe(tier['incrementalPeak']))
 change=dict(original,amendment=t,chosen='M',K_eval=8,N=dict(root=384,fight=384),
             reserve={k:int(tier['incrementalPeak']) for k in original['reserve']})
 h=put(X/'effective.json',change);assert put(Q/'effective.json',change)==h
 put(X/'amendment.json',dict(t,effective=h))
 put(p/'done.json',dict(at=now(),total=384,physical=len(ids),retained=len(ids)-384,size=size,partial=False,scope=h))
 print(t,h)
def run(label,*extra):
 if label=='amend':return amendment()
 new=read(Q/'effective.json')
 assert fh(Q/'effective.json')==fh(X/'effective.json')==read(X/'amendment.json')['effective']
 assert new['amendment']['freeze']==fh(HERE/'deepaudit.py') and new['amendment']['prior']==fh(Q/'protocol.json')
 prior=deepwork.start
 def switch(tag):
  prior(tag)
  assert deepwork.spec['arms']==new['arms'] and new['N']=={'root':384,'fight':384}
  deepwork.spec=new
 deepwork.start=switch
 assert label in new['sequence'][1:]
 deepwork.run(label)
