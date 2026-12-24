"""First divergence on an identical physical prefix only. A posteriori diagnostic."""
from pobase import *
import re
def title(board,action):
 if action.startswith('PlayCard'):return board['hand'][int(re.search(r'hand_idx: (\d+)',action)[1])]['kind']
 if action.startswith('DrinkPotion'):return '@'+board['potions'][int(re.search(r'potion_slot: (\d+)',action)[1])]
 return action.split(' ')[0]
def method(z):
 if 'chosen'in z:return 'A'
 if 'chance_override'in z:return 'B'
 if 'first_override'in z:return 'C'
 return 'fallback'+str(min(2,z['count']))
def compare(l,r,seed,i):
 a=l['world'];b=r['world']
 assert a['audit_root_public']==b['audit_root_public']
 ta=a['tape'];tb=b['tape']
 if ta==tb:return None
 k=next(k for k,(s,t)in enumerate(zip(ta,tb))if s!=t)
 def owner(w):return max((j for j,v in enumerate(w['search_log'])if v['step']<=k),default=-1)
 j=owner(a);h=owner(b);u=a['search_log'][j];v=b['search_log'][h]
 x=a['por']['public'][j];y=b['por']['public'][h]
 if v['step']==u['step']:assert x==y
 scene=x if x['step']==k else y if y['step']==k else None
 def m(t):return title(scene['board'],scene['legal'][t[k]])if scene else 'queued'
 f=a['settled'][0];g=b['settled'][0]
 return dict(seed=seed,idx=i,boss=f['enc'],key=k,same=u['step']==v['step'],d=g['hp']-f['hp'],w=int(g['win'])-int(f['win']),
    dpot=g['potions']-f['potions'],first=m(ta),second=m(tb),policy=method(u),alt=method(v),count=u['count'],other=v['count'],
    stop=u['stats']['reference_stop'],alt_stop=v['stats']['reference_stop'],power=scene['board']['energy']if scene else -1)
def process(f):
 rows=read(f);q=f.parents[1]
 if not rows[0]['cfg']['trace']:return []
 packs={t['arm']:read(q/t['artifact']['path'])['duels'] for t in rows}
 out=[];l=packs.pop('L')
 for k,z in packs.items():
  for i,(a,b)in enumerate(zip(l,z,strict=True)):
   if a['verified']and b['verified']:
    v=compare(a,b,a['seed'],i)
    if v:out.append(dict(v,arm=k))
 return out
def analyze(tag):
 files=sorted((Q/'runs'/tag/'rows').glob('*.gz'))
 with ProcessPoolExecutor(4)as pool:
  rows=[t for v in pool.map(process,files)for t in v]
 table(X/'tables'/(tag+'-first.csv'),rows)
 for k in sorted(set(x['arm']for x in rows)):
  t=[x for x in rows if x['arm']==k]
  print(k,len(t),Counter(x['policy'] for x in t))
  print('left',Counter(x['first']for x in t).most_common(10))
  print('right',Counter(x['second']for x in t).most_common(10))
  for field in ('first','second'):
   d=Counter()
   for x in t:d['potions' if x[field].startswith('@')else x[field]]-=x['d']
   print('associated losses',field,d.most_common(10))
if __name__=='__main__':analyze(sys.argv[1])
