"""Controlled development falsifications only. No input for any search arm."""
from bind3 import *
from restore import stages
import copy
def reject(f):
 try:f()
 except (AssertionError,ValueError):return 1
 raise AssertionError('accepted a fabricated record')
def identical(a,b):
 assert a==b
def test():
 p=Q/'test/pairs';x=Counter()
 for i in range(8):
  d=unpack(p/f'{i}-P.br');q=unpack(p/f'{i}-P-fight.br');s=draw(d)
  link(d,s[0],q);same(d,q,s,True)
  g=q['world']['por']['public'][0]
  old=copy.deepcopy(g);g['board']['hp']+=1
  x['forgedBoard']+=reject(lambda:same(d,q,s,True));g.update(copy.deepcopy(old))
  if len(g['legal'])>1:
   g['legal'].reverse()
   if g['legal']!=old['legal']:x['permutedBindings']+=reject(lambda:same(d,q,s,True))
   g.update(copy.deepcopy(old))
  t=q['world']['search_log'][0];u=t['options']
  if len(u)>=2:
   u.reverse();x['reorderedCandidates']+=reject(lambda:same(d,q,s,True));u.reverse()
  if u:
   z=u[0]['end'];z['hp']+=1
   x['forgedCOrEnd']+=reject(lambda:same(d,q,s,True));z['hp']-=1
  f=q['proof']['settlement'];f['actions'][0]+='?'
  x['badNativeBinding']+=reject(lambda:link(d,s[0],q))
  f['actions'][0]=f['actions'][0][:-1]
  link(d,s[0],q);same(d,q,s,True)
 for path in (Q/'test/a2').glob('*-A*.br'):
  a=unpack(path);stages(a)
  for j,g in enumerate(a['world']['por']['light']['routes']):
   if g['labels']:
    g['labels'][0][2][0]+=1
    x['forgedPath']+=reject(lambda:checkall(a,config(path.stem.split('-')[-1],True),True))
    break
 for k in ('forgedBoard','permutedBindings','reorderedCandidates','forgedCOrEnd','forgedPath','badNativeBinding'):assert x[k]
 return x
