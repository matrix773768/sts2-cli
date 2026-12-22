"""Independent NumPy reconstruction of public readouts from checkpoints, deployment choices and split IDs."""
from db import *
import brfeatures as bf,brpolicy as bp,brdata
def score(z,x,c):
 def dense(a,k):return np.matmul(a,z[k+'.weight'].astype(float).T)+z[k+'.bias']
 h=np.tanh(dense(np.tanh(dense(x,'enc.0')),'enc.2'));y=dense(h,'direct')
 v=np.repeat(h[:,None],c.shape[1],1);u=np.repeat(c[:,:,None],4,2)
 a=dense(np.tanh(dense(np.concatenate([v,u],-1),'aux.0')),'aux.2')
 return y,a
def check():
 v=lock('models');d=np.load(P/'tensors/development-network.npz');out=[];dev=np.load(U/v['dev']['path']);f=lock('split')
 parents=np.load(P/'tensors/fit-network.npz')['seeds'];a=set(parents[f['train']]);b=set(parents[f['select']])
 assert len(a)==1536 and len(b)==512 and a.isdisjoint(b)
 assert set(parents[2048:][f['gtrain']])<=a and set(parents[2048:][f['gselect']])<=b
 dv=np.load(U/'features/development/0000.npz');progs=unbind(lock('auto')['programs'])
 names=[*dict.fromkeys(p['id']for lib in [progs['O'],*progs.values()]for p in lib),'block','damage','twoExpensive','zero','power','meanBlock','meanDamage','greedyBlock']
 add=['position','absent','demand','extraDamage','pFeasible','conditionalDamage'];first=dv['main'][:8];extra=dv['extra'][:8]
 for name,ref in v['index'].items():
  assert bind(U/ref['path'])==ref
  with np.load(U/ref['path'])as z:
   cols=[first[:,:,names.index(k)]if k in names else extra[:,:,add.index(k)]for k in v['libs'][name]]
   x=d['x'][:8,:,:714 if name.startswith('X')else 42]
   if cols:
    a1=np.concatenate(cols,-1);x=np.concatenate([x,a1,np.isfinite(a1)],-1)
   xx=np.nan_to_num(((x-z['mu'])/z['sd']).clip(-6,6)).astype(float)
   pred=np.einsum('ijk,k->ij',xx,z['branch'][:-1])+z['branch'][-1]
   assert all(np.isfinite(z[k]).all()for k in z.files)
   err=np.max(abs(pred.clip(0,1)-dev[name][:8]));assert err<1e-7,(name,err)
   out.append(dict(model=name,checks=1,diff=err))
 for role in ['parent','early']:
  for arm in (['X','Phi','M'] if role=='parent' else ['X','M']):
   ps=[]
   for s in SEEDS:
    path=P/f'models/fit/{arm}-{s}.npz'if role=='parent'else U/f"retrain/paired/{arm}-{s}/epoch-{lock('early')['epochs'][arm]}.npz"
    with np.load(path)as z:
     rawx=d['x'][:8];x=np.nan_to_num(((rawx-z['mu'])/z['sd']).clip(-6,6)).astype(float)
     if arm=='X':x[:,:,714:]=0
     if arm=='Phi':x[:,:,42:714]=0
     y,_=score(z,x,d['c'][:8]);ps.append(1/(1+np.exp(-y[...,0])))
   k=role+'-'+arm;diff=float(abs(np.mean(ps,0)-dev[k][:8]).max());assert diff<1e-7
   out.append(dict(model=k,checks=5,diff=diff))
 tab('cold',out);print(len(out),max(t['diff']for t in out))
def cross():
 # Compare predictions for all keys at first valid independent menu against a separate feature assembly.
 v=lock('models');p=lock('predictions')['batches'][0];a=unbind(p['ref']);b=unbind(lock('auto')['programs']);i=a['slots'][0]
 q=read(U/f'tasks/menu/{i:05d}.gz');views=[q['summary']['view']];table=read(D/'pressure-fit.json')
 c=np.asarray([[bf.battle(t)for t in q['groups'][0]['targets']]])
 rows=[]
 for name in ['X','X+O_8','X+S_8','X+H0_8','X+T_8']:
  if name=='X+H0_8':
   import dhuman,brmirror
   p0=brmirror.independent_table(views[0],dhuman.H0).transpose(1,0,2).reshape(1,4,-1)
   xx=np.concatenate([bf.gather(views,b['O'],table)[0][:,:,:714],p0,np.isfinite(p0)],2).astype('f')
  else:xx=bf.gather(views,b['O'][:8] if name=='X'else b[name[2:-2]][:8],table)[0]
  if name=='X':xx=xx[:,:,:714]
  with np.load(U/v['index'][name]['path'])as z:
   x=np.nan_to_num(((xx-z['mu'])/z['sd']).clip(-6,6)).astype(float)
   delta=x-x[:,3:];sk=[]
   for lo,hi in [(0,714),(714,x.shape[2])]:
    if hi>lo:sk.append(delta[...,lo:hi]@(rng('sketch',lo).choice([-1.,1.],size=(hi-lo,16))/math.sqrt(max(16,hi-lo))))
   sketch=np.concatenate(sk,-1);err=0
   for j,t in enumerate(c[0]):
    for m in range(4):
     inp=np.r_[x[0,m],t,t[:4]*x[0,m,2],np.outer(sketch[0,m],t[:4]).ravel(),1.]
     err=max(err,abs(inp@z['net']-a['arms'][name]['net'][0][j][m]))
   assert err<1e-6,(name,err);rows.append(dict(name=name,n=16,maxErr=err))
 tab('pred-check',rows);print(rows)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='before':check()
  else:cross()
