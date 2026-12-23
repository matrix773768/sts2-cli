"""Rebuild post-card B-XL score deltas strictly from public inputs, for optional residual policies."""
from menus2 import *
@lru_cache(None)
def weights():return net()
def canonical(q,expose=False):
 p=q['public'];cards=[];idx={};states=[]
 for v in q['decision']['candidates']:
  d=dict(p,**v['projection']);deck=[]
  for c in d['deck']:
   key=sig(c)
   if key not in idx:idx[key]=len(cards);cards.append(c)
   deck.append(idx[key])
  states.append(dict(map=0,boss=q['boss'] if expose else p['boss'],deck=deck,cap=d['belt'],slots=d['potion_slots'],phase='AfterCardChoice',**{k:d[k]for k in 'gold hp max relics potions pos moves floor'.split()}))
 return cards,states
def score(q,expose=False):
 cards,states=canonical(q,expose)
 le,model=weights();fam=le.Family(cards,[q['nodes']]);items=[(fam,fam.state(x))for x in states];fam.finish()
 p=le.probability(model,items,'cpu').astype(float)
 return p
def audit(n,expose=False):
 import bv,public8
 num=0;dp=0;mistake=0;other=Counter()
 for r in sources()[:n]:
  a=read(V/r['path']);w=a['world'];lookup={v['step']:v for v in a['query']}
  for x in public8.candidates(a):
   q=public8.query(w,x,lookup[x['step']])
   c,s=canonical(q,expose);p=score(q,expose)
   for actual,built in zip(x['opts'],s):
    for k,v in actual.items():
     if k=='map':assert w['maps'][v]==q['nodes']
     elif k=='deck':assert [w['cards'][i]for i in v]==[c[i]for i in built[k]]
     elif v!=built[k]:
      other[k]+=1
      if other[k]<3:print(k,v,built[k])
   num+=1;mistake+=int(x['action']!=p.argmax());dp=max(dp,p.max()-p[x['action']])
 print(num,mistake,dp,other)
 put(X/f'legacy-parity-{n}.json',dict(n=num,miss=mistake,maxdiff=dp,other=other))
if __name__=='__main__':
 with job():audit(int(sys.argv[1]),len(sys.argv)>2)
