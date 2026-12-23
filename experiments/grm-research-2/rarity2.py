"""Broad post-boss discovery. One offer, one intervention. Tiers are hypotheses, not prescriptions."""
from decide2 import *
CORE=['Dominate','DemonFormCard','Offering']
OPEN=['Mangle','FiendFire','Impervious','TearAsunder']
def rare(k='wide'):
 v=readtab('rare-16')
 cards=[x['card']for x in v if x['g']=='mix'and int(x['seen'])>=100 and x['card']!='skip']
 z={c:0. for c in cards}
 for c in CORE:z[c]=2.
 if k=='wide':
  for c in OPEN:z[c]=1.
 else:assert k=='core'
 return {c:{'tier':dict(main=t,up=0.,dup=0.)}for c,t in z.items()}
def setup(k,pool,start,n,reuse):
 index(k,pool,start,n,'R',rule='adjust',acts=[1],plans=dict(transition=plan(.5,dict(tier=1),repeat=0,enemy=0)),coefficients=rare(k),reuse=bool(reuse),origin=k,
       memo='No change between equal tiers. Core nominated from historical P2 associations. Second tier exploratory, covers two near absent direct attacks, strength suppression and burst defense.')
if __name__=='__main__':
 with job():
  k,p,i,n,u=sys.argv[1:];setup(k,p,int(i),int(n),int(u))
