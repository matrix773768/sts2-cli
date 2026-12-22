"""Frozen parent ASTs and discovery-only tests. No reference features."""
from db import *
from brsearch import Judge,augment,nuisance,columns,normal,center,bank,original,context,targets,rank,sorted_ids,perc
from brmath import Engine,validate,program
from brdata import sourcebank
EV=P/'evolution/discovery'
pressure=read(D/'pressure-fit.json')
def data(k='discovery'):return [z for i,z in sourcebank(k)]
def blocks(mode):
 init=read(EV/'common.gz')
 yield init['p'],init['r'],init['p']
 for i in range(1,65):
  r=read(EV/mode/f'{i:04d}.gz')
  pp=[r['pool'][j] for j in r['selected']]
  assert pp==r['proposals'] and r['key']==sig(pp) and len(pp)==128 and len(r['pool'])==512
  yield pp,r['scores'],r['pool']
def trscale(w,tr):
 n=w[tr];ok=np.isfinite(n);m=np.nansum(n,0)/ok.sum(0).clip(1);v=np.where(np.isfinite(w),w-m,0.)
 return v/np.sqrt((v[tr]**2).mean(0)+1e-9)
def centre(w):return center(w.reshape(len(w)//4,4,-1)).reshape(len(w),-1)
def base(views,e,part):
 x=np.vstack([np.c_[context(v,pressure),original(v)]for v in views])
 z=old.rng('compress').normal(size=(x.shape[1],18))
 anon=np.hstack([columns(p,e)[0].reshape(-1,3)for p in bank(6,'anonymous')])
 for k in range(4):
  tr=part!=k
  yield np.c_[np.ones(len(part)),trscale(trscale(x,tr)@z,tr),trscale(anon,tr)]
def prep(x,y,tr):
 g=np.linalg.solve(x[tr].T@x[tr]+np.eye(x.shape[1])*12,x[tr].T)
 return g,y-x@(g@y[tr])
def one(w,x,y,tr,g,t):
 z=w-x@(g@w[tr]);r=z[tr]
 return z[~tr],z[~tr]*((r.T@t[tr])/((r*r).sum(0)+18))
def scenarios(j,views):
 part=(old.rng('fold','discovery').permutation(j.n)%4).repeat(4)
 assert all((part==i).sum()==512 for i in range(4))
 xb=list(base(views,j.e,part));out=[]
 for relative,(res,folds) in enumerate([j.abs,j.rel]):
  y=(center(j.y)if relative else j.y).ravel()
  assert len(set(id(t[-1]) for t in folds))==1
  for f,(tr,te,x,g,t)in enumerate(folds):
   assert np.array_equal(part==f,te)
   yy=j.y.copy();yy[te[::4]]=1-yy[te[::4]]
   alt=(center(yy)if relative else yy).ravel()
   rt,ft=nuisance(x,alt,part)
   diff=np.max(np.abs((y-res)[te]-(alt-rt)[te]))
   out.append(('O',f,relative,tr,(folds[f],y,res),(ft[f],alt,rt),diff))
   for m,a in [('I',x),('F',centre(xb[f]) if relative else xb[f])]:
    u,v=prep(a,y,tr);h,l=prep(a,alt,tr)
    diff=np.max(np.abs(a[te]@(u@y[tr])-a[te]@(h@alt[tr])))
    out.append((m,f,relative,tr,(a,y,u,v),(a,alt,h,l),diff))
 return out
def process(pp,j,sc,seen,audit,oldrows,mode):
 t=time.perf_counter()
 orig=j.run(pp,None,seen)
 for r,v in zip(orig,oldrows,strict=True):
  for k in ('id','panel','drop','alias','measured','rare'):assert v[k]==r[k],(k,v[k],r[k])
  for k in ('brier','relative','retest','growth','coverage'):assert abs(v[k]-r[k])<1e-8,(k,v[k],r[k])
 n=len(pp);a,b=[np.stack([columns(p,e)[0] for p in pp],-1).reshape(j.n*4,-1) for e in [j.e,j.alt]]
 oldnorm=normal(a);local={};gains=defaultdict(lambda:np.zeros(3*n));c=np.zeros((3,3*n))
 for m,f,rel,tr,u,v,diff in sc:
  if m=='F' and f not in local:local[f]=trscale(a,tr)
  w=local[f] if m=='F' else oldnorm
  if rel:w=centre(w)
  def readout(l):
   if m=='O':return augment(w,[l[0]],l[1],18.)[1][~tr],l[-1][~tr]
   return one(w,*l[:2],tr,*l[2:])[1],l[-1][~tr]
  out,rt=readout(u);mut,_=readout(v)
  delta=np.abs(out-mut).max(0).reshape(3,n)
  key=(m,f,rel);r=audit.setdefault(key,dict(arm=mode,method=m,fold=f,task=['abs','rel'][rel],baselineMax=float(diff),incMax=0,changed=0,programs=0))
  r.update(incMax=max(r['incMax'],float(delta.max())),changed=r['changed']+int((delta.max(0)>1e-12).sum()),programs=r['programs']+n)
  if m!='O':assert not diff and not delta.max()
  gains[(m,rel)]+=np.sum(out*(2*rt[:,None]-out),0)/len(w)
  if m=='F' and not rel:
   z=one(w,*u[:2],tr,*u[2:])[0];alt=one(trscale(b,tr),*u[:2],tr,*u[2:])[0]
   c+=np.stack([(z*alt).sum(0),(z*z).sum(0),(alt*alt).sum(0)])
 rep=(c[0]/np.sqrt(c[1]*c[2]+1e-13)).reshape(3,n)[:2].max(0)
 rows=[]
 for i,r in enumerate(orig):
  row=dict(id=r['id'],panel=r['panel'],drop=r['drop'],work=r['work'],retest=r['retest'],alias=r['alias'],coverage=r['coverage'],sd=r['sd'],f_retest=rep[i])
  for m in 'OIF':
   row[m+'b']=gains[m,0][i];row[m+'r']=gains[m,1][n+i]
  assert max(abs(row['Ob']-r['brier']),abs(row['Or']-r['relative']))<1e-10
  rows.append(row)
 return rows,a.reshape(-1,3,n),time.perf_counter()-t
def rerank(rows,m):
 rr=[]
 for r in rows:
  x=dict(r,brier=r[m+'b'],relative=r[m+'r'])
  if m=='F':
   x['retest']=r['f_retest']
   if r['drop']in ('','unstable'):x['drop']='unstable' if x['retest']<.35 else ''
  r[m+'drop']=x['drop'];rr.append(x)
 rank(rr,None)
 return sorted_ids(rr)
def run(mode,pilot):
 d=data();views=[v['view']for v in d];y=targets(d);assert len(d)==512 and np.isfinite(y).all()
 j=Judge('discovery',views,y,pressure);sc=scenarios(j,views)
 seen={};audit={};rows=[];t=time.monotonic();steps=[];bank0=[];pool=set()
 for i,(pp,rr,proposals)in enumerate(blocks(mode)):
  for p in proposals:
   assert program(p['expr'])['id']==p['id'];pool.add(p['id'])
  entries,a,sec=process(pp,j,sc,seen,audit,rr,mode);rows+=entries;bank0.extend(pp)
  steps.append(dict(step=i,n=len(pp),time=sec,peak=health()['peak'],cache=len(j.e.cache)))
  if pilot:break
  buf=io.BytesIO();np.save(buf,a.astype('f'));put(U/f'cache/{mode}/{i:03d}.gz',buf.getvalue())
  if i%8==0:update(mode,i,64,t)
 out={m:rerank(rows,m)for m in 'OIF'}
 if not pilot:
  parent=read(EV/f'{mode}.gz')
  assert bank0==parent['bank'] and out['O']==parent['order']
  if mode=='network':assert out['O'][:96]==old.lock('confirm')['deploy']
  put(U/f'pool/{mode}.gz',dict(rows=rows,orders=out,bank=bank0,pool=sorted(pool)))
 key='pilot' if pilot else mode
 tab('audit-'+key,audit.values());tab('steps-'+key,steps)
 print(key,len(pool),len(rows),{m:len(l)for m,l in out.items()},max(r['incMax']for r in audit.values()),health(),time.monotonic()-t)
if __name__=='__main__':
 with job():run('plain' if sys.argv[1]=='plain'else 'network',sys.argv[1]=='pilot')
