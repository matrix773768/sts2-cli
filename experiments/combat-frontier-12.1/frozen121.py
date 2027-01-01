"""Frozen F12 replay. No answers enter the forward or deterministic fixes."""
from lab121 import *
import numpy as np
from observe121 import books
from native12 import Probe
import evidence12 as ev
import net12 as net
import torch
TAGS=(KB,'K0_120_full','KA_120_full','KB_121_full','KB_122_full','noP4_120_full')
def fetch(name):
    d=F/f'inputs/{name}'
    return read(d/'keys.gz'),{p.stem:np.load(p,allow_pickle=False)for p in d.glob('*.npy')}
def ci(xs,ds):
    if not len(xs):return None
    x=np.asarray(xs,float)
    d,i=np.unique(ds,return_inverse=True)
    a=np.bincount(i,weights=x);b=np.bincount(i)
    h=np.random.default_rng(121).integers(len(d),size=(10000,len(d)))
    boot=a[h].sum(1)/b[h].sum(1)
    loo=(a.sum()-a)/(len(x)-b) if len(d)>1 else np.array([x.mean()])
    return [len(x),len(d),x.mean(),*np.quantile(boot,[.025,.975]),loo.min(),loo.max()]
def audit_ledger():
    t=time.monotonic()
    keys,d=fetch('value_dev');lines=[];ids={tuple(x):i for i,x in enumerate(keys)}
    assert len(ids)==len(keys)
    with closing(Probe())as pr:
        for label in ('N','S','G'):
            for p in sorted((old.W/f'native/{label}/dev').glob('*.gz')):
                v=read(p);k=v['id']
                for z in v['rows']:
                    fork=None if z['key']is None else [v['step'],z['key']]
                    x=pr(k,z['tape'],fork=fork,trace=True)
                    assert x.get('end')==z['end'],(k,fork,x.get('error'))
                    aa=list(books(dict(x,trail=x['trail'][v['step'] or 0:])));assert len(aa)==len(z['cuts']),(k,v['step'],len(aa),len(z['cuts']))
                    for j,(board,path) in enumerate(aa):
                        index=ids[k,'G'if label=='G'else 'N',v['donor'],v['root'],z['a'],z['u'],j,sig(board)]
                        raw=d['stage'][index][:,[0,1,2,3,11]]*[25,15,80,1,60]
                        assert abs(d['z'][index,0]*80-board['hp'])<2e-5
                        assert abs(d['y'][index]*80-x['end'])<2e-5 and np.abs(raw-path).max()<2e-5
                        lines.append([index,board['hp'],path,sig(x['trail']),fork])
    assert sorted(x[0]for x in lines)==[i for i,r in enumerate(keys)if r[1]!='T']
    print('ledger',len(lines),len({k[0]for k in keys if k[1]=='N'}),time.monotonic()-t,flush=True)
    save(W/'frozen/ledger.gz',sorted(lines))
@torch.inference_mode()
def forward(m,d,override=None):
    acc=defaultdict(list)
    for i in range(0,len(d['q']),64):
        s=slice(i,i+64)
        x=net.tensors(*(d[k][s]for k in ('x','z','q')))
        out=m(*x,override=None if override is None else torch.from_numpy(override[s].astype(np.float32)))
        for k in ('mu','z','f','var','target','bound'):acc[k].append(out[k].numpy())
    return {k:np.concatenate(v).astype(float) for k,v in acc.items()}
def cold(tag,d,u):
    m=ev.load(tag);val=forward(m,d);cap=forward(m,u)
    ref=read(F/f'review/outputs/{tag}.gz')
    errors={k:np.max(abs((cap if k=='f'else val)[k]-a)) for k,a in ref.items()}
    assert max(errors.values())*80<.0002,errors
    return m,val,cap,errors
def swaps(d,v,j):
    h0=d['z'][:,0].astype(float)*80
    z=v['z'][:,j]
    a,r,h,u=(z[:,k]*s for k,s in [(0,25),(1,15),(2,80),(11,60)])
    recon=h0-a+r
    return np.stack((v['mu'][:,0]*80,h+u,recon+u,h0,h,recon,a,r,u),1)
def columns(keys,prices,y):
    by=defaultdict(dict)
    for i,row in enumerate(keys):
        if row[1]=='G'and row[6]==0:by[row[3],row[5]][row[4]]=i
    out=[]
    for (root,w),group in sorted(by.items()):
        assert len(group)==2
        a,b=[group[i]for i in sorted(group)]
        out.append([root,keys[a][2],w,y[a]-y[b],prices[a]-prices[b]])
    return out
def gap_summary(out):
    gr=defaultdict(list)
    for root,d,w,t,x in out:gr[root,d].append(np.r_[t,x])
    def stats0(a):
        t=a[:,0:1];v=a[:,1:]
        return dict(n=len(a),mae=abs(v-t).mean(0),bias=(v-t).mean(0),hit=((t*v)>0).sum(0),reverse=((t*v)<0).sum(0),zero=int((t==0).sum()))
    return dict(per_column=stats0(np.array([row for a in gr.values()for row in a])),per_root=stats0(np.array([np.mean(a,0)for a in gr.values()])))
def life(keys,d,v):
    kept=np.array([r[1]!='T'for r in keys])
    y=d['y'].astype(float)*80;result=[]
    for j in range(3):
        ok=kept & np.all(d['zm'][:,j,[0,1,2,11]]>0,axis=1)
        assert np.sum(ok)==700
        p=swaps(d,v,j)
        a,r,h,live,u=(d['stage'][:,j,k].astype(float)*s for k,s in [(0,25),(1,15),(2,80),(3,1),(11,60)])
        dst=np.stack([y]*4+[h,h,a,r,u],1);err=p-dst
        assert abs((p[:,3]-a+r-h)[ok]).max()<2.e-5
        bound=abs(err[:,6])+abs(err[:,7])
        assert np.max((abs(err[:,5])-bound)[ok])<2.e-5
        def sub(mask):
            x=err[mask]
            return dict(n=len(x),mae=abs(x).mean(0),bias=x.mean(0),delta=(abs(x)-abs(x[:,:1])).mean(0),
                bound=bound[mask].mean(),cancel=[int((x[:,i]*x[:,8]<0).sum())for i in (4,5)],
                amplify=[int((x[:,i]*x[:,8]>0).sum())for i in (4,5)])
        result.append(dict(all=sub(ok),early=sub(ok&(live==0)),alive=sub(ok&(live==1)),
            gaps=gap_summary(columns(keys,p,y)),raw=p[ok]))
    return result
if __name__=='__main__':audit_ledger()
