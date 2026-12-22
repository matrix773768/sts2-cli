"""Independent finite-set interpreter. One snapshot at a time, original cards and keyed priorities."""
from brbase import *
def token(c):return c['kind'],c['level'],sig(c['enchantments']),sig(c)
def marginal(c):
 return dict(all=True,Attack=c['card_type']=='Attack',Skill=c['card_type']=='Skill',Power=c['card_type']=='Power',cost0=c['cost']==0,cost1=c['cost']==1,upgrade=bool(c['level']),enchant=bool(c['enchantments']),multicast=c['replay']>0,hasBlock=c['block']>0,hasDamage=c['damage']>0,multi=c['target']=='AllEnemies',target=c['target']=='Enemy',custom=c['keywords']!='None',**{'cost2+':c['cost']>=2})
def apply(x,y,op):
 if not all(np.isfinite([x,y])):return np.nan
 if op=='ratio':return x/y if y else np.nan
 return dict(add=x+y,sub=x-y,mul=x*y,joint=min(x,y),larger=max(x,y),ge=float(x>=y),if_pos=y if x>0 else 0,blend=(x+2*y)/3)[op]
def number(c,f):
 if f=='one':return 1
 if f=='arity':return len(c['variables'])
 if f=='enchantments':return len(c[f])
 return c[f]
def tags(p):
 counts=Counter();out=[]
 for c in p['deck']:
  t=token(c);out.append(sig([t,counts[t]]));counts[t]+=1
 return out
def priorities(v,stream):
 states=[v['pre'],*v['states']]
 t=[tags(p)for p in states];allkeys=sorted(set(itertools.chain.from_iterable(t)))
 p=states[0];h=sig([p['act'],p['floor'],sorted(map(sig,p['deck'])),sorted(map(sig,p['native_counters']))])
 rkey=sig(['BR1/v1',stream,16])
 r=np.random.default_rng(int(sig(['b1',rkey,h])[:15],16))
 q=[dict(zip(allkeys,row))for row in r.uniform(size=(16,len(allkeys)))]
 return [[[i for i in sorted(range(len(ts)),key=lambda i:row[ts[i]])]for row in q]for ts in t]
def interpreter(v,stream='online'):
 states=[v['pre'],*v['states']];orders=priorities(v,stream)
 @lru_cache(None)
 def rec(key,i,shift):
  x=orjson.loads(key);o=x[0]
  if len(x)==3:
   a,b=[rec(raw(child),i,shift)for child in x[1:]]
   return [apply(xx,yy,o)for xx,yy in zip(*np.broadcast_arrays(a,b))]
  _,typ,f,d,k=x
  p=states[i];c=p['deck'];n=len(c)
  if typ in ('active','counter','relic'):
   c=[dict(kind=a,counter=b)for a,b,g in p['native_counters']if typ=='relic'or (typ=='active'and g)or (typ=='counter'and b)]
   n=len(p['native_counters']);keep=list(range(len(c)))
  else:keep=[j for j,y in enumerate(c)if marginal(y)[typ]]
  m=len(keep)
  if o=='groups':return [len(set(c[j]['kind']for j in keep))if typ not in ('active','counter','relic')else m]
  if o in ('mass','tail','ev'):
   d+=shift
   if d>n:return [np.nan]
   p0=0
   for j in range(d+1):
    if j<=m and d-j<=n-m:
     m0=j if o=='ev'else int(j==k if o=='mass'else j>=k)
     p0+=m0*math.comb(m,j)*math.comb(n-m,d-j)/math.comb(n,d)
   return [p0]
  if o in ('given','sample','q75'):
   if n<d or any(c[j]['cost']<0 for j in keep):return [np.nan]*(1 if o=='q75'else 16)
   estimates=[]
   for order in orders[i]:
    money=k+shift;total=0;cond=False
    for j in order[:d]:
     if j in keep:
      cond=True
      if c[j]['cost']<=money:
       money-=c[j]['cost'];total+=number(c[j],f)
    estimates.append(total if o!='given'or cond else np.nan)
   return [sorted(estimates)[11]]if o=='q75'else estimates
  items=[number(c[j],f)for j in keep]
  if o=='fraction':return [len(items)/n if n else np.nan]
  if o=='sum':return [sum(items)if all(x is not None for x in items)else np.nan]
  if not items or None in items:return [np.nan]
  if o=='max':return [max(items)]
  mu=sum(items)/len(items)
  if o=='mean':return [mu]
  if o=='var':return [sum((x-mu)**2 for x in items)/len(items)]
  raise ValueError(o)
 def evaluate(p):
  key=raw(p['expr'])
  a=np.array([[rec(key,i,d)for d in (-1,0,1)]for i in range(5)],float)
  out=[]
  for j in range(1,5):
   u=a[j,2]-a[j,1]
   xs=[a[0,1],a[j,1],a[j,1]-a[4,1],u,a[j,1]-a[j,0],u-(a[4,2]-a[4,1])]
   out.append([sum(x[~np.isnan(x)])/np.isfinite(x).sum()if np.isfinite(x).any()else np.nan for x in xs])
  return out
 return evaluate
def independent_table(v,items,stream='online'):
 f=interpreter(v,stream)
 return np.asarray([f(item)for item in items])
def scalar_joint(d,good,hand,atleast):
 sub=list(itertools.combinations(d,hand))
 return sum(sum(x in good for x in s)>=atleast for s in sub)/len(sub)
