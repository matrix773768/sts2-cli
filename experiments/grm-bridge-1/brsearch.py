"""Equal-width proposal experiments. All scored worlds are permanently development-only."""
from brbase import *
from brmath import Engine,program,validate,nodes,STATS,BINARY,TYPES,FIELDS
from brforge import propose,bank
from brdata import sourcebank
from brfeatures import context,original,center
def normal(a):
 m=np.isfinite(a);n=m.sum(axis=0).clip(1);z=np.nan_to_num(a,nan=0.)
 d=np.where(m,z-z.sum(0)/n,0.)
 return d/np.sqrt(np.mean(d*d,axis=0)+1e-9)
def perc(x):
 v=np.asarray(x);s=np.sort(v)
 return (np.searchsorted(s,v,'left')+np.searchsorted(s,v,'right'))/(2*len(v))
def targets(data):
 return np.array([[r['win']for r in z['labels']]for z in data],float)
def bits(p,parent):
 v=np.zeros(62)
 for a in nodes(p['expr']):
  v[(STATS+BINARY).index(a[0])]+=1
  if len(a)==5:
   v[24+TYPES.index(a[1])]+=1;v[42+(FIELDS+['counter']).index(a[2])]+=1;v[51]+=a[3]/7;v[52]+=a[4]/4
 v[53:]=[p['nodes']/10,p['draws']/64,p['depth']/4,p['source']=='reuse',p['source']=='rewrite',*([parent['rank'],parent['retest'],parent['coverage'],math.log1p(parent['work'])/7]if parent else [0]*4)]
 return v
class Guide:
 def __init__(self,role):
  r=rng(role,'small-net')
  self.w=r.normal(size=(62,24))*.12;self.v=r.normal(size=24)*.05
 def update(self,allx,allv,r):
  ids=r.choice(len(allv),min(2048,len(allv)),replace=False)
  x=np.stack([allx[i]for i in ids]);y=np.array([allv[i]for i in ids])
  for _ in range(24):
   a=np.tanh(x@self.w);g=(a@self.v-y)/len(y)
   self.w-=.075*x.T@((1-a*a)*(g[:,None]*self.v));self.v-=.075*a.T@g
  return float(np.mean((np.tanh(x@self.w)@self.v-y)**2))
 def pred(self,x):return np.tanh(x@self.w)@self.v
def columns(p,e):
 v=e.result(p)
 a=v[:,:,1];d=v[:,:,2];g=v[:,:,5];ok=np.isfinite(d)
 m=ok.mean()
 return np.stack([np.where(ok,a,np.nan),d,g],2),float(m)
def augment(w,xf,rows,ct):
 # Ridge residual reduction for each independent scalar conditional on same nuisance model.
 n=len(rows);res=np.zeros((len(rows),w.shape[1]));out=np.zeros_like(res)
 for train,test,f,g,target in xf:
  xx=w[train];base=g@xx;zz=xx-f[train]@base;zt=w[test]-f[test]@base
  beta=zz.T@target[train]/((zz*zz).sum(0)+ct)
  res[test]=zt;out[test]=zt*beta
 return res,out
def nuisance(x,y,part):
 f=[];target=y.copy()
 for k in np.unique(part):
  tr=part!=k;te=~tr
  g=np.linalg.solve(x[tr].T@x[tr]+np.eye(x.shape[1])*12,x[tr].T)
  target[te]=y[te]-x[te]@(g@y[tr]);f.append((tr,te,x,g,target))
 return target,f
