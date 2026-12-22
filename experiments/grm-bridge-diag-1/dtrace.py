"""Cross-library diagnostics. Requires automatic choices to have been locked."""
from db import *
import dfolds,dgroup,dfeature as ft,dhuman as h,brmath as bm,brforge
from dscore import ci
def emit_example(j):
 class Replay:
  def __init__(self,x):self.x=iter(x)
  def choice(self,c):
   x=next(self.x);assert x in c;return x
  def randint(self,a,b):
   x=next(self.x);assert a<=x<=b;return x
  def randrange(self,n):
   x=next(self.x);assert 0<=x<n;return x
  def random(self):return .32 if j!=4 else .85
 op,t,f,d,u=h.AST[j];p=brforge.generate(Replay([op,t,f,5 if d!=7 else 6,1 if op=='sample'else u or 1]))
 if d==7:p,_=brforge.rewrite(Replay([op,t,f,6,1,2,7]),p)
 assert p==h.AST[j];return sig(p)
def correlation_matrix(y,x):
 y=y.astype(float);x=x.astype(float);a=np.isfinite(y)*1.;b=np.isfinite(x)*1.;y=np.nan_to_num(y);x=np.nan_to_num(x)
 n=a.T@b;sy=y.T@b;sx=a.T@x
 with np.errstate(divide='ignore',invalid='ignore'):
  u=(y*y).T@b-sy**2/n;v=a.T@(x*x)-sx**2/n
  rho=(y.T@x-sy*sx/n)/np.sqrt(u*v)
  return np.where((u>1e-10)&(v>1e-10)&(n>=1152),rho,np.nan)
def inspect():
 selected=lock('auto')['order'];h0={sig(v['expr']):v for v in h.H0}
 hv=dfolds.data();vs=[v['view']for v in hv];e=bm.Engine(vs,'discovery-a-discovery')
 va=np.stack([e.result(p) for p in h.H0],2)
 d=va[:,:3,:,2].reshape(-1,8)
 for j in range(8):emit_example(j)
 # Analysis only. No proposal calls or searches for structures.
 summary=[];detail=[];exact=[];sets=defaultdict(set)
 for mode in ['network','plain']:
  r=read(U/f'guard/{mode}.gz');array=dgroup.matrix(mode).reshape(512,4,3,-1)
  mat=correlation_matrix(d,array[:,:3,1].reshape(1536,-1));pools=defaultdict(set);steps=defaultdict(list)
  for g,(pp,rr,pool) in enumerate(dfolds.blocks(mode)):
   for p in pool:
    for node in bm.nodes(p['expr']):
     if len(node)==5 and sig(node)in h0:
      match=h0[sig(node)]['id'];pools[match].add(p['id'])
      if p['id']==match:steps[match].append(g)
  v={p['id']:i for i,p in enumerate(r['bank'])}
  for j,z in enumerate(h.H0):
   key=z['id'];pos=v.get(key);sub=pools[key]-{key};meas=sub&set(v)
   best=int(np.nanargmax(abs(mat[j])));bp=r['bank'][best]
   signs=[]
   for l in np.flatnonzero(abs(mat[j])>=.995):
    p=r['bank'][l];a=e.result(p);b=va[:,:,j]
    # Validate six channels separately; test affine value and corresponding slope on differences.
    ok=np.isfinite(a)&np.isfinite(b);mask=np.array_equal(np.isfinite(a),np.isfinite(b))
    ok0=ok[:,:,1];xx=b[:,:,1][ok0];yy=a[:,:,1][ok0]
    slope,offset=np.linalg.lstsq(np.c_[xx,np.ones(len(xx))],yy,rcond=None)[0];adj=b*slope;adj[:,:,:2]+=offset
    affine=mask and abs(slope)>1e-8 and np.allclose(a,adj,equal_nan=True,atol=1e-9,rtol=1e-9)
    signs.append((l,mat[j,l],affine))
    detail.append(dict(mode=mode,h=h.NAMES[j],id=p['id'],deltaR=mat[j,l],sameMask=mask,panelAffine=affine,slope=slope,intercept=offset,identical=p['id']==key,formula=raw(p['expr']).decode()))
   status=r['rows'][pos] if pos is not None else {}
   raw0=dict(mode=mode,h=h.NAMES[j],id=key,ast=raw(z['expr']).decode(),syntax=True,reachable='rewrite d=7'if j==4 else 'direct',pool=len(r['pool']),emitted=bool(steps[key]),generations=str(steps[key]),poolSub=len(sub),testedSub=len(meas),tested=len(v),index=pos,trial=pos is not None,drop=status.get('drop','untested')or 'pass',Fdrop=status.get('Fdrop','untested')or 'pass',best=bp['id'],bestExpr=raw(bp['expr']).decode(),bestR=mat[j,best],corr995=len(signs),otherPanelAffine=sum(affine and l!=pos for l,_,affine in signs),exampleSub=next(iter(sorted(sub)),None))
   for lib,ids in selected.items():
    raw0[lib]=1+ids.index(key)if key in ids else None
    raw0[lib+'Sub']=len(set(ids)&sub)
   for method in 'OIF':raw0[method+'rank']=r['orders'][method].index(key)+1 if key in r['orders'][method]else None
   summary.append(raw0)
  if mode=='network':
   chosen=selected['O'];bank={p['id']:p for p in r['bank']}
   for j,x in enumerate(chosen):
    p=bank[x];a=p['expr']
    if a[0]!='sub':continue
    k=bm.program(['sub',a[2],a[1]])['id']
    if k in chosen[j+1:]:
     left,right=e.result(p),e.result(bank[k]);np.testing.assert_allclose(left,-right,atol=1e-12,equal_nan=True)
     exact.append(dict(first=j,second=chosen.index(k),proof='swap subtraction',channels=6,n=512))
   links=read(U/'guard/links.gz');rs=[]
   for v0 in links[:96]:
    a,b=[e.result(bank[v0[s]])for s in ['id','kept']]
    mask=np.array_equal(np.isfinite(a),np.isfinite(b));aff=mask
    ok=np.isfinite(a[:,:,1]+b[:,:,1]);x=b[:,:,1][ok];y=a[:,:,1][ok]
    m,c=np.linalg.lstsq(np.c_[x,np.ones(len(x))],y,rcond=None)[0];u=m*b;u[:,:,:2]+=c
    rs.append(dict(**v0,allMasks=mask,panelAffine=mask and abs(m)>1e-9 and np.allclose(u,a,equal_nan=True,atol=1e-9,rtol=1e-9),**{'rho'+str(i):dgroup.corr(a[:,:,i],b[:,:,i])for i in range(6)}))
   tab('channels',rs);tab('opposites',exact)
 tab('trace_ast',summary)
 if detail:tab('matches',detail)
 print(len(summary),len(detail),len(exact))
