"""BR1. Bounded total interpreter. Columns are an implementation detail, never identities."""
from brbase import *
import functools
TYPES=['all','Attack','Skill','Power','cost0','cost1','cost2+','upgrade','enchant','multicast','hasBlock','hasDamage','multi','target','custom','relic','active','counter']
FIELDS=['one','damage','block','cost','level','replay','enchantments','arity']
STATIC=['sum','mean','fraction','max','var','groups']
EXACT=['tail','mass','ev']
EXPT=['sample','q75','given']
BINARY=['add','sub','mul','ratio','larger','ge','if_pos','blend','joint']
STATS=STATIC+EXACT+EXPT
TRIALS=16;VERSION='BR1/v1'
def entity(p):
 k=p['kind'];cost=p['cost'];n=len(p['enchantments']);t=p['card_type']
 tags=[True,t=='Attack',t=='Skill',t=='Power',cost==0,cost==1,cost>=2,p['level']>0,n>0,p['replay']>0,p['block']>0,p['damage']>0,p['target']=='AllEnemies',p['target']=='Enemy',p['keywords']!='None',False,False,False]
 return tags,[1,p['damage'],p['block'],cost,p['level'],p['replay'],n,len(p['variables'])]
def atom(op,t,f='one',d=5,h=1):
 if t in TYPES[-3:]:
  if op not in STATIC:op='fraction'
  f=f if f in ('one','counter')else 'counter'
 if op in ['groups','fraction','mass','tail','ev']:f='one'
 if op in STATIC:d=h=0
 elif op=='ev':h=0
 elif op in EXPT:h=2+h%3
 return [op,t,f,int(d),int(h)]
def validate(expr,level=0):
 assert isinstance(expr,list)and level<=3
 op=expr[0]
 if op in BINARY:
  assert len(expr)==3
  l,r=(validate(c,level+1)for c in expr[1:])
  assert l[0]+r[0]<12
  return 1+l[0]+r[0],max(l[1],r[1])+1,l[2]+r[2]
 assert len(expr)==5 and op in STATS
 o,t,f,d,h=expr
 assert t in TYPES and f in (FIELDS if t not in TYPES[-3:]else ['counter','one'])
 if op in STATIC:assert d==h==0
 else:
  assert 2<=d<=7 and t not in TYPES[-3:]
  if op in EXPT:assert 2<=h<=4
  elif op=='ev':assert h==0
  else:assert 1<=h<=3
 if op in ['groups','fraction','mass','tail','ev']:assert f=='one'
 return 1,1,int(op in EXPT)
def nodes(x):
 yield x
 if x[0]in BINARY:
  for child in x[1:]:yield from nodes(child)
def program(x,origin='random',parent=None,change='new'):
 size,height,trials=validate(x);assert trials<=4
 return dict(v=VERSION,id=sig([VERSION,x]),expr=x,domain='printed snapshot / uniform virtual subset',output='real',unit='index'if size>1 else ('probability'if x[0]in ['fraction','mass','tail']else x[2]),precondition='nonempty conditioning sets, d<=N, finite operands; cost>=0 for virtual spend',nodes=size,depth=height,draws=TRIALS*trials,source=origin,parent=parent,edit=change)
@lru_cache(80)
def choose(m):
 return np.array([[float(math.comb(i,j)) if j<=i else 0. for j in range(10)]for i in range(m+1)])
def hyper(n,c,d,h,o):
 tab=choose(256);ok=(n>=d)&(n<=256)&(c>=0)&(n>=c)
 if o=='ev':return np.where(ok,d*c/np.maximum(n,1),np.nan)
 if h>d:return np.where(ok,0.,np.nan)
 a=np.minimum(n,256);c=np.minimum(c,a)
 num=sum(tab[c,i]*tab[a-c,d-i]for i in range(h,(h+1 if o=='mass'else d+1)))
 return np.where(ok,num/np.maximum(tab[a,d],1),np.nan)
def simple(x,y,o):
 if o=='add':return x+y
 if o=='sub':return x-y
 if o=='mul':return x*y
 if o=='ratio':return x/np.where(y==0,np.nan,y)
 if o=='joint':return np.minimum(x,y)
 if o=='larger':return np.maximum(x,y)
 if o=='ge':return (x>=y)*1.
 if o=='if_pos':return np.where(x>0,y,0.)
 if o=='blend':return (x+2*y)/3.
 raise ValueError(o)