class Judge:
 def __init__(self,k,views,y,table):
  self.e=Engine(views,'discovery-a-'+k);self.alt=Engine(views,'discovery-b-'+k)
  self.n=len(views)
  X=np.stack([np.c_[context(v,table),original(v)]for v in views])
  Z=normal(X.reshape(self.n*4,-1))@rng('compress').normal(size=(X.shape[-1],18))
  core=[np.ones(self.n*4),*normal(Z).T]
  for p in bank(6,'anonymous'):
   a,_=columns(p,self.e);core.extend(normal(a.reshape(-1,3)).T)
  x=np.stack(core,1);part=(rng('fold',k).permutation(self.n)%4).repeat(4)
  self.y=y
  self.abs=nuisance(x,y.ravel(),part)
  self.rel=nuisance(center(x.reshape(self.n,4,-1)).reshape(len(x),-1),center(y).ravel(),part)
 def run(self,pp,prior,seen):
  a=[];b=[];rec=[];ra=self.e
  for p in pp:
   start=time.perf_counter_ns()
   y,c=columns(p,ra);z=columns(p,self.alt)[0]if p['draws']else y
   m=np.isfinite(y[:,:,1]);d=y[:,:,1]
   valid=np.nan_to_num(d,nan=0.);nz=np.count_nonzero(np.abs(valid)>1e-8)
   fp=sha(np.round(np.nan_to_num(y,nan=-9999),6).astype('f').tobytes())
   b.append(z);a.append(y)
   sd=float(np.std(valid));cost=p['nodes']+p['draws']
   rec.append(dict(id=p['id'],coverage=c,nonzero=nz,sd=sd,repeatOnPanel=fp in seen,alias=seen.get(fp),work=cost,ns=time.perf_counter_ns()-start,measured=int(m.sum()),panel=fp))
   seen.setdefault(fp,p['id'])
  count=len(pp)
  aa,bb=(normal(np.stack(zz,-1).reshape(self.n*4,-1))for zz in (a,b))
  def value(x,nuis):
   target,xf=nuis
   z,d=augment(x,xf,target,18.)
   loss=(target[:,None]**2-(target[:,None]-d)**2).mean(0)
   return z,loss.reshape(3,count)
  z,abs_gain=value(aa,self.abs);z2,_=value(bb,self.abs)
  cc=center(aa.reshape(self.n,4,-1)).reshape(len(aa),-1)
  _,rel_gain=value(cc,self.rel)
  stab=(z*z2).sum(0)/np.sqrt((z*z).sum(0)*(z2*z2).sum(0)+1e-13)
  rep=stab.reshape(3,count)
  for j,r in enumerate(rec):
   corr=float(max(rep[0,j],rep[1,j]));reason=''
   if r['coverage']<.25:reason='missing'
   elif r['sd']<1e-8:reason='flat delta'
   elif r['repeatOnPanel']:reason='observational alias'
   elif corr<.35:reason='unstable'
   elif r['work']>78:reason='cost'
   r.update(retest=corr,relative=float(rel_gain[1,j]),brier=float(abs_gain[0,j]),growth=float(rel_gain[2,j]),rare=r['nonzero']<.12*self.n*4,drop=reason)
  rank(rec,prior)
  return rec
def rank(rs,prior):
 for x in rs:x['rank']=0.
 keep=[x for x in rs if not x['drop']]
 if not keep:return
 p=perc([x['relative']for x in keep]);q=perc([x['brier']for x in keep])
 for z,r in enumerate(keep):r['rank']=float((p[z]+q[z])/2)
def sorted_ids(rows,mode='rank'):
 return [r['id']for r in sorted((x for x in rows if not x['drop']),key=lambda r:(-r[mode],-r['retest'],r['work'],r['id']))]
