"""Only the development and locked Width arm can exceed 384. No change to caps inside D2."""
from pobase import *
import poidentity
old=poidentity.check
def check(w,c):
 cap=c.get('cap')or 96
 if cap<=384:return old(w,c)
 assert c==dict(PARENT,cap=cap)
 assert 385<=cap<=3072 and w['por']['mode']==2 and w['por']['counts'][0]==0
 assert w['por']['cap']==c.get('cap',0)
 entries={s['step']:s for s in w['ov_fights']}
 for r,z in zip(w['por']['roots'],w['search_log'],strict=True):
  i=entries[r[0][1]]
  hard=i['entry']['act']==2 and i['room']in ('Elite','Boss')
  assert ('co'in z)==hard and z['stats']['steps']<=cap
  if hard:
   assert z['co']['actor']==0 and z['co']['limit']==cap and not any(z['co']['calls'])
 return True

poidentity.check=check
