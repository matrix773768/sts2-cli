"""Post-hoc diagnosis of capped tapes only. No planning, new outcomes or modified labels."""
from pfbase import *
def inspect(base,rec):
 import od1_replay
 a=read(base/rec['ref'][2]);v=od1_replay.observe(a,True)
 w=a['world'];f=w['ov_fights'][-1];s=f['step'];e=load(rec['evidence'],base)
 obs={i:(floor,turn,hp,energy,hand,n,move,items)for i,floor,turn,hp,energy,hand,n,move,items in v['hands']}
 assert all(w['tape'][i]==r[5]for i,r in obs.items())
 log=[r for r in e['search']if r['step']>=s]
 seen=[];rows=[]
 for r in log:
  i=r['step'];m=r['baseline_binding'];o=obs[i]
  if m.get('card')=='ParticleWall' and o[6]==m['action']and r['actor']==o[5]:
   j=int(o[6].split('hand_idx: ')[1].split(',')[0])
   assert o[4][j]['kind']==m['card']
   seen.append(r)
   rows.append(dict(step=i,actual=o[6],turn=o[1],energy=o[3],hp=o[2],hand=sig(o[4]),elapsed=r['generation_ns']/1e9,
     options=r['count'],legal=r['legal'],tried=r['stats']['root_tried'],reference=r['stats']['reference_stop'],steps=r['stats']['steps']))
 if rows:put(Q/f'tests/loop-{a["seed"]}.gz',rows)
 out=dict(seed=a['seed'],block=rec['time']['r']['epoch'],verified=rec['read']['verification'],y=rec['y'],actualSteps=w['steps'],fight=f['enc'],
   lastFight=s,entry=f['entry']['hp'],end=w['ov_end']['hp'],roots=len(log),turns=len(set(t['turn']for t in log)),
   elapsed=rec['time']['r']['end']-rec['time']['r']['begin'],totalSearch=rec['time']['r']['search'],lastSearch=sum(x['generation_ns'] for x in log)*1e-9,
   handEvidence=sig(v['hands']),actualRepeat=len(seen))
 if rows:
  longest=streak=1;previous=rows[0]['step']
  for r in rows[1:]:
   streak=streak+1 if previous+1==r['step']else 1
   longest=max(streak,longest);previous=r['step']
  out.update(first=rows[0]['step'],last=previous,longest=longest,identicalHands=len({v['hand']for v in rows})==1,
     energy=[min(v['energy']for v in rows),max(v['energy']for v in rows)],sameTurn=len(set(v['turn']for v in rows))==1,
     offered=Counter(v['legal']for v in rows),tried=Counter(v['tried']for v in rows),budgetOnly=sum(v['reference']=='budget'and v['steps']==96 and v['options']==0 for v in rows),
     repeatedSeconds=sum(v['elapsed']for v in rows),transitions=sum(v['steps']for v in rows),card=obs[rows[-1]['step']][4][j])
 return out
def run():
 base=run_path('steady');results=[]
 for p in sorted((base/'blocks').glob('*.gz')):
  for r in read(p)['records']:
   if r['status']=='ActionLimit':
    z=inspect(base,r);z['index']=int(p.stem);results.append(z)
 assert len(results)==len(read(base/'done.json')['unresolved'])
 put(Q/'tests/tails.json',results);print(results)
if __name__=='__main__':
 with writer():
  verify();run()
