"""A residual-price MLP. Only generated examples, no game files or DEV features."""
from guard10 import HERE,ROOT,OUT
import os,sys,subprocess,json,hashlib,gzip,time
os.environ.update(OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import numpy as np
exe=OUT/'target/release/solve-ten.exe'
doc=ROOT/'docs/combat-solve-10'
def samples(n,salt):
    pr=subprocess.run([exe],input=f'generate {n} {salt}\n'.encode(),stdout=subprocess.PIPE,check=True)
    lines=pr.stdout.splitlines()
    assert lines.pop()==b'end'
    z=np.array([list(map(int,t.split()[1:]))for t in lines if t.startswith(b'S ')],dtype='f8')
    assert z.shape[1]==25 and z[:,0].max()<n
    return z,len(lines)-len(z),pr.stdout
def save(path,buf):
    if path.exists():assert path.read_bytes()==buf
    else:
        with path.open('xb')as f:f.write(buf)
def fit(n=6000):
    n=int(n)
    z,open0,p=samples(n,161011)
    hold,open1,q=samples(max(n//6,100),916369)
    print(z.shape,hold.shape,open0,open1)
    if n<500:return
    save(OUT/'synthetic.gz',gzip.compress(p+q,mtime=0))
    x=z[:,3:]
    mu=x.mean(0)
    sd=np.maximum(x.std(0),1.0)
    x=(x-mu)/sd
    y=z[:,2]/15.
    rng=np.random.default_rng(1451)
    theta=[rng.normal(0,.18,(22,32)),np.zeros(32),rng.normal(0,.15,32),np.zeros(1)]
    moments=[[np.zeros_like(t)for t in theta]for _ in range(2)]
    k=0
    for epoch in range(36):
        order=rng.permutation(len(y))
        for i in range(0,len(y),192):
            batch=order[i:i+192]
            a,b,c,d=theta
            u=x[batch]
            z1=np.maximum(0,u@a+b)
            v=z1@c+d
            r=(v-y[batch])/len(u)
            h=(r[:,None]*c)*(z1>0)
            k+=1
            for t,m,f,g in zip(theta,*moments,[u.T@h,h.sum(0),z1.T@r,r.sum()]):
                m*=.9;m+=.1*g
                f*=.999;f+=.001*g*g
                t-=.003*(1-epoch/45)*m/(1-.9**k)/(np.sqrt(f/(1-.999**k))+1e-8)
    a,b,c,d=theta
    W=(a/sd[:,None]).T
    bias=b-W@mu
    params=np.concatenate((W.ravel(),bias,c*15,d*15))
    assert len(params)==769 and np.isfinite(params).all()
    buf=(' '.join(map(str,params.tolist()))+'\n').encode()
    save(doc/'WEIGHTS.txt',buf)
    pred=lambda x:np.clip(np.maximum(0,x[:,3:]@W.T+bias)@(c*15)+d*15,0,300)
    t=pred(hold)
    info=dict(train_roots=n,hold_roots=max(n//6,100),train=len(z),hold=len(t),train_limit=open0,hold_limit=open1,
              target_mean=hold[:,2].mean(),mae=np.abs(t-hold[:,2]).mean(),rmse=np.mean((t-hold[:,2])**2)**.5,
              const_mae=np.abs(z[:,2].mean()-hold[:,2]).mean(),weights=hashlib.sha256(buf).hexdigest(),
              source=hashlib.sha256((HERE/'src/features.rs').read_bytes()).hexdigest(),
              seed=1451,epochs=36,tickets=[161011,916369])
    print(info)
    save(doc/'TRAIN.json',(json.dumps(info,indent=2)+'\n').encode())
if __name__=='__main__':fit(*sys.argv[1:])
