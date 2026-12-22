"""Scalar independent reference for the allowed tasks. No teacher, VM or parent data loader."""
from itertools import permutations, combinations
from fractions import Fraction
from functools import lru_cache
NONE='infeasible'
def fields(v):
 face,op,more,cost,level,live,other,code,alt=v
 assert op in (1,2,3,4,5,6)and code in (0,1,2)
 return face,more if op==6 else op,int(live==1 and (other,code)in ((0,0),(1,1))),cost,level
def terms(q,w):
 g,_,_,s,t,e,o,d,b=q
 for x in w:
  a,h,r,c,l=fields(x)
  if g<5:yield (a,h,r,c,l)[g]
  elif g==10:
   if h and c<=e:
    need=max(0,(t-a*h+h-1)//h)
    if need<16:yield need
  else:yield {5:h*a,6:l*r,7:h*s+h*a,8:h*a+l*r,9:h*s,18:h*r*l,19:min(t,max(0,h*a-b))}[g]
def optimize4(w,e,ordered):
 cards=list(map(fields,w))
 def score(indexes):
  price=sum(cards[i][3]for i in indexes)
  if price>e:return -1
  direct=sum(cards[i][0]*cards[i][1]for i in indexes)
  if not ordered:return direct
  return direct+sum(cards[i][2]*cards[i][4]*cards[j][1]for i,j in combinations(indexes,2))
 return max(score(ix)for k in range(len(cards)+1)for ix in permutations(range(len(cards)),k))
def twohand(x,y,e,s,b):
 a,h,r,c,l=fields(x);z,k,w,t,j=fields(y)
 values=[(0,0,0),(c,l*r,h*(a+s)),(t,j*w,k*(z+s)),(t+c,l*r+j*w,h*(a+s)+k*(z+s))]
 return max((v for cost,defend,v in values if cost<=e and defend>=b),default=-1)
def truth(q,w):
 g,red,f,s,t,e,o,d,b=q
 if g in (11,12):return optimize4(w,e,g==12)
 if g in range(13,18):
  assert d==2
  def evaluate(v,extra,power,guard,conditional=False):
   a=[twohand(x,y,e+extra,power,guard)for x,y in combinations(v,2)]
   success=[x for x in a if x>=t]
   if not conditional:return Fraction(len(success),len(a))
   if not success:return NONE
   return Fraction(sum(success),len(success))
  if g in (13,14):return evaluate(w,0,0,0,g==14)
  if g==15:return evaluate(w,0,s,b)-evaluate(w,0,0,b)
  if g==16:a,b=evaluate(w,1,0,0),evaluate(w,0,s,0)
  if g==17:
   assert not t
   def gain(last):
    deck=list(w[:-2])+[last]
    return evaluate(deck,0,s,0,True)-evaluate(deck,0,0,0,True)
   a,b=map(gain,w[-2:])
  return (a>b)-(a<b)
 if g==9 and o:
  rows=list(map(fields,w))
  return max(a*h+h*s for a,h,*_ in rows)-max(a*h for a,h,*_ in rows)
 v=list(terms(q,w))
 if not v:return NONE
 if red==0:return v[f]
 if red==1:return sorted(v)[-1]
 if red==2:return sorted(v)[0]
 if red==3:return sum(v)
 if red==4:return sum(x>=t for x in v)
 if red==5:return int(max(v)>=t)
 assert red==6
 return Fraction(sum(v),len(v))
def label(y):
 if y==NONE:return y
 f=Fraction(y)
 return f.numerator if f.denominator==1 else str(f)
def signature(q):
 return q[0],q[1],q[6],q[7],int(q[2]!=-1)
def canonical(seq):
 v=list(seq)
 for i in range(len(v)-2):
  if v[i+2] in (16,17) and 0<=v[i+1]<v[i]<10:
   v[i:i+2]=sorted(v[i:i+2])
 return tuple(v)
def four(rows,slots=None):
 assert len(rows)==8192
 for i in range(2048):
  z=rows[4*i:4*i+4]
  g=[8,18,6,8][i%4];r=1+i//4%2
  q=z[0][0];assert all(a==q and a[:2]==[g,r]for a,_,_ in z)
  assert q[4]==0
  for j in (0,1):
   (_,w,x),(_,v,y)=z[2*j:2*j+2]
   assert (x!=y)==(not j) and len(w)==len(v)
   if j==0:assert int(x>y)==i//8%2
   delta=[(k,h)for k,(left,right)in enumerate(zip(w,v,strict=True))for h in range(9)if left[h]!=right[h]]
   indexes={k for k,h in delta};assert len(indexes)==1
   assert [h for k,h in delta]==([0],[2],[5],[0,2,5])[i%4]
   if slots is not None:assert slots[i][j]in indexes
   assert all((a[1],a[7],a[8])==(b[1],b[7],b[8])for a,b in zip(w,v))
   if not j and i%4==3:
    # The generator tested individual effects before orienting a changing pair.
    def valid(early,late,base):
     for k,h in delta:
      temp=[a[:] for a in early];temp[k][h]=late[k][h]
      if truth(q,temp)==base:return False
     return True
    assert valid(w,v,x) or valid(v,w,y)
 return 2048
