"""Ancestor-level menu, tie, gate and natural diagnostics. All score inputs must already be frozen."""
from refbase import *
from itertools import combinations
from subprocess import run
def div(x,y):return (x/y if y else None)
def boot(n):
 b=np.random.default_rng(260104)
 # Same bootstrap multiplicities for every paired arm in one subset.
 out=np.empty((10000,n),np.float64)
 for i in range(0,10000,250):
  a=b.integers(n,size=(250,n))+n*np.arange(250)[:,None]
  out[i:i+250]=np.bincount(a.ravel(),minlength=250*n).reshape(250,n)
 return out
def ci(a):return np.nanpercentile(a,[2.5,97.5],axis=0).T.tolist()
def anon(r):return {k:r[k]for k in ('root','act','source','L','skip','REP5','old','old_boss','public_boss','floor','after','cards','step','state_hash','binding')}
def key(a,s,v,head):return f'{a}.{s}.{v}.{head}'
def assemble(n):
 k=Z/f'A{n}';b=read(k/'aligned.json')
 rows,nat,xl=map(load,load(b['predictions'])['files'])
 truth=load(b['labels'])
 for a,z in zip(rows,truth,strict=True):
  assert a['root']==z['root'];a.update(z)
  assert a['old']==int(np.argmax(a['raw']))
 old=np.array([r['raw']for r in rows])
 P={'B-XL.229345.seed1117.step32000.h1':old};D={'B-XL.229345.seed1117.step32000.h1':np.array([r.get('raw',np.nan)for r in nat])}
 for a in ('XS-Ref-parent','Sd-parent','Sd-MC','Sd-TD50','Sd-TD80','Sd-TD95'):
  for ver in ('best','last'):
   models=[xl[f'{a}-{j}-{ver}']for j in range(3)]
   name=a+'.'+str(n)
   for h,hn in [(0,'h1'),(2,'h2')]:
    def add(field,target,role):
     scores=[np.array(r[field])[:,h]for r in models]
     if field!='dev':scores=[x.reshape(-1,4)for x in scores]
     for j,s in enumerate(scores+[np.mean(scores,axis=0)]):
      target[key(name,f's{j}'if j<3 else'mean',ver,hn+role)]=s
    add('action',P,'')
    if a.startswith('Sd'):add('state',P,'state')
    add('dev',D,'')
 return rows,P,nat,load(b['dev']),D
def subsets(rows,allgroups):
 n=len(rows);yield 'all',np.ones(n,bool)
 for a in (1,2):
  sel=np.array([r['act']==a for r in rows])
  if sel.any() and not sel.all():yield f'act{a}',sel
 if allgroups:
  for field,vals in [('source',['BV8','BRIDGE']),('L',['take','skip'])]:
   for v in vals:
    m=np.array([(r[field]==v if field=='source'else (r['L']==3)==(v=='skip'))for r in rows])
    if m.any():yield field+'_'+v,m
