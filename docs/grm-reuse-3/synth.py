"""Separate formulation and labelling process. Never imported by the answering or training programs."""
from base import *
from settings import *
sys.path.insert(0,str(H/'kit'))
import probes
assert tuple(probes.PREFIX)==PREFIX
def root(tag):
 reg=codecheck('streams')
 assert reg['generic']==fh(D/'private/functions.gz')
 value=unpack(D/'private/functions.gz')[tag]
 assert sha(raw(value))==reg['general'][tag];return value
def structure(f):
 # Generic syntactic auxiliary targets. Indicators do not determine intervention effects.
 n=len(f);i=np.arange(n);fam,a,b,c,d,o=f[:,:6].T
 active=np.zeros((n,8),'i1');active[i,a]=1;active[i,b]=1
 w=fam!=0;active[i[w],c[w]]=1
 w=np.isin(fam,[1,2,3]);active[i[w],d[w]]=1
 p=np.zeros((n,8,8,3),'f4')
 def leaf(mask,s,t,op):
  j=i[mask];u=s[mask];v=t[mask]
  p[j,u,v,0]=p[j,v,u,0]=1
  p[j,u,v,1]=np.where(op[mask]<3,.5,op[mask]==3);p[j,v,u,1]=1-p[j,u,v,1]
 leaf(fam<4,a,b,o);leaf(fam==3,c,d,f[:,6])
 j=i[fam==1]
 for s in (a,b):p[j,s[j],c[j],2]=1
 return dict(active=active,pair=p)
def query(r,f):
 (b,k,w),y=probes.interventions(r,f,Q)
 return dict(bg=b.astype('i1'),which=k.astype('i1'),new=w.astype('i1')),y.astype('i2')
def observe(r,n,mode):
 if isinstance(mode,str):return probes.observations(r,n,mode)
 x=np.empty((n,128,8),'i1');p=np.empty((n,128),'i2');c=np.empty((n,128),'i1')
 for j,k in enumerate('RIM'):
  loc=mode==j
  if loc.any():x[loc],p[loc],c[loc]=probes.observations(r,int(loc.sum()),k)
 return x,p,c
def equations(r,n,counts):
 # Same row permutation and candidate formula streams for both arms.
 lab=np.repeat(np.arange(len(counts)),counts);assert len(lab)==n
 lab=r.permutation(lab);out=np.empty((n,9),'i2')
 for j in range(len(counts)):
  z=probes.draw(r,n,j);out[lab==j]=z[lab==j]
 return out
def one_batch(rkey,step,m,totals,frequencies,short=False):
 n=BATCH;st=step*n
 mode=rng(rkey,'mode',step).permutation((np.arange(n)+step)%3)
 x,p,c=observe(rng(rkey,'x',step),n,mode)
 order=rng(rkey,'mask',step).permutation(n);hide=order<n//2
 counts=np.zeros(3,'i4');left=n
 for h in [0,1]:
  counts[h]=min(left,int(round((st+n)*frequencies[h]))-int(round(st*frequencies[h])))
  left-=counts[h]
 counts[2]=left
 f=equations(rng(rkey,'formula',step),n,counts)
 y=probes.evaluate(f,x)
 inp=reorder(x[:,:m],y[:,:m],p[:,:m],c[:,:m],rng(rkey,'rows',step),hide)
 par=pairs(inp['x'],rng(rkey,'compare',step))
 comp=np.stack(probes.compare(f,inp['x'],inp['y'],*par.transpose(2,0,1)),2).astype('i2')
 qq,truth=query(rng(rkey,'q',step),f)
 assert not np.any(f[:,0]>=3)
 out=inp|qq|dict(links=par,change=truth[:,:,4:],cmp=comp)|structure(f)
 return out,f,mode
def stage(tag,j,phase,nsteps,arm,freq):
 assert arm in ('F','G')and len(freq)==3 and abs(sum(freq)-1)<1e-8 and min(freq)>.09
 rkey=seed(root(tag),tag,'role',j,phase)
 bucket=[LENGTHS[i%len(LENGTHS)] for i in range(nsteps)]
 if nsteps<16:bucket=[(24,128,1,8,16,32,4,64)[i%8]for i in range(nsteps)]
 bucket=rng(rkey,'lengths').permutation(bucket).tolist()
 dest=f'{tag}/{j}/{arm}'
 out=path('samples/'+dest,phase);pr=path('lineage/'+dest,phase)
 if block(out):
  assert block(out)['mix']==freq and block(out)['private']==fh(pr)
  return block(out)
 start=time.perf_counter();columns=defaultdict(list);fs=[];modes=[]
 for u,m in enumerate(bucket):
  fdata,f,mode=one_batch(rkey,u,m,None,freq)
  for k,v in fdata.items():
   if k in ('x','y','parent','col'):v=v.reshape((-1,)+v.shape[2:])
   columns[k].append(v)
  fs.append(f);modes.append(mode)
 data={k:np.concatenate(v)for k,v in columns.items()}
 data['lengths']=np.array(bucket,'i2')
 f=np.concatenate(fs);m=np.concatenate(modes)
 private=save(pr,dict(formula=f,mode=m.astype('i1')))
 counts=np.bincount(f[:,0],minlength=3)
 n=len(f);spent=sum(bucket)*BATCH
 return save(out,data,mix=freq,counts=counts.tolist(),modes=np.bincount(m).tolist(),examples=n,observed=spent,
   dropped=n*128-spent,queries=n*Q*4,compare=2*n*PAIRS,valid=int(data['cmp'][:,:,0].sum()),seconds=time.perf_counter()-start,private=private['hash'])
def small(tag):
 # Course checks have only families 0/1/2. Independent evaluation has separate roots and budgets.
 assert tag in ('monitor','dev','pilot','analysis')
 hold=tag=='analysis'
 if hold:codecheck('freeze')
 n=codecheck('plan')['qa']if hold else (96 if tag=='pilot'else 384)
 key=root(tag);t=time.perf_counter()
 r=seed(key,'single')
 counts=np.bincount(np.arange(n//2 if hold else n)%3,minlength=3).tolist()
 if hold:counts.extend([n//4,n//4])
 f=equations(rng(r,'tasks'),n,counts);inp,truth=query(rng(r,'queries'),f)
 ans={'formula':f,'truth':truth}|structure(f)
 if not hold:ans['group']=f[:,0]
 for mode in ('RIM'if hold or tag=='pilot'else 'R'):
  x,p,c=observe(rng(r,'observation',mode),n,mode);y=probes.evaluate(f,x)
  for k,v in [('x',x.astype('i1')),('y',y.astype('i2')),('parent',p.astype('i2')),('col',c.astype('i1'))]:inp[mode+k]=v
 if hold:assert not (D/'outputs/analysis').exists()
 out=save(path('generic-public',tag),inp)
 res=save(path('generic-private',tag),ans,input=out['hash'])
 print(tag,n,counts,now(),round(time.perf_counter()-t,3),flush=True)
def service(tag,j,nsteps):
 if tag=='pretrain':
  cfg=codecheck('plan')
  assert j<cfg['ns'] and nsteps==episode_size(cfg['npre'])
 else:assert tag=='pilot'
 for line in sys.stdin:
  if line.strip()=='exit':break
  item=json.loads(line);phase=item['phase']
  assert 0<=phase<STEPS
  resp=stage(tag,j,phase,nsteps,item['arm'],item['mix'])
  print(raw(resp).decode(),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='service':service(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
 else:
  with job('synth-'+'-'.join(sys.argv[1:])):
   for tag in sys.argv[1:]:small(tag)
