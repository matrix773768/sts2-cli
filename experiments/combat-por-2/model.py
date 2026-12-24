"""Resource price residual. No sequential labels and no native state or C input at inference."""
from pobase import *
import teacher
SEEDS=(2111,2113,2117)
def arrays(z):
 import numpy as np
 data=[];begin=[0]
 for g in z['roots']:
  for j,h,f,y in g:
   data.append([h,y,*f])
  begin.append(len(data))
 a=np.array(data,dtype='float32')
 return np.asarray(begin,dtype='int64'),a
def deploy(a,weights):
 import numpy as np
 return a[:,0]+np.clip(np.trunc((a[:,2:]@np.asarray(weights,dtype=np.float64))/256),-360,360)
def quality(loader,weights):
 import numpy as np
 r,a=loader;p=deploy(a,weights);y=a[:,1]
 acc=0;den=0;reg=0;flip=0;match=0;yy=0;gap=0;win=0
 for l,h in zip(r[:-1],r[1:]):
  f=p[l:h];g=y[l:h]
  taught=g.max();chosen=f.argmax();base=a[l:h,0].argmax()
  reg+=taught-g[chosen];match+=abs(taught-g[chosen])<1.e-5
  flip+=chosen!=base;yy+=g[chosen];gap+=g[chosen]-g[base];win+=g[chosen]>g[base]
  # Compare against a fixed ordered neighbour including the wrap-around edge.
  dx=f-np.roll(f,1);dy=g-np.roll(g,1);ok=abs(dy)>=.05
  den+=ok.sum();acc+=((dx*dy>0)&ok).sum()+.5*((dx==0)&ok).sum()
 n=len(r)-1
 return dict(n=n,pairs=int(den),pair=float(acc/max(1,den)),regret=float(reg/n),top=int(match),shift=int(flip),teacher=float(yy/n),gain=float(gap/n),better=int(win))
def quantize(w):return (w*3072).round().astype('int32').tolist()
def fit(z,valid,seed):
 import numpy as np
 rng=np.random.Generator(np.random.PCG64(seed))
 b,a=z;x=a[:,2:]
 y=a[:,1];price=a[:,0]/12
 n=len(b)-1;size=b[1:]-b[:-1]
 w=np.zeros(x.shape[1],dtype='float32');m=w.copy();v=w.copy();log=[]
 steps=0
 for epoch in range(1,11):
  # Equal number of ordered pairs per public root. Includes ties. Sampling is independent of y.
  u=np.repeat(np.arange(n),4);rng.shuffle(u)
  i=rng.integers(b[u],b[u+1]);j=b[u]+(i-b[u]+rng.integers(1,size[u]))%size[u]
  loss=0.
  for st in range(0,len(i),512):
   ii=i[st:st+512];jj=j[st:st+512]
   X=x[ii]-x[jj];Y=y[ii]-y[jj];base=price[ii]-price[jj];p=base+X@w
   diff=p-Y;sign=np.sign(Y);rank=-sign/(1+np.exp(np.clip(p*sign,-20,20)))
   derivative=np.clip(diff,-2,2)+.75*rank*(abs(Y)>=.05)
   g=X.T@derivative/len(ii)+.09*w
   m=.9*m+.1*g;v=.999*v+.001*g*g;steps+=1
   lr=.026*(.06+.94*(.5+.5*math.cos(math.pi*((epoch-1)+st/len(i))/10)))
   w-=lr*(m/(1-.9**steps))/(np.sqrt(v/(1-.999**steps))+1e-6)
   loss+=(.5*np.minimum(abs(diff),2)**2+2*np.maximum(abs(diff)-2,0)).sum()
  score=quality(valid,quantize(w)) if epoch in (1,3,6,10)else {}
  log.append(dict(epoch=epoch,deltaHuber=float(loss/len(i)),dev=score,weights=quantize(w)))
 return dict(seed=seed,steps=steps,curve=log)
def run(tag,target,train,dev):
 import numpy as np
 target=int(target)
 path=Q/'fit'/tag;assert not path.exists()
 src=train.split(',');tv=dev.split(',')
 for name in src:assert read(Q/'plans'/f'{name}.json')['role']=='train'
 for name in tv:assert read(Q/'plans'/f'{name}.json')['role']=='dev'
 check(2e9)
 refs={}
 for kind,ls,limit in [('validation',tv,8192),('train',src,target)]:
  progress('bake',tag=tag,kind=kind)
  refs[kind]=teacher.bake(path/(kind+'.gz'),ls,limit)
  print(kind,{k:v for k,v in refs[kind].items()if k!='per'})
  put(path/f'{kind}.json',refs[kind])
 assert refs['train']['n']==target
 assert set(refs['train']['per']).isdisjoint(refs['validation']['per'])
 valid=arrays(read(path/'validation.gz'));training=arrays(read(path/'train.gz'))
 scores={'H':quality(valid,[0]*24)};fits=[]
 for seed in SEEDS:
  check(1e9);progress('fit',seed=seed)
  f=fit(training,valid,seed);put(path/f'seed{seed}.json',f);fits.append(f)
  scores[str(seed)]=f['curve'][-1]['dev']
 w=np.rint(np.mean([f['curve'][-1]['weights']for f in fits],axis=0)).astype('int32').tolist()
 scores['L']=quality(valid,w)
 out=dict(weights=w,seeds=SEEDS,source=[fh(path/f'{key}.json') for key in refs],scores=scores,rule='fixed epoch 10 mean /256 clip 360')
 h=put(path/'price.json',out)
 print(now(),h,scores['H'],scores['L'])