def alignment(rows,P,goal,parts):
 root=np.arange(len(rows));L=np.array([r['L']for r in rows]);old=next(iter(P.values())).argmax(1)
 y=np.array([r[goal]for r in rows],float);actual=y[root,L]
 def metric(p):
  if p is None:return {}
  idx=p.argmax(1);top=p[:,:3].argmax(1);w=y[root,idx];delta=w-actual;ref=(L==3)
  out=dict(win=w,Lwin=actual,change=idx!=L,skip=idx==3,Lskip=ref,saved=delta>0,lost=delta<0,net=delta,ties=(p==p.max(1,keepdims=True)).sum(1)>1,
    fixed_L_gate=y[root,np.where(ref,3,top)]-actual,take_best_card=y[root,top]-actual,
    model_gate_old_cards=y[root,np.where(idx==3,3,oldcard)]-actual,gate_flip=(idx==3)!=(old==3),take_vs_oldskip=(idx!=3)&(old==3),
    skip_vs_oldtake=(idx==3)&(old!=3),when_L_skips=delta*ref,when_L_picks=delta*(~ref),allskip=y[:,3],uniform=y.mean(1),uniform_card=y[:,:3].mean(1))
  i,j=np.triu_indices(4,1);d=y[:,i]-y[:,j];v=p[:,i]-p[:,j]
  score=(d*v>0)+.5*((v==0)&(d!=0))
  for nm,k in [('all',j>=0),('card',j!=3),('skip',j==3)]:
   n=(d[:,k]!=0).sum(1)
   out['n_'+nm]=(n>0);out['pairs_'+nm]=n;out['rank_'+nm]=score[:,k].sum(1)/n.clip(1)
  out['discordant_pairs']=out['pairs_all']
  out['sq0']=(d**2).mean(1);out['sq']=((d-v)**2).mean(1);out['mean_gap']=p[:,:3].max(1)-p[:,3]
  return out
 oldcard=next(iter(P.values()))[:,:3].argmax(1)
 metrics={k:metric(p)for k,p in P.items()};out=[];base=next(iter(metrics.values()))
 def record(nm,v,m,subset):
  r=dict(target=goal,group=subset,model=nm,n=int(m.sum()))
  for k,a in v.items():
   if k.startswith('rank_'):r[k]=div(float(a[m].sum()),int(v[k.replace('rank_','n_')][m].sum()))
   elif k in ['sq0','sq']:r[k.replace('sq','rmse')]=float(np.sqrt(a[m].mean()))
   elif k=='mean_gap':r[k]=float(a[m].mean())
   else:r[k]=a[m].sum().item()
  return r
 for name,mask in subsets(rows,parts):
  records=[record(k,v,mask,name)for k,v in metrics.items()]
  # Paired intervals for full panels, common subsets, acts, sources and gates.
  b=boot(int(mask.sum()))
  def interval(table,den):
   with np.errstate(invalid='ignore',divide='ignore'):return ci((b@table)/den)
  for k in ('net','fixed_L_gate','model_gate_old_cards','rank_all','rank_card','rank_skip'):
   sub=('n_'+k[5:] if k.startswith('rank_')else None)
   if sub and not base[sub][mask].any():continue
   x=np.column_stack([v[k][mask]for v in metrics.values()]);d=(b@base[sub][mask].astype(float))[:,None]if sub else len(b[0])
   ranges=interval(x,d)
   for item,pair in zip(records,ranges):item[k+'_lo'],item[k+'_hi']=pair
   if k in ('rank_all','net'):
    # Explicit paired comparison to original model, and R2-minus-R1 where matched.
    orig=x[:,[0]];matches=[list(metrics).index(n.replace('R2.','R1.')) if n.startswith('R2.')else 0 for n in metrics]
    for label,y0 in [('old',orig),('R1',x[:,matches])]:
     if label=='R1'and not any(matches):continue
     delta=x-y0;ranges=interval(delta,d)
     for i,(item,pair)in enumerate(zip(records,ranges)):
      if label=='R1'and not matches[i]:continue
      prefix=k+'_vs_'+label;item[prefix]=delta[:,i].sum()/item.get(sub,item['n'])
      item[prefix+'_lo'],item[prefix+'_hi']=pair
  out.extend(records)
 return out
