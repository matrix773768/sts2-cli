"""No lookups by card name. Typed generation, reuse, rebinding and mutation."""
from brmath import *
def generate(rs,guide=None):
 o=rs.choice(STATS)
 t=rs.choice(TYPES if o in STATIC else TYPES[:-3]);f=rs.choice(FIELDS)
 d=rs.choice([3,5,6]);h=rs.randint(1,3)
 if guide and rs.random()<.65:
  a=rs.choice([n for n in nodes(guide)if len(n)==5])
  if rs.random()<.5:t=a[1]
  else:o=a[0]
 return atom(o,t,f,d,h)
def random_expr(rs,small=False):
 a=generate(rs)
 if small or rs.random()<.36:return a
 return [rs.choice(BINARY),a,generate(rs)]
def rewrite(rs,x):
 if len(x)==3:
  u=rs.randrange(4)
  if u==0:return [rs.choice(BINARY),*x[1:]],'reduce'
  if u==1:return [x[0],x[2],x[1]],'swap'
  i=rs.choice([1,2]);a=x[:];a[i],edit=rewrite(rs,a[i])
  return a,str(i)+'/'+edit
 y=generate(rs,x);a=rs.randrange(5)
 if a==0:return y,'new-atom'
 if a==1 and x[1]not in TYPES[-3:]:return [x[0],rs.choice(TYPES[:-3]),*x[2:]],'predicate'
 if a==2 and x[0]in EXPT+EXACT:return [*x[:3],rs.randint(2,7),x[4]],'condition'
 return atom(y[0],x[1],rs.choice(FIELDS),rs.randint(2,7),rs.randint(1,3)),'statistic'
def propose(rs,method,source=None):
 if method=='new':return program(random_expr(rs))
 x=source['expr']
 if method=='reuse':
  valid=[c for c in nodes(x)if validate(c)[1]<=3]
  x=rs.choice(valid)
  return program([rs.choice(BINARY),x,generate(rs)],'reuse',source['id'],'retain_subtree')
 y,op=rewrite(rs,x)
 return program(y,'rewrite',source['id'],op)
def bank(n,role='pilot'):
 rs=random.Random(seed(role));d={}
 while len(d)<n:
  p=propose(rs,'new')
  d[p['id']]=p
 return list(d.values())
