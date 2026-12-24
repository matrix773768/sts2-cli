"""Publish only outcomes, dispositions and ancestry for a lightweight independent calculation."""
from pobase import *
def main():
 protocol=read(X/'protocol.json');models=protocol['armOrder'];g=defaultdict(dict);fight=[];h={}
 for s in protocol['steps']:
  tag=s['tag']
  if tag.startswith('Donor'):continue
  f=Q/'runs'/tag/'data.gz';h[tag]=fh(f);assert h[tag]==read(Q/'review'/tag/'done.json')['link']
  rows=read(f)
  def val(q):return [int(q['win']),q['hp'],q['potions'],q['turns']] if q['ok'] else None
  if tag.startswith('Natural'):
   for a in rows:
    k=a['seed'];b=s['start']+a['id']
    assert a['arm']not in g[b]and k==g[b].setdefault('seed',k)
    g[b][a['arm']]=[a['status'],int(a['win']),a['fights']]if a['ok']else None
   continue
  slab={(r['seed'],r['arm']):r['duels']for r in rows}
  for c in rows:
   if c['arm']!='L':continue
   k=c['seed']
   for group in zip(*(slab[k,a]for a in models),strict=True):
    q=group[0]
    assert q['ok'] and all(x['id']==q['id'] and x['seed']==k for x in group)
    assert all(not x['ok']or (x['root']==q['root'] and x['position']==q['position'] and x['entry']==q['entry'])for x in group)
    fight.append([s['start']+c['id'],k,q['id'],q['act'],q['room'],q['encounter'],q['entry'],*[val(x)for x in group]])
 natural=[[i,g[i]['seed'],*[g[i][a]for a in models]]for i in range(protocol['n'])]
 obj=dict(armOrder=models,protocol=fh(X/'protocol.json'),files=h,worlds=natural,fights=fight,
  schema=dict(worlds='index,seed,each_arm:[status,clear,reached_fights] or null',fights='index,seed,id,act,room,enemy,entry_HP,each_arm:[won,final_HP,drank,turns] or null'))
 if ARC:assert obj==read(X/'paired.gz')
 else:put(X/'paired.gz',obj,level=8)
 print('review-only',now(),len(natural),len(fight),(X/'paired.gz').stat().st_size)
if __name__=='__main__':main()
