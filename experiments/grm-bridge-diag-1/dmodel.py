"""Train from the readout split once. Each column layout and fitted head is sealed."""
from db import *
import dridge as rr,dfeature as ft
from dold import load,score
import brfeatures as bf,brpolicy as bp
def solve(x,y,lam,intercept=True):
 # Same ridge as the tuning fit. Drop constants and switch to the dual for thin data.
 x=x.reshape(-1,x.shape[-1]);y=y.ravel();m=np.isfinite(y);x=x[m];y=y[m]
 if intercept:
  mu=x.mean(0);avg=y.mean();x-=mu;y-=avg
 use=np.any(x!=0,0);a=x[:,use];w=np.zeros(len(use))
 if a.shape[1]>a.shape[0]:
  b=a@a.T;b.flat[::len(b)+1]+=lam;w[use]=a.T@np.linalg.solve(b,y)
 else:
  b=a.T@a;b.flat[::len(b)+1]+=lam;w[use]=np.linalg.solve(b,a.T@y)
 return np.r_[w,avg-mu@w if intercept else 0.]
def predict(x,c,model):
 v=rr.transform(x,(model['mu'],model['sd']))
 return dict(branch=rr.pred(v,model['branch']).clip(0,1),net=rr.pred(rr.condition(v,c),model['net']),growth=rr.pred(v-v[:,3:4],model['growth']),opportunity=rr.pred(v-v[:,3:4],model['opportunity']))
def original(d,c,w,arm,checkpoints=None):
 if checkpoints:
  models=[];stats=[]
  for path in checkpoints:
   with np.load(path)as v:
    models.append({k:v[k].astype(float)for k in v.files if '.'in k})
    norm=(v['mu'],v['sd']);stats.append(v['stats'])
 else:models=w.owner[arm];norm=w.norm;stats=[w.stats]*len(models)
 v=bf.mask(bf.normalize(d,norm),arm).astype(float)
 yy=[bp.forward(v,z,c)for z in models]
 return dict(branch=np.mean([bp.probability(y[...,0])for y,a in yy],0),net=np.mean([a[...,0]*st[1]+st[0]for (y,a),st in zip(yy,stats)],0),growth=np.mean([(y[...,1]-y[:,3:4,1])*st[2]for (y,a),st in zip(yy,stats)],0),death=np.mean([bp.probability(a[...,1])for y,a in yy],0),endpoint=np.mean([(y[...,2]-y[:,3:4,2])*st[3]for (y,a),st in zip(yy,stats)],0))
def fixed(x,c):
 w=bp.Player('fit')
 for arm in ARMS[1:]:
  yield 'parent-'+arm,original(x,c,w,arm)
  if arm!='Phi':
   ep=lock('early')['epochs'][arm]
   paths=[U/f'retrain/paired/{arm}-{s}/epoch-{ep}.npz'for s in SEEDS]
   yield 'early-'+arm,original(x,c,w,arm,paths)
def train():
 src=lock('auto');libs=ft.groups();idx=lock('split');m=idx['train'];g=np.array(idx['gtrain'])+2048
 train=load();dv=load('development');a,b,_=ft.readall('fit');av,bv,_=ft.readall('development')
 z,progs=ft.dictionary();mapping={s:i for i,s in enumerate(ft.labels(progs))}
 lam=src['weights'];assert len(m)==1536 and len(g)==384
 io0=np.r_[m,g];xx=train['x'][io0];a=a[io0];b=b[io0];j=len(m)
 tg=train['g'][g,:,0].astype(float);ar=np.full_like(tg,np.nan)
 truth=read(P/'attest/fitGrowth-labels.gz')
 for i,k in enumerate(idx['gtrain']):
  y={(a0,b0,c):-v[0]for a0,b0,c,v in truth[k]['labels']}
  ar[i,np.where(np.isfinite(tg[i]))[0][0]]=np.mean([y[q,r,'Ar']-y[q,r,'Sr']-y[q,r,'A0']+y[q,r,'S0']for q in range(4)for r in range(2)])
 net=train['a'][m,...,0].astype(float);y=train['y'][m].astype(float)
 start=time.monotonic();index={};rows=[];dev={}
 for i,(name,ids)in enumerate(libs.items()):
  path=U/f'ridge/{name}.npz'
  x=ft.tensors(xx,a,b,ids,mapping,name);xv=ft.tensors(dv['x'],av,bv,ids,mapping,name)
  if not path.exists():
   stats=bf.scale(x);u=rr.transform(x,stats)
   c=rr.condition(u[:j],train['c'][m]);h=solve(c,net,lam)
   if name=='X':np.testing.assert_allclose(h,rr.fit(c,net,lam),atol=1e-10)
   f=solve(u[:j],y,lam);q=u[j:]-u[j:,3:4]
   w=solve(q,tg,lam,False);op=solve(q,ar,lam,False)
   buf=io.BytesIO();np.savez_compressed(buf,mu=stats[0],sd=stats[1],branch=f,net=h,growth=w,opportunity=op)
   put(path,buf.getvalue());del c
  with np.load(path)as model:
   p=predict(xv,dv['c'],model)['branch'];assert np.isfinite(p).all()
   u=rr.transform(x,(model['mu'],model['sd']))
   fitp=rr.pred(u[:j],model['branch']).clip(0,1)
   row=dict(model=name,dims=x.shape[-1],effective=int((np.std(u.reshape(-1,u.shape[-1]),0)>1e-6).sum()),fitBrier=score(fitp,y)['brier'],**score(p,dv['y']))
  index[name]=bind(path);rows.append(row);dev[name]=p
  if (i+1)%10==0:update('ridge',i+1,len(libs),start)
 for name,v in fixed(dv['x'],dv['c']):
  rows.append(dict(model=name,**score(v['branch'],dv['y'])));dev[name]=v['branch']
 tab('branch',rows);buf=io.BytesIO();np.savez_compressed(buf,**dev);p=U/'ridge/dev.npz';put(p,buf.getvalue())
 tag('models',dict(index=index,dev=bind(p),libs=libs,order=sig(mapping),paired=bind(U/'retrain/paired/index.json'),at=now(),files=files('dmodel.py dhuman.py dfeature.py dridge.py early.json auto.json')))
 print(len(libs),now(),time.monotonic()-start)
def inference(vs,c,meta):
 z,progs=ft.dictionary();mapping={s:i for i,s in enumerate(ft.labels(progs))}
 assert sig(mapping)==meta['order']
 a,b,_=ft.block(vs,progs);x=bf.gather(vs,z['O'],read(D/'pressure-fit.json'))[0]
 assert np.array_equal(a[:,:,:96].reshape(len(a),4,-1),x[...,714:1290],equal_nan=True)
 pred={}
 for name,ids in meta['libs'].items():
  path=U/meta['index'][name]['path'];assert fh(path)==meta['index'][name]['hash']
  v=ft.tensors(x,a,b,ids,mapping,name)
  with np.load(path)as model:pred[name]=predict(v,c,model)
 for name,v in fixed(x,c):pred[name]=v
 for name,r in pred.items():
  r['pick']=np.argmax(r['branch'],1)
  assert all(np.isfinite(v).all()for v in r.values())
 return pred
if __name__=='__main__':
 with job():train()
