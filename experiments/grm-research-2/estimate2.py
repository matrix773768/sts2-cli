"""Ridge-logistic marginal boss associations for nomination. No adjustments read a future observation at play."""
from boss2 import *
def name(s):return s.rstrip('+')
def cov(x,g):
 f=Counter(dict(const=10.,hp=(x['h']-70)/7,mx=(x['m']-80)/10,gold=(x['g']-150)/120,ench=sum(bool(e)for e in x['enc'])/1.5,**{'boss:'+x['boss']:5.,'pop:'+g:1.}))
 f.update(['R:'+k for k in x['relic']])
 f.update(['P:'+k for k in x['pot']])
 d=Counter(map(name,x['deck']))
 f.update({'C:'+k:v for k,v in d.items()})
 for k in x['deck']:
  if k.endswith('+'):f['U:'+name(k)]+=.53
 for k,n in d.items():
  if n>1:f['D:'+k]+=.56*(n-1)
  f['T:'+x['boss']+':'+k]+=.55*n
 return f
def fit(v,y,lam=20,extra=0):
 # Newton with Gaussian priors. Keep fixed penalty, no variance renormalization of rare features.
 x=v.astype('f');b=np.zeros(v.shape[1],np.float64);p=np.full(len(v),.5)
 for j in range(10):
  grad=x.T@(y-p)-lam*b
  w=(p*(1.-p))**.5
  f=x*w[:,None].astype('f')
  gram=(f.T@f).astype('d')
  gram.flat[::len(b)+1]+=lam
  delta=np.linalg.solve(gram,grad)
  b+=delta;p=1./(1+np.exp(-(x@b)))
  if max(abs(delta))<1e-5:break
 return b,p
def encode(v):
 fs=[cov(x,g)for x,g in v];cts=Counter(k for f in fs for k in f);cols=sorted(k for k,c in cts.items()if c>=12)
 mat=np.zeros((len(fs),len(cols)),'f');idx={k:i for i,k in enumerate(cols)}
 for i,f in enumerate(fs):
  for k,x in f.items():
   if k in idx:mat[i,idx[k]]=x
 y=np.array([x['y']for x,g in v],'d')
 return mat,y,cols,cts
def learn(v,lam):
 t=time.monotonic();mat,y,cols,cts=encode(v)
 w,p=fit(mat,y,lam);dev=-np.mean(y*np.log(p)+(1-y)*np.log1p(-p))
 print('fit',mat.shape,round(time.monotonic()-t,1))
 return dict(weights=dict(zip(cols,w)),support=dict(cts),n=len(v),wins=int(y.sum()),training_logloss=dev,penalty=lam)
def coeff(w,c,dup=0,boss='',up=None):
 k=name(c)
 return w.get('C:'+k,0)+.56*dup*w.get('D:'+k,0)+.55*w.get('T:'+boss+':'+k,0)+.53*(c.endswith('+')if up is None else up)*w.get('U:'+k,0)
def run():
 data=training();print(len(data),Counter(y['start']-y['h']for x in data for y in x['entries']))
 groups={};src=fh(U/'boss-src.gz')
 for act in (2,1):
  z=[(v,x['group'])for x in data for v in x['entries']if v['a']==act]
  for tag,d in [('mix',z),('P',[x for x in z if x[1]!='L']),('L',[x for x in z if x[1]=='L'])]:
   prefix=tag+str(act)
   groups[prefix]=learn(d,19. if tag=='mix'else 11.)
   guard()
 dest=X/'boss-model.json'
 put(dest,dict(source=src,groups=groups))
 print(fh(dest))
def overview():
 groups=read(X/'boss-model.json')['groups']
 T=read(U/'allpref.json')
 cs=sorted(set(name(c)for r in T.values()for c in r))
 rows=[]
 for c in cs:
  row=dict(card=c,prior1=T['1'].get(c),prior2=T['2'].get(c))
  for tag,m in groups.items():
   w=m['weights']
   row[tag]=coeff(w,c);row[tag+'n']=m['support'].get('C:'+c,0)
   if tag=='mix2':
    row['dup']=coeff(w,c,1);row['up']=coeff(w,c+'+')
    for k in w:
     if k.startswith('boss:'):row[k[5:]]=coeff(w,c,0,k[5:])
  rows.append(row)
 tab('nomination',rows)
 for k in ('mix2','mix1'):
  z=sorted([r for r in rows if r[k+'n']>=100],key=lambda r:r[k],reverse=True)
  for v in [z[:13],z[-10:]]:print(k,' '.join(r['card']+'%.2f'%r[k]for r in v))
if __name__=='__main__':
 with job():(run if sys.argv[1]=='fit'else overview)()
