"""Construct comparable replacement opportunities without using outcomes."""
from menus2 import *
NEG=['Tremble','BattleTrance','Uppercut','StampedeCard']
POS=['PerfectedStrike']
def options(data):
 d=defaultdict(lambda:[[],[]])
 for u in data:
  for x in u['offers']:
   cs=x['card']+['~'];deck=Counter(k.rstrip('+')for k in x['deck'])
   for i,c in enumerate(x['card']):
    k=c.rstrip('+')
    if k not in NEG+POS:continue
    b=x['base'];j=b if b!=i else max([t for t in range(4)if t!=i],key=lambda t:x['prob'][t])
    if c.rstrip('+')==cs[j].rstrip('+'):continue
    assert b in (i,j)
    g=(k,x['a'],c,cs[j])
    d[g][int(deck[k]>0)].append(dict(s=u['s'],step=x['t'],f=x['f'],menu=cs,case=k,target=i,other=j,b=b,a=x['a'],n=deck[k],hp=x['h'],size=len(x['deck']),rep=round(x['prob'][i]-x['prob'][j],7),r=tuple(sorted(cs))))
 return d
def match(d,n=99999,gap=4):
 # Assign each start at most once. Rarer matches first. Equal act, target, comparator and levels.
 buckets=defaultdict(list);out=[];used=set();seen=Counter()
 for g,(a,b)in d.items():
  if not a or not b:continue
  for q in b:
   candidates=[p for p in a if abs(p['f']-q['f'])<=gap and q['s']!=p['s']]
   if candidates:buckets[g[0]].append((len(candidates),seed('order',q['s'],q['step']),q,candidates))
 order=sorted(buckets, key=lambda k:len(buckets[k]))
 for k in buckets:buckets[k].sort(key=lambda r:(r[0],r[1]))
 for j in range(max([0]+[len(v)for v in buckets.values()])):
  for name0 in order:
   if j>=len(buckets[name0])or seen[name0]>=n:continue
   _,_,q,support=buckets[name0][j]
   if q['s']in used:continue
   choices=[p for p in support if p['s']not in used]
   if not choices:continue
   p=min(choices,key=lambda p:(p['r']!=q['r'],abs(p['f']-q['f']),abs(p['size']-q['size']),abs(p['hp']-q['hp']),p['s']))
   used.update([q['s'],p['s']]);out.append([p,q]);seen[name0]+=1
 return out
def count(n=11776):
 z=historic(n);d=options(z)
 for c in [99999,512,256]:
  pairs=match(d,c);print(c,len(pairs),Counter((p['case'],p['a'])for p,q in pairs),sum(p['r']==q['r']for p,q in pairs))
  if c==99999:
   for k in NEG+POS:
    v=[(p,q)for p,q in pairs if p['case']==k]
    if v:print(k,len(v),np.round(np.mean([[p['b']==p['target'],q['b']==q['target']]for p,q in v],0),3))
if __name__=='__main__':count(*map(int,sys.argv[1:]))
