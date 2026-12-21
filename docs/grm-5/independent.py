"""Independent labels. No policy, stack or mentor. Exact rational DP and separate arithmetic."""
from base5 import *
from fractions import Fraction
from itertools import combinations
from parent5 import cpp
def solve(q,w):
 g,r,j,p,cut,energy,order,d,guard=q
 def properties(card):
  face,k,skills,fee,level,enabled,fo,grammar,_=card
  hits=skills if k==6 else k
  trigger=enabled if grammar==fo and grammar in [0,1]else 0
  return face,hits,fee,level*trigger,trigger,level
 z=list(map(properties,w))
 if g<11 or g>=18:
  vals=[];old=[];new=[]
  for x,h,fee,add,tr,lev in z:
   if g==10:
    if h and fee<=energy:
     need=max(0,(cut+h-1)//h-x)
     if need<=15:
      assert (x+need)*h>=cut and(not need or (x+need-1)*h<cut)
      vals.append(need)
   else:
    a=x*h;b=a+h*p;old.append(a);new.append(b)
    vals.append([x,h,tr,fee,lev,a,add,b,a+add,b-a][g]if g<=9 else h*add if g==18 else max(0,min(a,guard+cut)-guard))
  if g==9 and order:return max(new)-max(old)
  if not vals:return 'infeasible'
  if not r:return vals[j]
  if r in (1,2):return sorted(vals)[-1 if r==1 else 0]
  if r==3:return sum(vals)
  if r==4:return len([k for k in vals if k>=cut])
  if r==5:return int(max(vals)>=cut)
  raise AssertionError
 def frontier(hand,energy,bonus=0,defense=0,seq=False):
  # Bitmask Bellman recursion: score of an ordered prefix depends on its set through total effect.
  f={0:0};best=None
  for subset in range(1<<len(hand)):
   if subset not in f:continue
   paid=sum(v[2]for i,v in enumerate(hand)if subset>>i&1)
   armor=sum(v[3]for i,v in enumerate(hand)if subset>>i&1)
   if armor>=defense:best=max(-1 if best==None else best,f[subset])
   for i,(x,h,c,*_)in enumerate(hand):
    if subset>>i&1 or paid+c>energy:continue
    key=subset|1<<i
    f[key]=max(f.get(key,0),f[subset]+h*(x+bonus+(armor if seq else 0)))
  return best
 if g<13:return frontier(z,energy,seq=g==12)
 assert d==2
 def summary(deck,plus=0,strength=0):
  scores=[frontier([deck[a],deck[b]],energy+plus,strength,guard)for a in range(len(deck))for b in range(a)]
  valid=[x for x in scores if x is not None and x>=cut]
  if g in (14,17):return Fraction(sum(valid),len(valid))if valid else 'infeasible'
  return Fraction(len(valid),len(scores))
 if g==13 or g==14:return summary(z)
 if g==15:return summary(z,strength=p)-summary(z)
 if g==16:
  return int(summary(z,1)>summary(z,strength=p))-int(summary(z,1)<summary(z,strength=p))
 assert cut==0 and g==17
 candidates=[z[:-2]+[z[i]]for i in (-2,-1)]
 x,y=[summary(v,strength=p)-summary(v)for v in candidates]
 return (x>y)-(x<y)
def convert(y):
 if y=='infeasible':return y
 return int(y)if int(y)==y else str(y)
def validate():
 assert read('weights.json')
 counts=[];allworlds=set();rules=read('split.json');structures=defaultdict(set);pool=set()
 for name,meta in rules.items():
  path=(OUT/'curriculum'if name.startswith(('train','dev'))else T)/(name+'.gz')
  assert fh(path)==meta['file']
  rows=read(path);hlist=[];cnt=0
  for q,w,y in rows:
   h=sig(sorted(w));assert h not in allworlds
   allworlds.add(h);hlist.append(h)
   target=convert(solve(q,w))
   assert target==y,(name,q[0])
   cnt+=1
   if name.startswith('train'):
    assert q[0]not in [15,16,17]
    pool.update(v[1]for v in w)
   structures['train'if name.startswith('train')else name].add((q[0],q[1],q[6]))
   if name=='entity':assert all(v[1]==5 for v in w)
   if name in ('size','joint'):assert 5<=len(w)<=8
  assert cnt==meta['count']and sig(hlist)==meta['ancestor']
  counts.append(dict(panel=name,independent=cnt,errors=0))
  if name=='primary':
   for j in range(0,len(rows),4):
    a,b,c,e=rows[j:j+4]
    assert a[2]!=b[2]and c[2]==e[2]
    for x,y in ((a,b),(c,e)):
     assert x[0]==y[0]
     ds=[(ix,i)for ix,(r,s)in enumerate(zip(x[1],y[1]))for i,(u,v)in enumerate(zip(r,s))if u!=v]
     assert len(set(k for k,_ in ds))==1
     assert {i for ix,i in ds}==[{0},{2},{5},{0,2,5}][j//4%4]
   print('pairs verified')
  print(now(),name,cnt,flush=True)
 assert not structures['train']&(structures['primary']|structures['reverse']|structures['L6-15']|structures['L6-16']|structures['L6-17'])
 assert 5 not in pool
 cmd,z,ids=read(T/'native-raw.gz')
 assert z==cpp(cmd[::-1],0)[::-1]
 raw=read(T/'native.gz')
 for t,(q,w,y)in zip(z,raw):
  a,b=t;assert b[19]==0 and a[18]&1
  if q[0]==7:assert y==sum(b[j+3]for j in range(23,b.index(-401,23),4)if b[j+1]==2)
  else:assert y==b[2]-a[2]
 tab('reconstruction',counts)
 print('independent',len(allworlds))
if __name__=='__main__':
 with job('rebuild'):validate()
