"""A second stack evaluator using Python lists instead of padded matrices.
Replays submitted operations, never asks for the next action. Neural scalar
submissions are supplied by the separately cold-checked decoded head."""
from arithmetic import fields
from functools import lru_cache
from itertools import combinations, permutations
from math import ceil
BAD=-999999.
EMPTY=-99999.
@lru_cache(None)
def geometry(n,pair):
 if pair:
  hands=list(combinations(range(n),2))
  plans=[p for h in hands for k in range(3) for p in combinations(h,k)]
  width=4
 else:
  hands=[tuple(range(n))]
  plans=[p for k in range(n+1) for p in permutations(range(n),k)]
  width=len(plans)
 return hands,plans,width
@lru_cache(maxsize=40000)
def expanded(op,n,d,values,other):
 hands,plans,width=geometry(n,d)
 if op==42:
  return tuple(sum(values[i]for i in s) for s in plans)
 if op==24:
  return tuple(sum(other[i]*values[j]for i,j in combinations(s,2))for s in plans)
 excluded={44:n-1,45:n-2}.get(op,-1)
 return tuple(max(values[j*width:(j+1)*width]) for j,h in enumerate(hands) if excluded not in h)
def unary(op,a,q):
 if a==EMPTY and op not in (26,37):return a
 if op==25:return a+q[3]
 if op==26:return int(a>=q[4])
 if op==27:return int(a<=q[5])
 if op==28:return int(a<=q[5]+1)
 if op==29:return int(a>=q[8])
 if op==30:return max(0,a-q[8])
 if op==31:return min(a,q[4])
 if op==32:return max(a,0)
 if op==33:return ceil(a)
 if op==34:return int(a<=15)
 if op==35:return int(a>0)
 if op==36:return int(a<=0)
 if op==37:return int(a!=EMPTY)
 raise ValueError(op)
def binary(op,a,b):
 if a==EMPTY or b==EMPTY:return EMPTY
 if op==16:return a+b
 if op==17:return a*b
 if op==18:return a-b
 if op==19:return a/b if b else EMPTY
 if op==20:return int(a>=b)
 if op==21:return int(a>0 and b>0)
 if op==22:return a if b>0 else EMPTY
 if op==23:return (a>b)-(a<b)
 raise ValueError(op)
def columns(w):return tuple(zip(*(fields(x) for x in w)))
def replay(q,table,k,steps,head=BAD):
 stack=[];n=len(table[0]);used=paid=calc=volume=waits=route=over=0
 status=9;res=BAD;at=0
 for at,op in enumerate(steps,1):
  assert 0<=op<48 and at<=128
  if op<10:
   field=op%5;single=op>=5
   if paid+(1 if single else n)>k or (single and q[2]<0):
    status=1;over=1;break
   if single:
    used|=1<<(field*8+q[2]);paid+=1;stack.append((table[field][q[2]],))
   else:
    used|=((1<<n)-1)<<(field*8);paid+=n;stack.append(table[field])
  elif op==47:
   assert float(head).is_integer()and (head==EMPTY or -1<=head<=127)
   status=0;res=head;route=2;break
  elif op==41:
   waits+=1
   if at>=17 and steps[at-2]==41:status=10;break
  elif op==38:
   stack.append((q[4],));calc+=1
  elif len(stack)<1+int(op==40 or 16<=op<=24):
   status=3;break
  elif op==46:
   route=1
   if len(stack[-1])!=1:status=4
   else:status=0;res=stack[-1][0]
   break
  else:
   v=stack.pop();calc+=1;volume+=len(v)
   if op==39:stack.extend((v,v))
   elif op==40:stack.insert(-1,v)
   elif 10<=op<=15:
    good=[x for x in v if x!=EMPTY]
    if not good:x=EMPTY
    elif op==10:x=max(good)
    elif op==11:x=min(good)
    elif op==12:x=sum(good)
    elif op==13:x=sum(good)/len(good)
    elif op==14:x=len(good)
    else:x=int(any(x>0 for x in good))
    stack.append((x,))
   elif op in (24,42,43,44,45):
    d=q[7]>0
    if not d and n>4:status=8;break
    _,paths,_=geometry(n,d)
    w=stack.pop() if op==24 else ()
    if op in (24,42):
     if len(v)<n or op==24 and len(w)<n:status=3;break
     volume+=len(paths)*n*(n if op==24 else 1)
    else:
     if len(v)<len(paths):status=3;break
     volume+=len(paths)
    stack.append(expanded(op,n,d,v,w))
   elif 16<=op<=23:
    x=stack.pop()
    if len(x)!=len(v)and len(x)!=1 and len(v)!=1:status=3;break
    if op==19 and len(v)==len(x)==1 and v[0]==0:status=6;break
    if len(x)==1:x=x*len(v)
    if len(v)==1:v=v*len(x)
    stack.append(tuple(binary(op,a,b)for a,b in zip(x,v)))
   else:stack.append(tuple(unary(op,c,q)for c in v))
  if len(stack)>=8:status=7;break
 assert len(steps)==at and (status!=9 or at in (0,128))
 return status,res,(paid,calc,volume,waits,at,route,over,used.bit_count(),0),used
def validate(q,table,k,ops,answer,status,cost,mask):
 code,y,meter,bits=replay(q,table,k,ops,answer)
 assert status==code and (y==answer or abs(y-answer)<1.e-9),(q,ops,answer,status,code,y)
 assert tuple(cost)==meter,(q,ops,cost,meter)
 assert mask==bits
 return True
