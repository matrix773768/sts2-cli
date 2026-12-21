"""Generic paid query stack. Observations never carry the fact table or answers."""
from base5 import *
from fractions import Fraction
from functools import lru_cache
# The parentheses describe binding domains. D selects group then member, C selects a permuted member directly.
DOMAIN=[['amount','act','respond','cost','level'],['@amount','@act','@respond','@cost','@level'],
 ['max','min','sum','mean','count','some'],['+','*','-','/','ge','and','where','sign','precede'],
 ['+power','>=threshold','<=energy','<=energy+1','>=guard','loseArmor','cap','clamp0','ceil','<=15','positive','not','feasible'],
 ['limit','dup','swap','think'],['sumSubset','maxGroup','maxA','maxB'],['return','neural']]
OPS=sum(DOMAIN,[]);OP={a:i for i,a in enumerate(OPS)};END=OP['return'];DIR=OP['neural'];K=len(OPS)
PREFIX=np.cumsum([0]+list(map(len,DOMAIN)));GROUP=np.repeat(np.arange(len(DOMAIN)),np.diff(PREFIX))
LIM=8;MISSING=-999999.;INF=-99999.;WIDTH=8;NANS=130
def number(x):
 if x=='infeasible':return INF
 return float(Fraction(x))
def unpack(v):
 if v==INF:return 'infeasible'
 return int(v)if v==int(v)else str(Fraction(float(v)).limit_denominator(65536))
def bank():
 f=OUT/'parent.npz';assert fh(f)==read('frozen.json')['table']
 with np.load(f)as z:
  assert np.array_equal(z['seeds'],SEEDS)
  a=z['best'];assert (a==a[:,:1]).all()
  return a[:,0],z['vec'].astype('f')