def structure(rows,P):
 stats=[];shift=[];examples=[]
 ref=next(iter(P.values()));Y0=np.array([r['L']for r in rows])
 for name,m in subsets(rows,False):
  for key,prob in P.items():
   z=prob[m];g=z[:,:3].max(1)-z[:,3];ties=(z[:,:3]==z[:,3,None]).sum(1)
   k=(z[:,:3]>z[:,3,None]).sum(1)
   ix=np.flatnonzero(m)
   stats.append(dict(group=name,model=key,n=len(z),skip_ties=int((ties>0).sum()),top_ties=int(((z==z.max(1,keepdims=True)).sum(1)>1).sum()),
    **{f'rank{i+1}':int(((k+ties)==i).sum())for i in range(4)},**{f'higher{i}':float((k==i).mean())for i in range(4)},
    **{f'p{i}':x for i,x in zip([0,5,25,50,75,95,100],np.percentile(g,[0,5,25,50,75,95,100]))}))
   if name=='all':
    for bias in read(Z/'identity.json')['shift']:
     skip=g<bias
     shift.append(dict(model=key,bias_on_skip=bias,skip=int(skip.sum()),gate_agree_L=int((skip==(Y0==3)).sum())))
    if '.mean.best.h2' in key and 'state'not in key:
     pairs=[]
     for j in np.flatnonzero(Y0==3):
      b=np.flatnonzero(np.array([x['act']==rows[j]['act']for x in rows])&(Y0!=3))
      if len(b):
       u=b[np.argmin(abs(g[j]-g[b]))];pairs.append((abs(g[j]-g[u]),j,u))
     for _,i,j in sorted(pairs)[:3]:
      for a in (i,j):
       examples.append(dict(model=key,root=rows[a]['root'],L=rows[a]['L'],act=rows[a]['act'],floor=rows[a]['floor'],cards=' / '.join(x[0]for x in rows[a]['cards']),
         model_gap=g[a],old_gap=ref[a,:3].max()-ref[a,3],p=' '.join(map(str,z[a]))))
 return stats,shift,examples
def controls(rows,goal,parts):
 out=[]
 for nm,m in subsets(rows,parts):
  g=[a for a,k in zip(rows,m)if k]
  y=np.array([v[goal]for v in g],float);n=len(g)
  ref=np.eye(4)[[v['L']for v in g]];b=boot(n)
  for name,pr in [('actual_L',ref),('all_skip',np.tile([0.,0,0,1],(n,1))),('uniform4',np.ones_like(ref)/4),
      ('uniform3',np.tile([1/3,1/3,1/3,0],(n,1))),('REP5_choice_only',np.eye(4)[[r['REP5']for r in g]])]:
   d=(pr-ref)*y;v=d.sum(1)
   assert np.allclose(v,(y*pr).sum(1)-(y*ref).sum(1))
   q=ci(b@v/n)
   out.append(dict(target=goal,group=nm,model=name,n=n,win=(pr*y).sum(),change=n-(pr*ref).sum(),skip=pr[:,3].sum(),saved=np.maximum(v,0).sum(),lost=-np.minimum(v,0).sum(),net=v.sum(),lo=q[0],hi=q[1]))
 return out
def natural(nat,lab,D):
 groups=np.array([r['id'][0]for r in nat]);weights=np.array([r['id'][3]for r in nat])
 out=[];bins=[];original=next(iter(D));cases=[]
 for h,hn in [(0,'h1'),(2,'h2')]:
  subset=np.array([m[h]for y,m in lab],bool)
  if h==0:subset&=np.isfinite(D[original])
  names=[k for k in D if k.endswith(hn)]
  y=np.array([v[0][h]for v in lab],float)[subset]
  _,idx=np.unique(groups[subset],return_inverse=True);n=len(set(idx))
  w=weights[subset]/np.bincount(idx,weights[subset])[idx]
  b=boot(n)
  def cluster(a):return np.bincount(idx,a*w)
  x=[];br=[];offset=[]
  for k in names:
   p=D[k][subset];assert np.isfinite(p).all()
   t=np.clip(p,1e-7,1-1e-7)
   x.append(cluster(-np.where(y,np.log(t),np.log1p(-t))));br.append(cluster((y-p)**2));offset.append(cluster(p-y))
   for i in range(10):
    m=np.minimum(9,np.floor(p*10))==i
    if not m.any():continue
    bins.append(dict(model=k,target=hn,bin=i,n=int(m.sum()),weight=w[m].sum()/n,p=np.average(p[m],weights=w[m]),y=np.average(y[m],weights=w[m])))
  loss=np.column_stack(x);bs=b@loss/n;iv=ci(bs);ref=names.index(original if not h else 'XS-Ref-parent.8192.mean.best.h2')
  diff=ci(bs-bs[:,[ref]])
  for j,k in enumerate(names):
   out.append(dict(target=hn,model=k,worlds=n,rows=len(y),BCE=np.mean(x[j]),lo=iv[j][0],hi=iv[j][1],Brier=np.mean(br[j]),bias=np.mean(offset[j]),
    ECE=sum(r['weight']*abs(r['p']-r['y'])for r in bins if r['model']==k),reference=names[ref],
    delta=np.mean(x[j]-x[ref]),delta_low=diff[j][0],delta_high=diff[j][1],observed=cluster(y).mean()))
  cases.append(dict(target=hn,rows=len(y),worlds=n,selected=sha(np.packbits(subset).tobytes())))
 return out,bins,cases
