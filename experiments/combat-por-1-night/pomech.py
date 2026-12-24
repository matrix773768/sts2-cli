"""Affected developmental mechanism strata. Post-outcome analysis, never a policy input."""
from pobase import *
import re
NAMES=['SLUMBERING_BEETLE_NORMAL','THE_KIN_BOSS','OVICOPTER_NORMAL','EXOSKELETONS_NORMAL','BOWLBUGS_WEAK','SLIMES_NORMAL']
def identify(b,name):
 if b.get('terminal'):return False
 enemies=[e for e in b['enemies']if e['hp']>0]
 def seek(kind):return [e for e in enemies if kind in e['kind']]
 if name==NAMES[0]:return any(e['intent']=='Sleep' for e in seek('SlumberingBeetle'))
 if name==NAMES[1]:return sum(e['hp']for e in seek('KinFollower'))
 if name==NAMES[2]:return sum(e['hp']for e in seek('Ovicopter'))
 if name==NAMES[3]:return sum(e['hp']for e in seek('Exoskeleton'))
 if name==NAMES[4]:return any(e['intent']=='Stun' for e in seek('BowlbugRock'))
 return len(enemies)
def state(a,b,idx):
 w=a['world'];f=w['settled'][0];z=w['search_log'];name=f['enc'];before=w['audit_root_public']['board']
 tick=2 if name==NAMES[2]else 1
 ends=[e[1]for e in f['cs']]
 first=[q for q in z if q['turn']==tick]
 offers=[(o.get('end'),u) for q in first if 'scores'in q for o,u in zip(q['options'],q['scores'],strict=True) if not o['end']['terminal']]
 a1,a2=[identify(ends[k],name)if k<len(ends)else None for k in range(2)]
 s=f['cs'][0][0]+1 if ends else len(w['tape'])
 t=f['cs'][1][0]+1 if len(ends)>1 else len(w['tape'])
 def moves(x):
  return ''.join('@' if 'DrinkPotion'in m else '|'if m=='EndTurn'else m[-4]if 'target: Some'in m else '.'for j,k,m in x)
 path=moves(f['actions'])
 return dict(seed=a['seed'],idx=idx,step=a['offset'],arm=b,enc=name,entry=f['entry'],hp=f['hp'],won=int(f['win']),used=f['potions'],
   turns=len(ends),cs1=ends[0]['hp']if ends else None,cs2=ends[1]['hp']if len(ends)>1 else None,public=sig(w['audit_root_public']),
   metric1=None if a1 is None else int(a1),metric2=None if a2 is None else int(a2),path1=path[:s],path2=path[s:t],
   visible=nAlive(before),proposals=len(offers),best=max([h for e,h in offers],default=None),
   sleepBest=max([h for e,h in offers if name==NAMES[0]and identify(e,name)],default=None),
   wakeBest=max([h for e,h in offers if name==NAMES[0]and not identify(e,name)],default=None))
def nAlive(b):return sum(e['hp']>0 for e in b['enemies'])
def extract(work):
 d=read(Q/work)
 return [state(e,d['arm'],j)for j,e in zip(d['timing']['cases'],d['duels'],strict=True)
    if e['verified']and e['world']['settled'][0]['enc']in NAMES]
def one(tag):
 p=Q/'runs'/tag;g=read(p/'data.gz')
 jobs=[(p/u['artifact']['path']).relative_to(Q)for u in g if any(v.get('encounter')in NAMES for v in u.get('duels',[]))]
 data=[]
 with ProcessPoolExecutor(5)as pool:
  for i in range(0,len(jobs),80):
   check(1e9,420);chunk=jobs[i:i+80]
   data.extend(v for a in pool.map(extract,chunk)for v in a)
   progress('mechanism',tag=tag,n=i+len(chunk),total=len(jobs))
 table(X/'tables'/('mechanism-'+tag+'.csv'),data)
 put(Q/'mechanism'/(tag+'.gz'),data)
 print('cases',tag,len(data))
def run(*tags):
 for tag in tags:one(tag)