# Always prebind a separate capability store. The target is not used by the executor.
class Batch:
 def __init__(self,records):
  self.q=np.array([z[0]for z in records],np.int32);self.n=np.array([len(z[1])for z in records])
  self.keys=np.zeros((len(records),2,8),int)
  self.hidden=np.zeros((len(records),5,8),np.float64)
  if not hasattr(Batch,'vectors'):Batch.cat,Batch.vectors=bank()
  w=np.zeros((len(records),8,9),int)
  for j,z in enumerate(records):w[j,:len(z[1])]=z[1]
  a,p,n,c,l,live,fo,who,ex=w.transpose(2,0,1)
  act=(p*2+ex)*4+n;resp=64+np.where(who==2,4,who)*16+fo*2+live
  self.keys[:,0]=act;self.keys[:,1]=resp
  self.hidden[:,0]=a;self.hidden[:,1]=Batch.cat[act]//2;self.hidden[:,2]=Batch.cat[resp]>0
  self.hidden[:,3]=c;self.hidden[:,4]=l
  self.real=np.arange(8)[None]<self.n[:,None]
  self.hidden*=self.real[:,None]
  self.y=np.array([number(z[2])if len(z)>2 else 0 for z in records])
 def visible(self,seeds,V=True):
  m=len(seeds);n=len(self.n);q=self.q
  # Explicit separate slots for each paired card and listener. Pool by public focus at policy input.
  x=np.zeros((m,n,180),'f');ri=np.arange(n)
  x[:,ri,q[:,0]]=2;x[:,ri,20+q[:,1]]=2;x[:,ri,27+q[:,6]]=2
  x[:,:,29:36]=np.column_stack([q[:,3]/4,q[:,4]/20,q[:,5]/4,q[:,7]/3,q[:,8]/8,self.n/8,q[:,2]>=0])
  x[:,ri,36+q[:,2]+1]=.25
  if V:
   f=np.where(q[:,2,None]>=0,q[:,2,None]==np.arange(8),self.real)
   for i in range(2):
    ids=self.keys[:,i]
    # Static grammar representatives strictly independent of hidden n, owner and liveness
    base=(ids//(4 if i==0 else 16))*(4 if i==0 else 16)
    v=Batch.vectors[base][:,:,seeds,:]
    x[:,:,48+64*i:112+64*i]=(np.einsum('insh,in->sih',v,f)/f.sum(-1)[None,:,None])*.125
  return x
 def take(self,i):
  return self.q[i],self.n[i],self.hidden[i]
def allowed(q,n):
 # public. No mask by remaining budget, actual legality, card text, returned value or question family
 return np.where(q[:,2]>=0,K,K-5)
def keybytes(batch,index,seed,V,budget,steps):
 q=batch.q[index];n=int(batch.n[index])
 k=batch.keys[index,:,:n].copy()
 k[0]-=k[0]%4;k[1]-=k[1]%16
 v=Batch.vectors[k,seed]if V else np.zeros((2,n,64),'f')
 return enc([q,n,budget,steps,OPS,'card+passive'] )+v.tobytes()
@lru_cache(None)
def layout(n,d):
 from itertools import combinations,permutations
 # Public index geometry, never computed on hidden entries. Last two slots are optional additions.
 if d:
  hands=list(combinations(range(n),2))
  sets=[p for h in hands for k in range(3)for p in combinations(h,k)]
  size=4
 else:
  if n>4:raise ValueError('expansion')
  hands=[tuple(range(n))];sets=[p for k in range(n+1)for p in permutations(range(n),k)];size=len(sets)
 g=np.zeros((len(sets),n));prec=np.zeros((len(sets),n,n))
 for i,p in enumerate(sets):
  for j,x in enumerate(p):
   g[i,x]=1
   for y in p[:j]:prec[i,y,x]=1
 return hands,g,prec,size
class VM:
 def __init__(self,q,n,facts,budget,wide=False,intervene='',salt=0):
  self.q=q;self.n=n;self.f=facts;self.budget=budget;self.mode=intervene;self.salt=salt
  self.N=len(n);self.b=128 if wide else 8
  self.st=np.full((self.N,10,self.b),MISSING)
  self.sp=np.zeros(self.N,int);self.ix=np.arange(self.N)
  self.done=np.zeros(self.N,bool);self.fail=np.zeros(self.N,np.int16)
  self.ans=np.full(self.N,MISSING);self.conf=np.zeros(self.N,'f')
  self.cost=np.zeros((self.N,9),np.int32) # paid, calc, elements, think, steps, route, overrun, unique, cold misses
  self.used=np.zeros((self.N,5,8),bool);self.last=np.full(self.N,K,np.int32)
  self.prev=self.last.copy();self.saved=self.ans.copy();self.latest=self.ans.copy()
  self.context=np.zeros(self.N,np.int64);self.Narrow=not wide
 def error(self,j,code):
  self.fail[j]=code;self.done[j]=True
 def expand(self,j,op):
  n=self.n[j];d=int(self.q[j,7]>0);a=self.sp[j]
  if self.Narrow:
   self.st=np.pad(self.st,((0,0),(0,0),(0,120)),constant_values=MISSING);self.b=128;self.Narrow=False
  if a<1:self.error(j,8);return
  try:h,m,p,size=layout(n,d)
  except ValueError:self.error(j,8);return
  top=self.st[j,a];bot=self.st[j,a-1]
  if op in ['sumSubset','precede']:
   if (top[:n]==MISSING).any()or (op=='precede'and (a<2 or (bot[:n]==MISSING).any())):self.error(j,3);return
   if op=='sumSubset':out=m@top[:n]
   else:
    out=np.einsum('ijk,j,k->i',p,bot[:n],top[:n]);self.sp[j]-=1;top=bot
   self.cost[j,2]+=int(m.size if op=='sumSubset'else p.size)
  else:
   if np.any(top[:len(m)]==MISSING):self.error(j,3);return
   out=top[:len(m)].reshape(len(h),size).max(1)
   if op!='maxGroup':
    omit=n-1 if op=='maxA'else n-2
    out=out[[omit not in v for v in h]]
   self.cost[j,2]+=len(m)
  top.fill(MISSING);top[:len(out)]=out
 def step(self,act,direct,confidence):
  r=np.flatnonzero(~self.done)
  if not len(r):return
  self.cost[r,4]+=1;self.prev[r]=self.last[r];self.last[r]=act[r]
  self.latest[r]=direct[r]
  for ix in np.unique(act[r]):
   ids=r[act[r]==ix];op=OPS[ix]
   if ix<10:
    field=ix%5;focus=ix>=5
    if self.mode in ('random','fixed'):
     fields=(self.cost[ids,0]//np.maximum(self.n[ids],1))%5 if self.mode=='fixed'else ((self.cost[ids,4]*104729+self.salt*8191)%31)%5
    else:fields=np.full(len(ids),field)
    num=np.ones(len(ids),int)if focus else self.n[ids]
    valid=(num+self.cost[ids,0]<=self.budget)
    if focus:
     miss=self.q[ids,2]<0;self.error(ids[miss],2);valid&=~miss
    self.cost[ids[~valid],6]+=1;self.error(ids[~valid],1)
    ok=ids[valid];fs=fields[valid];self.cost[ok,0]+=num[valid]
    disabled={'noact':[1],'noresp':[2],'nonum':[0,3,4],'disabled':list(range(5))}.get(self.mode,[])
    if disabled:
     use=~np.isin(fs,disabled);self.error(ok[~use],5);ok=ok[use];fs=fs[use]
    if not len(ok):continue
    self.sp[ok]+=1;self.st[ok,self.sp[ok]]=MISSING
    if focus:
     at=self.q[ok,2]
     self.st[ok,self.sp[ok],0]=self.f[ok,fs,at]
     self.used[ok,fs,at]=True
    else:
     mask=np.arange(8)<self.n[ok,None]
     self.st[ok,self.sp[ok],:8]=np.where(mask,self.f[ok,fs,:],MISSING)
     self.used[ok,fs,:]|=mask
    continue
   if op=='neural':
    self.ans[ids]=direct[ids];self.conf[ids]=confidence[ids];self.cost[ids,5]=2;self.done[ids]=1;continue
   if op=='think':self.cost[ids,3]+=1;continue
   if op=='limit':
    self.sp[ids]+=1;self.st[ids,self.sp[ids]]=MISSING;self.st[ids,self.sp[ids],0]=self.q[ids,4];self.cost[ids,1]+=1;continue
   need=2 if (PREFIX[3]<=ix<PREFIX[4]or op=='swap')else 1
   miss=self.sp[ids]<need;self.error(ids[miss],3);j=ids[~miss]
   if not len(j):continue
   i=self.sp[j];top=self.st[j,i];mask=top!=MISSING
   if op=='return':
    legal=mask.sum(1)==1;self.ans[j[legal]]=top[legal,0];self.done[j]=1;self.error(j[~legal],4)
    self.cost[j,5]=1;continue
   self.cost[j,1]+=1;self.cost[j,2]+=mask.sum(1).astype(np.int32)
   if op in ('sumSubset','precede','maxGroup','maxA','maxB'):
    for a in j:self.expand(a,op)
    continue
   if op=='dup':self.sp[j]+=1;self.st[j,i+1]=top;continue
   if op=='swap':self.st[j,i],self.st[j,i-1]=self.st[j,i-1],top;continue
   if ix<PREFIX[3]:
    z=mask&(top!=INF);count=z.sum(1)
    if op=='max':val=np.where(z,top,-np.inf).max(1)
    elif op=='min':val=np.where(z,top,np.inf).min(1)
    elif op=='count':val=count
    elif op=='some':val=(z&(top>0)).any(1)
    else:val=np.where(z,top,0).sum(1)/(np.maximum(count,1)if op=='mean'else 1)
    self.st[j,i]=MISSING;self.st[j,i,0]=np.where(count==0,INF,val);continue
   if need==2:
    bot=self.st[j,i-1];m=bot!=MISSING
    sa=(m.sum(1)==1);sb=(mask.sum(1)==1)
    self.error(j[(m.sum(1)!=mask.sum(1))&~sa&~sb],3)
    a=np.where(sa[:,None],bot[:,:1],bot);b=np.where(sb[:,None],top[:,:1],top)
    live=m|mask
    if op=='+':v=a+b
    elif op=='*':v=a*b
    elif op=='-':v=a-b
    elif op=='/':
     # division is partial. all invalid lanes form an infeasible set
     v=np.divide(a,b,where=b!=0,out=np.full_like(a,INF))
     self.error(j[((b==0)&live).any(1)&(live.sum(1)==1)],6)
    elif op=='ge':v=(a>=b)
    elif op=='and':v=(a>0)&(b>0)
    elif op=='where':v=np.where(b>0,a,INF)
    elif op=='sign':v=np.sign(a-b)
    else:raise ValueError(op)
    self.sp[j]-=1;self.st[j,i-1]=np.where(live,np.where((a==INF)|(b==INF),INF,v),MISSING);continue
   q=self.q[j]
   if op=='+power':v=top+q[:,3,None]
   elif op=='>=threshold':v=top>=q[:,4,None]
   elif op=='<=energy':v=top<=q[:,5,None]
   elif op=='<=energy+1':v=top<=q[:,5,None]+1
   elif op=='>=guard':v=top>=q[:,8,None]
   elif op=='loseArmor':v=np.maximum(0,top-q[:,8,None])
   elif op=='cap':v=np.minimum(q[:,4,None],top)
   elif op=='clamp0':v=np.maximum(0,top)
   elif op=='ceil':v=np.ceil(top)
   elif op=='<=15':v=top<=15
   elif op=='positive':v=top>0
   elif op=='not':v=top<=0
   elif op=='feasible':v=top!=INF
   else:raise ValueError(op)
   self.st[j,i]=np.where(mask,np.where((top==INF)&(op not in ('feasible','>=threshold')),INF,v),MISSING)
  self.error(np.flatnonzero((self.sp>=8)&~self.done),7)
  z=self.st[self.ix,self.sp];self.context=np.where(self.sp==0,0,np.where(z[:,1]!=MISSING,1,np.where(z[:,0]==INF,2,np.where(z[:,0]==0,4,np.where(z[:,0]>=self.q[:,4],5,3)))))
  self.saved=np.where((self.context>=2)&~self.done,z[:,0],self.saved)
 def finish(self):
  self.error(np.flatnonzero(~self.done),9)
  self.cost[:,7]=self.used.sum((1,2));self.cost[:,8]=0
  return self.ans