def identity(c):return (c['kind'],c['level'],sig(c['enchantments']),sig(c))
def blank(*shape):return np.full(shape,np.nan)
def paired(values):
 # [B,5,3,replica], (minus, declared, plus)
 pre=values[:,0:1,1];v=values[:,1:,1];s=v[:,3:4]
 u=values[:,1:,2]-v;dep=v-values[:,1:,0];g=u-u[:,3:4]
 return np.stack([np.broadcast_to(pre,v.shape),v,v-s,u,dep,g],axis=2)
class Engine:
 def __init__(self,views,stream='online',cache=True):
  self.views=views;self.b=len(views);self.stream=stream
  self.cache={}if cache else None;self.attempts=0;self.hits=0;self.ops=Counter();self.times=Counter();self.den={}
  rows=[p for v in views for p in [v['pre'],*v['states']]]
  n=self.b*5;self.n=n
  width=max(8,max(max(len(p['deck']),len(p['native_counters'])) for p in rows))
  assert width<=256
  self.rel=np.zeros((n,width),bool)
  self.idx=np.zeros((n,width),int)
  self.flags=np.zeros((n,width,len(TYPES)),bool);self.fields=np.zeros((n,width,len(FIELDS)+1))
  self.align=np.zeros((n,width),int);self.unique=[]
  for i,p in enumerate(rows):
   if i%5==0:lookup={};self.unique.append(lookup)
   counts=Counter();ds={};rr={}
   for j,c in enumerate(p['deck']):
    tags,vals=entity(c)
    self.flags[i,j,:15]=tags[:15];self.fields[i,j,:len(FIELDS)]=vals
    self.idx[i,j]=ds.setdefault(c['kind'],j)
    # Occurrences are separate tokens even for duplicate cards / placeholder native UIDs.
    z=identity(c);token=(z,counts[z]);counts[z]+=1
    self.align[i,j]=lookup.setdefault(token,len(lookup))
   for j,(typ,m,active)in enumerate(p['native_counters']):
    self.flags[i,j,-3:]=[True,active,bool(m)];self.fields[i,j,-1]=m;self.rel[i,j]=True
  self.w=width;self.deck=self.flags[:,:,0];self.nd=self.deck.sum(axis=1);self.nrel=self.rel.sum(axis=1)
  self.rkey=sig([VERSION,stream,TRIALS]);self.sampled=None
 def draws(self):
  if self.sampled is None:
   order=np.zeros((self.n,TRIALS,8),np.int64)
   for b,pool in enumerate(self.unique):
    # Common pre-state digest, no post-reveal suffix or menu order in seed.
    z=self.views[b]['pre']
    dom=sig([z['act'],z['floor'],sorted(sig(c)for c in z['deck']),sorted(map(sig,z['native_counters']))])
    gen=np.random.default_rng(seed(self.rkey,dom))
    # Sorted tokens make the stream independent of legal enumeration.
    m=len(pool);sort=np.argsort(np.argsort([sig(k)for k in pool]))
    draw=gen.random((TRIALS,m))[:,sort]
    for i in range(5*b,5*b+5):
     key=draw[:,self.align[i]];key[:,~self.deck[i]]=2.
     order[i]=key.argsort(kind='stable')[:,:8]
   self.sampled=order
  return self.sampled
 def eval(self,x):
  key=tuple(x)if len(x)==5 else raw(x)
  self.attempts+=1
  if self.cache is not None and key in self.cache:self.hits+=1;return self.cache[key]
  op=x[0];self.ops[op]+=1
  if op in BINARY:
   a=self.eval(x[1]);b=self.eval(x[2]);ts=time.perf_counter_ns()
   with np.errstate(invalid='ignore',over='ignore'):
    z=np.where(np.isfinite(a)&np.isfinite(b),simple(a,b,op),np.nan)
  else:
   ts=time.perf_counter_ns()
   z=self.leaf(x)
  self.times[op]+=time.perf_counter_ns()-ts
  if self.cache is not None and (len(x)==5 or len(self.cache)<180):self.cache[key]=z
  return z
 def leaf(self,x):
  o,t,f,d,h=x;tag=TYPES.index(t);isrel=tag>=15
  yes=self.flags[:,:,tag];n=self.nrel if isrel else self.nd
  c=yes.sum(axis=1)
  a=(np.ones_like(self.fields[:,:,0]) if f=='one'else self.fields[:,:,(FIELDS+['counter']).index(f)])
  if o in STATIC:
   keep=np.where(yes,a,0);sm=keep.sum(1)
   if o=='sum':v=sm
   elif o=='mean':v=sm/np.where(c,c,np.nan)
   elif o=='fraction':v=c/np.where(n,n,np.nan)
   elif o=='max':v=np.where(c,np.where(yes,a,-np.inf).max(1),np.nan)
   elif o=='var':v=np.maximum(0,(keep*keep).sum(1)/np.where(c,c,np.nan)-(sm/np.where(c,c,np.nan))**2)
   elif o=='groups':
    if isrel:v=c
    else:
     y=np.zeros_like(yes);np.logical_or.at(y,(np.arange(self.n)[:,None],self.idx),yes);v=y.sum(1)
   else:raise ValueError(o)
   return v[:,None,None].astype(float)
  if o in EXACT:
   return np.stack([hyper(n,c,k,h,o)for k in (d-1,d,d+1)],axis=1)[:,:,None]
  # Virtual printed-cost experiment. Greedy by unbiased random priorities.
  # A feasible incumbent for this order only. No assumption of native play.
  pos=np.arange(self.n)[:,None,None];idx=self.draws()[:,:,:d];pick=yes[pos,idx]
  rawcost=self.fields[:,:,3][pos,idx];cost=np.where(pick,rawcost,0);val=a[pos,idx]
  valid=(self.nd>=d)&(~((self.fields[:,:,3]<0)&yes).any(1))
  cap=np.broadcast_to(np.arange(h-1,h+2)[None,:,None],(self.n,3,TRIALS)).copy()
  score=np.zeros_like(cap,dtype=float)
  for i in range(d):
   use=(cap>=cost[:,None,:,i])&pick[:,None,:,i]
   cap-=np.where(use,cost[:,None,:,i],0).astype(int);score+=np.where(use,val[:,None,:,i],0)
  if o=='given':
   cond=pick.any(2);score=np.where(cond[:,None,:],score,np.nan)
   self.den[sig(x)]=cond.sum(1)
  if o=='q75':score=np.quantile(score,.75,axis=2,method='inverted_cdf')[:,:,None]
  return np.where(valid[:,None,None],score,np.nan)
 def result(self,p,detail=False):
  z=self.eval(p['expr'])
  samples=z.shape[2]
  v=np.broadcast_to(z,(self.n,3,samples)).reshape(self.b,5,3,samples)
  y=paired(v)
  ok=np.isfinite(y);n=ok.sum(-1);val=np.where(ok,y,0).sum(-1)/np.where(n,n,np.nan)
  if not detail:return val
  se=np.sqrt(np.where(ok,(y-val[...,None])**2,0).sum(-1)/np.where(n>=2,n*(n-1),np.nan))
  if samples==1 and not p['draws']:se=np.where(n,0.,np.nan)
  return val,n,se
 def stats(self):return dict(attempts=self.attempts,hits=self.hits,unique=sum(self.ops.values()),ops=self.ops,ns=self.times,priority_panels=self.b*TRIALS if self.sampled is not None else 0,stream=self.rkey)
def measure(view,programs,stream='online',cache=True):
 e=Engine([view],stream,cache);rows=[]
 for p in programs:
  assert p['v']==VERSION and p['id']==sig([VERSION,p['expr']]);validate(p['expr'])
  t=time.perf_counter_ns();v,n,se=e.result(p,True)
  rows.append(dict(id=p['id'],unit=p['unit'],domain=p['domain'],version=VERSION,precondition=p['precondition'],mode='estimate'if p['draws']else'exact',values=v[0],n=n[0],se=se[0],ns=time.perf_counter_ns()-t,missing=np.where(np.isfinite(v[0]),0,1).tolist(),reference=e.rkey))
 return rows,e.stats()
