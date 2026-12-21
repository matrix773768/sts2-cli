"""Question declarations and independent arithmetic labels. No policy imports."""
from base5 import *
from fractions import Fraction
from itertools import combinations,permutations
# Public goals. Target names are linguistic properties, not program identifiers.
GOAL=['face','strikes','trigger','fee','level','raw output','block after exhaust','buffed output','total raw + exhaust block','marginal output','required strength','affordable total','ordered output','draw success','conditional mean','defensive kill difference','compare interventions','compare additions','bonus per hit','net loss']
RED=['chosen','max','min','sum','count at least','any','average']
# q=(property, reduction, public focus or -1, strength change, threshold, energy, order, draw, defense)
# entity=(face, program, other skills, cost, level, trigger live, wrong owner, trigger grammar, upgraded/exhaust flag)
# Each option consists of a card and a passive; exhaust is an independent unit pulse in the virtual benchmark.
def effects(r):
 a,p,n,c,l,live,foreign,w,ex=r
 return a,(n if p==6 else p),int(bool(live and foreign==(w%2)and w<2)),c,l
def scalar(q,r):
 g,red,slot,s,t,e,order,d,b=q;a,h,u,c,l=effects(r)
 if g<5:return (a,h,u,c,l)[g]
 if g==5:return a*h
 if g==6:return l*u
 if g==7:return (a+s)*h
 if g==8:return a*h+l*u
 if g==9:return s*h
 if g==10:
  return next((i for i in range(16)if c<=e and (a+i)*h>=t),None)
 if g==18:return h*l*u
 if g==19:return min(t,max(0,a*h-b))
 raise ValueError(g)
def simple(q,world):
 g,red,slot,s,t,e,order,d,b=q
 if g==9 and order:
  return max((a+s)*h for a,h,*_ in map(effects,world))-max(a*h for a,h,*_ in map(effects,world))
 v=[scalar(q,r)for r in world]
 if red==0:return v[slot]
 v=[x for x in v if x!=None]
 if not v:return 'infeasible'
 if red==1:return max(v)
 if red==2:return min(v)
 if red==3:return sum(v)
 if red==4:return sum(i>=t for i in v)
 if red==5:return int(any(i>=t for i in v))
 return Fraction(sum(v),len(v))
def optimize(cards,energy,strength=0,defense=0,ordered=False):
 best=None
 for k in range(len(cards)+1):
  for pick in (permutations if ordered else combinations)(cards,k):
   cost=power=block=total=0
   for row in pick:
    a,h,z,c,l=effects(row);cost+=c;total+=h*(a+strength+power)
    block+=z*l
    if ordered:power+=z*l
   if cost<=energy and block>=defense:best=max(total,-1 if best is None else best)
 return best
def exact(q,world):
 g,r,x,s,t,e,o,d,b=q
 if g<11 or g>=18:return simple(q,world)
 if g in (11,12):return optimize(world,e,ordered=g==12)
 def avg(w,extra,bonus,guard=0,mean=False):
  results=[]
  for h in combinations(w,d):
   y=optimize(h,e+extra,bonus,guard)
   if mean:
    if y!=None and y>=t:results.append(y)
   else:results.append(int(y!=None and y>=t))
  if not results:return 'infeasible'
  return Fraction(sum(results),len(results))
 if g==13:return avg(world,0,0)
 if g==14:return avg(world,0,0,mean=True)
 if g==15:return avg(world,0,s,b)-avg(world,0,0,b)
 if g==16:
  a=avg(world,1,0);z=avg(world,0,s)
 else:
  def diff(new):
   w=world[:-2]+[new]
   return avg(w,0,s,mean=True)-avg(w,0,0,mean=True)
  a,z=map(diff,world[-2:])
 return int(a>z)-int(a<z)
def norm(y):
 if y=='infeasible':return y
 f=Fraction(y);return int(f)if f.denominator==1 else str(f)