def diagnostics():
 auto=lock('auto');z,prog=ft.dictionary();a,b,ns=ft.readall('development');y,w,_=ft.readall('development',True)
 names=ft.labels(prog);index={s:i for i,s in enumerate(names)}
 vals={k:(a[:,:,j],y[:,:,j])for j,k in enumerate(names)}
 vals.update({k:(b[:,:,j],w[:,:,j]) for j,k in enumerate(h.NAMES[8:])})
 rows=[];dims=[];ids={}
 for k,(v,r)in vals.items():
  p=prog.get(k);d=v[:,:3,2];f=r[:,:3,2]
  rows.append(dict(id=k,formula=raw(p['expr']).decode()if p else k,nsPerRoot=ns[index[k]]/len(a) if p else None,valid=np.isfinite(d).sum(),vary=np.count_nonzero(abs(d)>1e-8)/d.size,missing=np.isnan(v).mean(),deltaSD=np.nanstd(d),retest=dgroup.corr(d,f),valueRetest=dgroup.corr(v[:,:,1],r[:,:,1]),mad=np.nanmean(abs(d-f)),sameMask=np.array_equal(np.isfinite(d),np.isfinite(f)),**{n:l.index(k)+1 for n,l in auto['order'].items()if k in l}))
 for m,keys in ft.groups().items():
  if m.startswith('X') or not keys:continue
  x=np.stack([vals[k][0][:,:,2].ravel()for k in keys],1)
  t=np.nan_to_num(x);t-=t.mean(0);t/=np.linalg.norm(t,axis=0).clip(1e-12)
  eig=np.linalg.eigvalsh(t.T@t).clip(0);eig/=max(eig.sum(),1e-12);q=eig[eig>1e-12]
  sub=set()
  for k in keys:
   if k in prog:sub.update(sig(x) for x in bm.nodes(prog[k]['expr']))
  dims.append(dict(model=m,width=len(keys),pc1=eig[-1],effective=np.exp(-np.sum(q*np.log(q))),rank=len(q),trees=len(sub)if sub else None,missing=np.isnan(x).mean(),nonzero=(abs(x)>1e-8).mean(),duplicates=(np.triu(abs(t.T@t),1)>=.995).sum()))
 tab('programs',rows);tab('dimensions',dims)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='ast':inspect()
  else:diagnostics()
