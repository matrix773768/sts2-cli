"""F12 event cones, within-contract partial orders and bound-head interventions."""
from frozen121 import *
SCALES=np.array([0,20,30,10,1,30,5])
def order(q):
    # Same observation, target, policy, depth, phase and stopping rule.
    # Event implications only, including equality between differently read objectives.
    n,k,_=q.shape
    links=[]
    for i in range(k):
        for j in range(k):
            if i==j:continue
            a,b=q[:,i],q[:,j]
            ok=(a[:,0]>0)&(b[:,0]>0)&(a[:,2]==b[:,2])&(a[:,8]==b[:,8])&(a[:,9]==b[:,9])&(a[:,12]==b[:,12])&(a[:,13]==b[:,13])
            if not ok.any():continue
            broad=[0,1,2,3,4,5,11,12,13,14,15]
            if i in broad and j in broad:
                ok &= (a[:,[5,6,7,10,11]]<=b[:,[5,6,7,10,11]]).all(1)
            elif (i,j) in [(6,7),(6,8),(6,9),(7,8),(7,9),(18,19)]:
                ok &= (a[:,14]==b[:,14])&(a[:,4]==b[:,4])
            elif {i,j}!={16,17}:continue
            if ok.any():links.append((i,j,ok))
    return links
def monotone(p,links):
    # Dykstra projection onto the halfspaces p_i >= p_j (unit weights).
    x=p.copy();r=np.zeros((len(links),len(x)))
    for _ in range(500):
        start=x.copy()
        for j,(a,b,mask)in enumerate(links):
            l=x[:,a]-r[j];h=x[:,b]+r[j]
            r[j]=np.maximum(h-l,0)*.5*mask
            x[:,a]=l+r[j];x[:,b]=h-r[j]
        if abs(start-x).max()<1.e-12 and max(((x[u,b]-x[u,a]).max()for a,b,u in links),default=0)<1e-10:return x
    raise ValueError('isotonic convergence')
def repair(raw,q,kind):
    s=raw.copy()
    if kind in ('iso','both'):s[:,:,0]=monotone(s[:,:,0],order(q))
    if kind in ('cone','both'):
        p,x,y=s.transpose(2,0,1)
        np.clip(p,0,1,out=p)
        binary=q[:,:,3]==4
        x[:]=np.where(p>0,np.maximum(0,x),0)
        x[binary]=np.minimum(p,x)[binary]
        floor=np.divide(x*x,p,where=p>0,out=np.zeros_like(x))
        y[:]=np.where(p>0,np.maximum(floor,y),0)
        y[binary]=np.minimum(y,x)[binary]
    assert np.isfinite(s).all()
    return s
def violations(s,q):
    p,x,y=s.transpose(2,0,1)
    ind=q[:,:,3]==4
    return np.maximum(0,np.stack((-p,p-1,-x,-y,x*x-p*y,(p==0)*(abs(x)+abs(y)),(x-p)*ind,(y-x)*ind),2))
def apply(m,d,v,kind):
    s=repair(v['f'],d['q'],kind)
    r=forward(m,d,s) if kind!='raw'else v
    assert np.max(abs(r['f']-v['f']))<1.e-8
    return s,r
def stats(keys,d,raw,s):
    q=d['q'];f=d['f'];unit=q[:,:,3].astype(int);k=SCALES[unit]
    scale=np.stack((np.ones_like(k),k,k*k),2)
    bad=violations(s*scale,q)
    errors=abs((s-f[:,:,:3])*scale)
    out=[];edges=[]
    for a,b,mask in order(q):
        m=mask&(f[:,a,3]>0)&(f[:,b,3]>0)
        assert np.all(f[m,a,0]>=f[m,b,0]),(a,b,np.where(m&(f[:,a,0]<f[:,b,0]))[0])
        delta=s[:,b,0]-s[:,a,0]
        edges.append([a,b,mask.sum(),(delta[mask]>1e-6).sum(),m.sum(),(delta[m]>1.e-6).sum(),np.maximum(0,delta[mask]).sum()])
    for phase in 'CDM':
        for fam in range(1,7):
            g=(q[:,:,0]==fam)&np.array([z[1]==phase for z in keys])[:,None]
            for u in np.unique(unit[g]):
                a=g&(unit==u);b=a&(f[:,:,3]>0);c=b&(f[:,:,4]>0)
                if not a.any():continue
                out.append(dict(phase=phase,family=fam,unit=int(u),n=a.sum(),bad=(bad[a]>1.e-6).any(1).sum(),
                    counts=(bad[a]>1.e-6).sum(0),maximum=bad[a].max(0),magnitude=bad[a].mean(0),
                    known=b.sum(),bounded=(b&~c).sum(),unknown=(a&~b).sum(),exact=c.sum(),
                    brier=np.mean(errors[b,0]**2) if b.any() else None,
                    mae=errors[c].mean(0)if c.any()else None,shift=abs((s-raw)*scale)[a].mean(0)))
    return out,edges
def run():
    guard()
    keys,d=fetch('value_dev');ids,u=fetch('ability_dev')
    exact={r['c']:r['truth']for r in read(F/'review/chance.gz')['start']}
    ey=[i for i,z in enumerate(ids)if z[1]=='C'and z[-1]in exact]
    print('exact matches',len(ey),flush=True)
    for tag in TAGS:
        t=time.monotonic()
        m,val,cap,err=cold(tag,d,u)
        hp=life(keys,d,val);out={}
        print(tag,max(err.values()),[(round(r['all']['mae'][4],3),round(r['all']['mae'][5],3))for r in hp],flush=True)
        for kind in ('raw','cone','iso','both'):
            s,r=apply(m,u,cap,kind)
            stats0,edges=stats(ids,u,cap['f'],s)
            if kind=='raw'and tag==KB:assert next(x for x in edges if x[:2]==[6,7])[4:6]==[531,95]
            if kind=='both':assert not sum(x['bad']for x in stats0)and not sum(x[3]for x in edges)
            _,b=apply(m,d,val,kind)
            y=d['y'].astype(float)*80
            diff=b['mu'][:,0]*80
            use=np.array([k[1]!='T'for k in keys])
            col=columns(keys,diff[:,None],y)
            a=np.array([exact[ids[i][-1]]for i in ey])
            unit=SCALES[u['q'][ey,:,3].astype(int)]
            pred=s[ey]*np.stack((np.ones_like(unit),unit,unit**2),2)
            out[kind]=dict(f=s,groups=stats0,edges=edges,bound=r['bound'],process=r['z'],hp=r['mu'][:,0]*80,
                value=diff[use],mae=abs(diff[use]-y[use]).mean(),unchanged=(abs(diff[use]-val['mu'][use,0]*80)<.0002).sum(),
                gap=gap_summary(col),exact=dict(index=ey,truth=a,err=pred-a)if ey else None)
            if tag==KB:print(kind,sum(x['bad']for x in stats0),sum(x[3]for x in edges),out[kind]['mae'],out[kind]['gap']['per_root'],flush=True)
        save(W/f'frozen/{tag}.gz',dict(check=err,seconds=time.monotonic()-t,life=hp,arms=out))
if __name__=='__main__':run()