def discover(k,limit,width):
 data=[x for i,x in sourcebank(k)if all(x['mask'])]
 d='pilot'if k=='pilot'else 'fit'
 j=Judge(k,[z['view']for z in data],targets(data),read(X/f'pressure-{d}.json'))
 shared=bank(192,'joint-'+k)
 # Shared batch first, then equally many new proposals per arm.
 initseen={};init=j.run(shared,None,initseen)
 print('initial',len(init),sum(not r['drop']for r in init),now())
 out=U/'evolution'/k
 put(out/'common.gz',dict(p=shared,r=init))
 chosen={};curves=[]
 for mode in ('network','plain'):
  start=time.monotonic();seen=initseen.copy();unique={p['id']:p for p in shared};scores={x['id']:dict(x)for x in init}
  guide=Guide(k);rand=random.Random(seed('proposal',mode,k));rejected=Counter()
  xx=[bits(p,None)for p in shared];yy=[r['rank'] for r in init]
  counter=0;g=0;zero=0
  while counter<limit:
   g+=1;p0=out/mode/f'{g:04d}.gz'
   top=sorted_ids(scores.values())[:64];rare=[t for t in sorted_ids(scores.values(),'growth')if scores[t]['rare']][:12];parents=top+rare
   assert parents
   n=min(128,limit-counter);num=4*n
   t=time.perf_counter_ns();netloss=None
   if mode=='network':netloss=guide.update(xx,yy,rng(k,'epoch',g))
   opts=[];pool=set();feat=[];sources=[]
   for l in range(num*5):
    m=['new','new','reuse','rewrite'][l%4]
    base=None if m=='new'else unique[rand.choice(parents)]
    try:p=propose(rand,m,base)
    except AssertionError:rejected['type-or-bound']+=1;continue
    if p['id']in unique or p['id']in pool:rejected['canonical']+=1;continue
    pool.add(p['id']);opts.append(p);feat.append(bits(p,scores[base['id']]if base else None))
    if len(pool)>=num:break
   assert len(opts)==num
   values=guide.pred(np.stack(feat))if mode=='network'else rng(mode,k,g).random(len(opts))
   fixed=[l for l,p in enumerate(opts)if p['source']=='random'][:n//4]
   # Guaranteed rewrite and retained subtree lanes. Remaining quota chosen by proposal ranking.
   order=list(map(int,np.argsort(-values,kind='stable')))
   for m in ['reuse','rewrite']:fixed.extend([l for l in order if opts[l]['source']==m][:max(1,n//16)])
   selected=(fixed+[l for l in order if l not in set(fixed)])[:n]
   progs=[opts[l]for l in selected];key=sig(progs)
   resumed=p0.exists()
   if resumed:
    rec=read(p0);assert rec['key']==key;report=rec['scores']
    for x in report:seen.setdefault(x['panel'],x['id'])
   else:
    report=j.run(progs,scores,seen)
    rec=dict(key=key,generation=g,mode=mode,proposals=progs,pool=opts,pred=values,selected=selected,scores=report,network=[guide.w,guide.v]if mode=='network'else None,loss=netloss,parents=parents,rejected=rejected,ns=time.perf_counter_ns()-t)
    put(p0,rec)
   for p,i,z in zip(progs,selected,report):
    unique[p['id']]=p;scores[p['id']]=z;xx.append(feat[i]);yy.append(z['rank'])
   counter+=n
   curves.append(dict(mode=mode,generation=g,proposed=len(opts),tested=counter,eligible=sum(not z['drop']for z in report),reuse=sum(p['source']=='reuse'for p in progs),random=sum(p['source']=='random'for p in progs),rewritten=sum(p['source']=='rewrite'for p in progs),cpuProxy=sum(z['work']for z in report),measuredNs=sum(z['ns']for z in report),batchNs=rec['ns'],meanRel=float(np.mean([r['relative']for r in report])),networkLoss=netloss))
   if g%4==0 or counter>=limit:update(mode,counter,limit,start)
  rank(list(scores.values()),None)
  top=sorted_ids(scores.values());assert len(top)>=width
  gtop=sorted_ids(scores.values(),'growth')[:width]
  rare=[s for s in top if scores[s]['rare']][:width]
  chosen[mode]=[unique[x]for x in top[:width]]
  if mode=='network':
   chosen['random']=[p for p in unique.values()if p['source']=='random'and not scores[p['id']]['drop']][:width]
   chosen['before']=[p for p in unique.values()if scores[p['id']]['coverage']>=.25 and scores[p['id']]['sd']>1e-8][:width]
  put(out/f'{mode}.gz',dict(rows=list(scores.values()),bank=list(unique.values()),growth=gtop,rare=rare,order=top,unique=counter,stats=[j.e.stats(),j.alt.stats()]))
  print(mode,counter,len(top),len(rare),Counter(r['drop']for r in scores.values()),now())
 assert all(len(p)==width for p in chosen.values())
 put(U/f'library/{d}.gz',chosen);tab('evolution-'+k,curves)
if __name__=='__main__':
 with job():discover(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
