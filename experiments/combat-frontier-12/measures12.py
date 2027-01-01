"""Long-form, mechanical interfaces for the supplied verifier."""
from lab12 import *
import numpy as np
def table(name,rs):
    rs=list(rs)
    out=io.StringIO(newline='')
    w=csv.DictWriter(out,list(rs[0]),lineterminator='\n')
    w.writeheader();w.writerows(rs);put(W/(name+'.csv'),out.getvalue().encode())
def pct(x):
    return np.asarray(np.quantile(x,[.025,.975]),float).tolist()
def stats(vals):
    if not len(vals):return None
    z=np.array(vals,dtype=float)
    return [len(z),float(z.mean()),*np.quantile(z,[.5,.95]).tolist(),float(z.max())]
def interval(v,cluster,n=10000,seed=12021):
    if not len(v):return None
    d,j=np.unique(cluster,return_inverse=True)
    h=np.random.default_rng(seed).integers(len(d),size=(n,len(d)))
    s=np.bincount(j,weights=v);l=np.bincount(j)
    return [float(np.mean(v)),*pct(s[h].sum(1)/l[h].sum(1))]
def code(b):return hashlib.sha256(orjson.dumps(b,option=orjson.OPT_SORT_KEYS)).hexdigest()
def projections(x,z):
    # Fixed question head. Same raw input statistics, no question-dependent readout.
    reg=np.stack([(np.clip(x[:,:,2],0,8)*(x[:,:,1]==j))for j in range(1,14)],1)
    e=np.einsum('brn,bnf->brf',reg,x[:,:,[4,6,7,8,9,10,11,12,13]]).reshape(len(x),-1)
    return np.c_[np.ones(len(z)),np.clip(z,-5,5),e*.125].astype(float)
def predictions():
    src={};heads={};dec={};counts={}
    for g in ('train','dev'):
        d=W/f'inputs/ability_{g}'
        load=lambda n:np.load(d/f'{n}.npy',mmap_mode='r')
        keys=read(d/'keys.gz');f=load('f');q=load('q')
        k=np.array([{'C':0,'D':1,'M':2}[r[1]]for r in keys])
        z=load('z')
        h=np.column_stack((projections(load('x'),z),k==0,k==2))
        strata=k*6+np.minimum(5,np.maximum(0,np.floor(z[:,10]*3))).astype(int)
        if g=='train':
            for i in range(23):
                for j in (0,1):
                    use=f[:,i,3+int(j>0)]>0
                    if j:use=use&(f[:,i,0]>0)
                    y=f[use,i,j]
                    A=h[use]
                    reg=np.eye(A.shape[1])*4;reg[0,0]=1e-4
                    heads[i,j]=np.linalg.solve(A.T@A+reg,A.T@y)
                    dec[i,j]={u:float(y[strata[use]==u].mean())for u in set(strata[use])}
                    dec[i,j][-1]=float(y.mean())
        else:
            base=np.zeros(f.shape[:2]+(2,),float)
            fixed=base.copy()
            for (i,j),coef in heads.items():
                lookup=dec[i,j]
                base[:,i,j]=[lookup.get(s,lookup[-1])for s in strata]
                fixed[:,i,j]=h@coef
            fixed[:,:,0]=np.clip(fixed[:,:,0],0,1)
            ours=np.array(read(W/'review/outputs/KB_120_full.gz')['f'],float)
            ours[:,:,1]/=np.maximum(.05,ours[:,:,0])
            return keys,q,f,dict(dec=base,heads=fixed,ours=ours)
def family():
    primary=[0,3,6,12,16,18]
    u=read(W/'models/KB_120_full/used.gz')
    used={i for g,i,n in u['aux']if g=='A' and n>0}
    live={}
    for v in read(W/'trace/uses.gz')['records']:
        for j,(dep,bs,vals)in enumerate(v['record']['addr']):
            for i,k in enumerate(bs):live[k]=[v['r']['id'],j,dep,i,vals[i]]
    index={};seen=set();hist=[];out=[];link=[];eligible=set()
    for group in ('train','dev'):
        d=W/f'inputs/ability_{group}'
        key=read(d/'keys.gz');gold=np.load(d/'f.npy');qs=np.load(d/'q.npy')
        joins={}
        for p in sorted((W/f'natural/{group}').glob('*')):
            for s in read(p)['records']:joins[sig(s['nodes'][0]['b'])]=code(s['c'])
        for i,(battle,stage,donor,root,step,bid)in enumerate(key):
            if stage=='C':continue
            if bid in seen:continue
            seen.add(bid)
            for j,ix in enumerate(primary):
                assert j+1==qs[i,ix,0]
                good=int(gold[i,ix,3]);yes=int(gold[i,ix,0])if good else '?'
                online=group=='dev'and stage=='D'and joins[root]in live
                row=dict(family='Q'+str(j+1),split=group,donor=donor,state=bid,valid=good,feasible=yes,
                    witness=int(yes==1),train_used=int(group=='train'and i in used and good),eval_used=int(group=='dev'and good),
                    online_used=int(online and good),idx=i,slot=ix,stage=stage,battle=battle,step=step)
                out.append(row)
                if online:link.append([bid,j+1,joins[root],live[joins[root]],ix])
    for group in ('train','dev'):
        for j in range(1,7):
            r=[v for v in out if v['family']=='Q'+str(j)and v['split']==group]
            hist.append([group,j,len(r),len(set(x['donor']for x in r)),sum(x['valid']for x in r),sum(x['witness']for x in r),sum(x['train_used']for x in r),sum(x['online_used']for x in r)])
    print(hist,flush=True)
    keys,q,f,pp=predictions()
    scales=np.array([0,20,30,10,1,30,5])[q[:,:,3].astype(int)]
    ans={}
    for group in ('C','D','M','all'):
        mask=np.array([group in ('all',r[1])for r in keys])[:,None]
        for j in range(1,7):
            use=(q[:,:,0]==j)&(f[:,:,3]>0)&mask
            ok=use&(f[:,:,4]>0)&(f[:,:,0]>0)
            yy=f[:,:,0][use]
            record={}
            for name,arr in pp.items():
                y=arr[:,:,0][use];err=abs(arr[:,:,1]-f[:,:,1])*scales
                bins=np.clip((y*5).astype(int),0,4)
                record[name]=[float(((y-yy)**2).mean()),int(((y>=.5)&(yy==0)).sum()),int(((y<.5)&(yy==1)).sum()),
                    [[int(sum(bins==k)),float(y[bins==k].mean()),float(yy[bins==k].mean())]if (bins==k).any()else [0] for k in range(5)],
                    stats(err[ok])]
            ans[group+str(j)]=dict(n=len(yy),rate=float(yy.mean()),unknown=int(((q[:,:,0]==j)&mask&~use).sum()),metrics=record)
    monotone={}
    for i,j in [(0,1),(0,2),(6,7),(7,8),(11,12),(11,13),(12,14),(13,14),(11,15),(18,19)]:
        keep=f[:,i,3]*f[:,j,3]>0
        assert (f[keep,i,0]>=f[keep,j,0]).all()
        monotone[str((i,j))]=[int(keep.sum()),*[int((a[keep,i,0]+1e-6<a[keep,j,0]).sum())for a in pp.values()]]
    print('Brier',[(j,*(round(r[0],4)for r in ans['C'+str(j)]['metrics'].values())) for j in range(1,7)])
    save(W/'review/families.gz',dict(rows=hist,live=link,statistics=ans,monotonicity=monotone))
    table('families',out);table('training',read(W/'review/training.json'))
if __name__=='__main__':globals()[sys.argv[1]]()
