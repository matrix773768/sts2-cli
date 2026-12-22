"""Reproducible synthetic discovery and cross-depth reuse. No game assets or models."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np, csv, json, sys, time, warnings
from itertools import zip_longest
from itertools import combinations
from pathlib import Path
from sklearn.neural_network import MLPClassifier
from sklearn.exceptions import ConvergenceWarning
import sklearn
from collections import Counter
OUT=Path(sys.argv[1] if len(sys.argv)>1 else 'recheck')
OUT.mkdir(exist_ok=True)
ROTATE='--rotate' in sys.argv[2:]
SEED=20261252 if ROTATE else 20261222
D=8
K=[8,32,128,512]
A=[(i,j,op) for i,j in combinations(range(D),2) for op in range(5)]
a,b,o=np.array(A).T
cols=[{i,j} for i,j,_ in A]
trip=np.array([(i,j,s) for i in range(len(A)) for j in range(D) if j not in cols[i] for s in range(5)])
quad=np.array([(i,j,s) for i,j in combinations(range(len(A)),2) if not cols[i]&cols[j] for s in range(5)])
ti,tj,ts=trip.T
qi,qj,qs=quad.T
assert len(quad)==26250 and len(A)==140
def op(x,y,z):
    return np.choose(z[...,None],[x+y,x*y,np.minimum(x,y),np.maximum(x-y,0),np.maximum(y-x,0)])
def terms(x):return op(x[a],x[b],o)
def features(z,y):
    # No token identity or source of the problem as input.
    x=z.astype(float);y=y.astype(float)
    cx=x-x.mean(1,keepdims=True);cy=y-y.mean()
    r=np.sum(cx*cy,1)/np.maximum(1e-8,np.linalg.norm(cx,axis=1)*np.linalg.norm(cy))
    def m(v):return np.mean(v,1)
    f=np.column_stack([r,abs(r),m(x==y),m(x>y),m(x<y),m(x==0),m((x==0)&(y==0)),
      m((x>0)&(y==0)),m((x==0)&(y>0)),m((y%np.maximum(1,x)==0)&(y>0)&(x>0)),
      np.log1p(m(x))/5, np.full(len(x),np.log1p(y.mean())/5),
      m(abs(x-y)/(x+y+1)),m((x-y)/(x+y+1)),m((x>0)&(y>0)&(x%np.maximum(1,y)==0))])
    return f
def calc(x,y,z):
    return [x+y,x*y,min(x,y),max(0,x-y),max(0,y-x)][z]
def atom(i,x):
    u,v,z=A[i];return calc(int(x[u]),int(x[v]),z)
def oracle(x,idx,train=False):
    i,j,s=(trip if train else quad)[idx]
    return np.array([calc(atom(i,row),int(row[j]) if train else atom(j,row),s) for row in x.T])
def learn(rng,hidden,seed):
    freq=Counter(); X=[];Y=[];cases=[]
    for base in hidden:
        for idx in rng.choice(np.flatnonzero(ti==base),20,replace=False):
            x=rng.integers(0,10,(D,56)); y=oracle(x,idx,True)
            z=terms(x)
            same=(op(z[ti,:24],x[tj,:24],ts)==y[:24]).all(1)
            ii=np.flatnonzero(same)
            keep=ii[(op(z[ti[ii],24:],x[tj[ii],24:],ts[ii])==y[24:]).all(1)]
            if len(keep)==0:raise ValueError('teacher mismatch')
            ids=np.unique(ti[keep])
            if len(ids)!=1:continue
            winner=int(ids[0])
            freq[winner]+=1
            features_all=features(z[:,:24],y[:24])
            neg=rng.choice(np.delete(np.arange(len(A)),winner),12,replace=False)
            X.extend(features_all[np.r_[winner,neg]]);Y.extend([1]+[0]*len(neg))
    order=rng.permutation(len(A))
    selected=sorted(order,key=lambda i:-freq[i])[:10]
    assert min(freq[k] for k in selected)>0
    model=MLPClassifier(hidden_layer_sizes=(24,12),random_state=seed,max_iter=35,batch_size=128,
                        learning_rate_init=.004,n_iter_no_change=50)
    # 35 epochs fixed. No convergence or model selection using test outcomes.
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',ConvergenceWarning);model.fit(np.asarray(X),np.asarray(Y))
    return selected,model,freq

names=['fixed','random10','library','corr','library_corr','net','library_net']
if ROTATE:names+=['rotate_corr','rotate_net']

def experiment():
    start=time.monotonic(); envs=[];cases=[];rows=[];times=Counter()
    for seed in range(16):
        rng=np.random.default_rng(SEED+seed)
        while True:
            hidden=rng.choice(len(A),10,replace=False)
            layer=np.isin(qi,hidden).astype(int)+np.isin(qj,hidden)
            if min(np.bincount(layer,minlength=3))>=32:break
        t=time.monotonic()
        learned,net,freq=learn(rng,hidden,seed)
        train_time=time.monotonic()-t
        random10=rng.choice(len(A),10,replace=False)
        def priority(S):return np.isin(qi,S).astype(int)+np.isin(qj,S)
        lib=priority(learned);rnd=priority(random10)
        fixed=rng.permutation(len(quad));zero=np.zeros(len(quad))
        envs.append(dict(env=seed,frequencies={str(int(i)):int(freq[i]) for i in learned},
                         hidden=hidden.tolist(),random=random10.tolist(),verified=sum(freq.values()),
                         recovered=len(set(hidden)&set(learned)),seconds=train_time))
        for k in (2,1,0):
            for ix,gold in enumerate(rng.choice(np.flatnonzero(layer==k),32,replace=False)):
                x=rng.integers(0,10,(D,152));y=oracle(x,gold)
                z=terms(x[:,:24]);f=features(z,y[:24])
                t=time.monotonic();nn=net.predict_proba(f)[:,1];times['mlp']+=time.monotonic()-t
                corr=f[:,1];c=corr[qi]+corr[qj];n=nn[qi]+nn[qj]
                scores=[zero,rnd,lib,c,lib*3+c,n,lib*3+n]
                if ROTATE:scores.extend([c,n])
                for name,score in zip(names,scores):
                    t=time.monotonic()
                    ranking=fixed if name=='fixed' else fixed[np.argsort(-score[fixed],kind='stable')]
                    if name.startswith('rotate'):
                        queues=[ranking[lib[ranking]==h][:max(K)] for h in (2,1,0)]
                        ranking=np.asarray([v for candidates in zip_longest(*queues)
                                            for v in candidates if v is not None],dtype=int)
                    sel=ranking[:max(K)]
                    ok=(op(z[qi[sel]],z[qj[sel]],qs[sel])==y[:24]).all(1)
                    pos=int(np.argmax(ok)) if ok.any() else -1
                    pred=int(sel[pos]) if pos>=0 else -1
                    times[name]+=time.monotonic()-t
                    success=pred>=0 and np.array_equal(oracle(x[:,24:],pred),y[24:])
                    rows.append([seed,k,ix,name,gold,pred,pos+1,int(success)])
        print('environment',seed,'elapsed',round(time.monotonic()-start,2),flush=True)
    with (OUT/'runs.csv').open('w',newline='') as h:
        w=csv.writer(h);w.writerow(['env','known','case','method','gold','selected','rank_or_0','all128']);w.writerows(rows)
    (OUT/'env.json').write_text(json.dumps(dict(seed=SEED,atoms=A,envs=envs,seconds=times,
                  version=[sys.version,np.__version__,sklearn.__version__],elapsed=time.monotonic()-start),indent=2))
    assert len(rows)==16*32*3*len(names)
    for k in (2,1,0):
        for name in names:
            rs=[x for x in rows if x[1]==k and x[3]==name]
            print(k,name,[sum(x[-1] and 0<x[-2]<=b for x in rs) for b in K])
if __name__=='__main__':experiment()