def cross(rows,P,y,book,tag,full=False):
 # Independent companion executable, one endpoint and one subset per file.
 folder=Z/'cross'/tag
 fn=folder/'panel.jsonl'
 def it():
  for name,p in P.items():
   for r,v in zip(rows,p,strict=True):
    yield raw(dict(root=r['root'],model=name,act=r['act'],L=r['L'],skip=3,y=r[y],p=v.tolist()))+b'\n'
 put(fn,b''.join(it()))
 res=subprocess.check_output([CPU,'-B','compare.py',fn]+(['--full592']if full else []),cwd=X/'handoff',env={**os.environ,'PYTHONIOENCODING':'utf-8'})
 put(folder/'independent.gz',res);other=orjson.loads(res);verified=0
 for r in book:
  g='both'if r['group']=='all'else r['group']
  if g not in ('both','act1','act2'):continue
  for k,z in other[r['model']][g].items():
   assert (z is None and r[k]is None)or abs(r[k]-z)<1e-9,(k,r[k],z)
   verified+=1
 return dict(checked=verified,command='python -B compare.py panel.jsonl'+(' --full592'if full else''),input=ref(fn),result=ref(folder/'independent.gz'))
def menus(rows,P,phase):
 k=Z/phase;f=X/'tables';report={};cc=[]
 ids=np.array([r['eligible']for r in rows])
 for name,y,m in [('whole','y2',np.ones(len(rows),bool)),('common1','y1',ids),('common2','y2',ids)]:
  if name=='whole'and phase.startswith('B'):continue
  g=[r for ok,r in zip(m,rows)if ok]
  subset={n:x[m]for n,x in P.items()if name!='whole'or n.endswith('h2')or n.endswith('h2state')or n.startswith('B-XL')}
  out=alignment(g,subset,y,True)
  report[name]=cross(g,subset,y,out,phase+'-'+name,name=='whole')
  cc+=controls(g,y,True)
  table(f/f'{phase}-{name}.csv',out)
  for r in out:
   if r['group']=='all'and (r['model'].startswith('B-XL')or('.mean.best.h2'in r['model']and 'state'not in r['model'])):
    print(name,r['model'],r['n_all'],round(r['rank_all'],5),r['skip'],r['win'],r['net'])
  safe()
 table(f/f'{phase}-controls.csv',cc)
 for tag,tbl in zip(('structure','offset','gaps'),structure(rows,P)):table(f/f'{phase}-{tag}.csv',tbl)
 put(k/'scores.json',report)
def execute(n=8192):
 phase=f'A{n}';rows,P,nat,lab,D=assemble(n)
 for tag,tbl in zip(('natural','calibration','support'),natural(nat,lab,D)):table(X/f'tables/{phase}-{tag}.csv',tbl)
 portable=dict(rows=[dict(anon(v),eligible=v['eligible'],y1=v['y1'],y2=v['y2'])for v in rows],
   models={k:p.tolist()for k,p in P.items()})
 put(X/f'{phase}-roots.gz',portable)
 put(X/f'{phase}-natural.gz',dict(rows=nat,labels=lab,models=D))
 menus(rows,P,phase)
if __name__=='__main__':
 with job('A metrics'):execute(*map(int,sys.argv[1:]))
