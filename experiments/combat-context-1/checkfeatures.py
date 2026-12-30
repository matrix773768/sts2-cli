"""Independent 68-value audit using explicit multisets and normalized vector weights."""
import math
from collections import Counter
import numpy as np

def same(m,n):
    tag=m[1].split('/')[0]
    if tag in ('choice','potion','end',''):base=.32*(m[1]==n[1])
    elif m[1]==n[1]:base=1.
    else:base=.7*(tag==n[1].split('/')[0])
    return base+.12*(m[4]==n[4])+.08*(m[5]==n[5])+.08*(len(m[0])==len(n[0]))

def context(t,j,src):
    x=np.array(t['pub']['x'],dtype=float)
    h=Counter(map(tuple,t['pub']['h']))
    menu=t['menu'];first=t['first'];m=menu[j];b=t['base']
    gaps=np.array([v[2]-b for v in menu])
    alt=min([50]+[v for i,v in enumerate(gaps)if i!=first])
    parts=[x/np.array([80,3,15,20,100,3,22,18,2,2,3,5,4,6,10,3,10]),
        [b/50,(b-x[0])/40,max(x[3]-x[2],0)/15,(x[4]-x[6])/50,len(menu)/5,
         alt/10,t['via']/12,gaps[j]/12,j==first,len(m[0])/4,*m[3:6],m[6]/10,
         m[1].split('/')[0]=='choice',m[1].split('/')[0]==menu[first][1].split('/')[0]]]
    if not src:return np.clip(np.r_[np.concatenate(parts),np.zeros(35)],-4,4)
    B=np.array([s['base']for s in src])
    D=np.array([s['deep']for s in src])-B
    parts.append([math.log1p(len(B))/2,B.mean()/50,D.mean()/20,(b-B.mean())/10,(D.mean()+(B.mean()-b)/2)/14])
    weights=[];cov=[];summaries=[]
    for s in src:
        other=Counter(map(tuple,s['pub']['h']))
        overlap=sum((h&other).values())/max(1,sum(h.values()),sum(other.values()))
        y=np.array(s['pub']['x'],dtype=float)
        distance=(np.abs(x-y)[[1,2,3,4,6,7,8,9,10]]/np.array([2,10,10,40,14,10,1.5,1.5,2])).sum()
        items=s['menu'];old=s['first'];new=s['chosen']
        sim=np.array([same(m,i)for i in items])
        weights.append(math.exp(4*(overlap-1)+sim[old]-.5*distance))
        cov.append([overlap,sim[old],distance/6,(s['base']-B.mean())/12,*((y[6:9]-x[6:9])/[18,14,2])])
        after=np.array(s['bills'])-s['deep']
        before=np.array([z[2]for z in items])-s['base']
        change=after-before
        rel=change-after[old]
        correction=np.array(s['bills'])-np.array([z[2]for z in items])-D.mean()
        ids=np.arange(len(items))
        mat=np.stack([correction,after,before,ids==old,ids==new,rel,change,rel< -2,rel>2])
        row=np.average(mat,axis=1,weights=np.exp(3*sim-np.abs(before-gaps[j])/16))
        summaries.append([after[old]/10,new!=old,sim[new],same(menu[first],items[new]),*(row[:3]/10),*row[3:5],
            (s['bills'][old]-s['base']-D.mean())/12,len(items)==1,*(row[5:7]/10),*row[7:],
            (before[new]+after[old])/10,(sim[new]-sim[old])*after[old]/10])
    center=D-D.mean()
    error=center+(B-B.mean())/2
    w=np.array(weights)/sum(weights)
    parts.extend([np.array(cov).T@error/(5*len(src)),[np.abs(center).mean()/10,np.abs(error).mean()/10,
        w@center/10,w@error/10,(w@B-B.mean())/10,w@w],np.average(summaries,axis=0,weights=np.sqrt(w))])
    z=np.concatenate(parts)
    assert len(z)==68 and np.isfinite(z).all()
    return np.clip(z,-4,4)

def match(pairs,X):
    ref=np.stack([context(t,j,s)for s,ts in pairs for t in ts for j in range(len(t['menu']))])
    assert X.shape==ref.shape
    error=np.abs(X-ref)
    assert np.max(error)<1.e-5,(np.unravel_index(np.argmax(error),error.shape),np.max(error))
    return float(error.max())