def record(q,w):return [q,w,norm(exact(q,w))]
def rc(rng,held=False):
 p=rng.choice((5,)if held else (1,2,3,4,6))
 return [rng.randint(1,12),p,rng.randrange(4),rng.randint(1,3),rng.randint(1,7),rng.randrange(2),rng.randrange(2),rng.choice((1,)if held else (0,0,0,2)),rng.randrange(2)]
def draw(rng,n,held=False):
 w=[rc(rng,held)for _ in range(n)]
 if not held and n>=2:
  for idx in rng.sample(range(n),rng.randrange(1,n+1)):
   w[idx][5:8]=[1,0,0]
 return w
def qbase(rng,g,r,n):
 t=rng.randint(2,19)
 return [g,r,rng.randrange(n)if r==0 else -1,rng.randint(1,4),t,rng.randint(1,4),0,int(13<=g<=17)*2,0]
# Only ordinary training and development distributions here. New relation = min/max withheld for 6,7,8,18.
def family(l,j):
 sets=[
  [(i,0)for i in range(5)],
  [(i,a)for i in range(5)for a in (1,2,3,4,5)],
  [(i,a)for i in (5,6,7,8,18)for a in ((0,1,2,3,4,5)if i==5 else (0,3,4,5))]+[(9,1),(9,1)],
  [(10,2),(9,1),(9,1)],
  [(11,1),(12,1)],[(13,6),(14,6)]]
 return sets[l][j%len(sets[l])]
def random_question(rng,l,j,scale=False,held=False):
 n=rng.randint(5,8)if scale else rng.randint(2 if l<5 else 3,4)
 w=draw(rng,n,held);g,r=family(l,j)
 q=qbase(rng,g,r,n)
 if g==9:q[6]=j%2
 if g==12 and j%2:
  q[5]=4
  w[0][3]=w[1][3]=1;w[0][5:8]=[1,0,0];w[1][5]=0
 return record(q,w)
def primary(index,rng,large=False):
 # Conditional rejection concerns truth only. Changed slot is never an input.
 cat=index%4;red=1+(index//4)%2
 g=[8,18,6,8][cat]
 n=rng.randint(5,8)if large else rng.randint(2,4)
 q=qbase(rng,g,red,n);q[4]=0
 def pair(changed):
  for tries in range(10000):
   w=draw(rng,n);j=rng.randrange(n)
   t=w[j]
   if cat==0:t[1]=rng.choice([1,2,3,4])
   elif cat==1:t[1]=6;t[5:8]=[1,0,0]
   elif cat==2:t[5:8]=[1,0,0]
   else:t[1]=6;t[5:8]=[1,0,0]
   z=[a[:]for a in w];v=z[j]
   if cat in (0,3):v[0]=rng.randint(1,12)
   if cat in (1,3):v[2]=rng.randrange(4)
   if cat in (2,3):v[5]=0
   if cat in (0,3)and v[0]==t[0] or cat in (1,3)and v[2]==t[2]:continue
   x,y=map(lambda u:record(q,u),(w,z))
   if (x[2]!=y[2])!=changed:continue
   if changed and cat==3:
    # require both families of data to affect the optimum when intervened alone
    valid=True
    for f in [0,2,5]:
     u=[a[:]for a in w];u[j][f]=v[f]
     valid&=exact(q,u)!=x[2]
    if not valid:continue
   if (changed and (x[2]>y[2])!=bool(index//8%2))or (not changed and rng.randrange(2)):x,y=y,x
   return [x,y],j
  raise RuntimeError(index)
 a,i=pair(True);b,j=pair(False)
 return a+b,[i,j]
def canonical(q,w):
 # ignore permutation and irrelevant values of inactive instruction operands
 return sig([q[0],q[1],q[3:],[w[q[2]]]if q[2]>=0 else [],sorted(w)])
def challenge(rng,g,i):
 size=(5 if i%4 else 3)+(2 if g==17 else 0)
 w=draw(rng,size)
 q=qbase(rng,g,6,size);q[4]=rng.randint(5,28)if g!=17 else 0
 q[5]=rng.randint(1,4);q[8]=rng.randint(1,5)if g==15 else 0
 if i%4==0:q[5]=1
 return record(q,w)
