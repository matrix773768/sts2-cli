"""Paired inference. Resample all original donor identities, including unchanged battles."""
from enroll import *
from scope_read import recv
import numpy as np
PAIRS=[(m,'T')for m in ARMS if m!='T']+[(m,'plain')for m in MODES if m!='plain']+[('own','shared'),('own','pool'),('own','flat'),('pool','flat'),('T','P'),('own','P')]
def weights(pop):
    u=[r['i']for r in pop];ids=sorted(set(u))
    v=np.random.default_rng(624177).multinomial(len(ids),np.ones(len(ids))/len(ids),size=9999)
    w=v[:,[ids.index(z)for z in u]]
    return w/w.sum(axis=1)[:,None]
def estimate(x,boots):
    return (np.mean(x),*np.quantile(boots@x,[.025,.975]))
def paired(pop,fields,m,b,boots):
    r=dict(arm=m,base=b,n=len(pop))
    for k,z in fields.items():
        d=z[m]-z[b]
        r[k],r[k+'_lo'],r[k+'_hi']=estimate(d,boots)
    x=fields['hp'][m]-fields['hp'][b];w=fields['win'][m]-fields['win'][b]
    ids=np.array([r['i']for r in pop])
    group={i:float(x[ids==i].sum())for i in sorted(set(ids))}
    top=max(group,key=group.get)
    r.update(positive=sum(x>0),negative=sum(x<0),gain=x[x>0].sum(),loss=-x[x<0].sum(),
        saved=np.maximum(w,0).sum(),lost=np.maximum(-w,0).sum(),worst=x.min(),jmin=x.argmin(),
        best=x.max(),jmax=x.argmax(),donor=top,mass=group[top],drop=x[ids!=top].mean(),
        small=min(x[ids!=i].mean()for i in group),large=max(x[ids!=i].mean()for i in group))
    return r
def metrics(group):
    pop=roster(group);w=weights(pop)
    rec={(int(v['j']),v['m']):v for v in rows(DOC/(group.upper()+'-VERIFIED.csv'))}
    assert len(rec)==len(pop)*len(ARMS)==735
    for (j,m),v in rec.items():
        assert int(v['i'])==pop[j]['i']and v['sha']==digest(OUT/answer(group,j,m))
        if not int(v['accept'])and m in MODES:
            assert v['hp']==rec[j,'T']['hp']and v['win']==rec[j,'T']['win']
    def col(m,k):return np.array([float(rec[j,m][k])for j in range(len(pop))])
    fields={k:{m:col(m,k)for m in ARMS}for k in ('hp','win','drink','paid','turn')}
    prefix=group.upper()+'-'
    out=[paired(pop,fields,m,b,w)for m,b in PAIRS]
    save(DOC/(prefix+'EFFECTS.csv'),out)
    sections=[]
    classes=list(dict.fromkeys(r['cell']for r in pop))
    for k in ['all']+classes:
        mask=np.array([k in ('all',r['cell'])for r in pop])
        for m in ARMS:
            delta=(fields['hp'][m]-fields['hp']['T'])[mask]
            net=(fields['win'][m]-fields['win']['T'])[mask]
            cols='win drink paid moves steps decisions calls words extended extra sites nom gap accept alert cross quotes raised lowered focus mapped surfaces adjusted'.split()
            sections.append(dict(group=k,arm=m,n=mask.sum(),hp=fields['hp'][m][mask].mean(),delta=delta.mean(),
                total=delta.sum(),saved=sum(net>0),lost=sum(net<0),net=sum(net),**{u:int(col(m,u)[mask].sum())for u in cols}))
    save(DOC/(prefix+'-ROOMS.csv'.lstrip('-')),sections)
    timing=[]
    for m in ARMS:
        x=col(m,'wall');c=col(m,'cpu');p=col('P','wall');t=col('T','wall')
        timing.append(dict(arm=m,wall=x.sum(),cpu=c.sum(),restore=col(m,'restore').sum(),proof=col(m,'proof').sum(),
           relative_P=x.sum()/p.sum(),relative_T=x.sum()/t.sum(),cpu_P=c.sum()/col('P','cpu').sum(),cpu_T=c.sum()/col('T','cpu').sum(),
           worst_P=(x/p).max(),worst_T=(x/t).max(),worst_j=(x/p).argmax(),over20=sum(x>20*p),p50=np.median(x),
           p95=np.quantile(x,.95),p100=x.max()))
    save(DOC/(prefix+'TIME.csv'),timing)
    print(group,[(v['arm'],v['base'],round(v['hp'],3),round(v['hp_lo'],3),round(v['hp_hi'],3),v['saved'],v['lost'])for v in out])
    print([(v['arm'],round(v['relative_P'],2),round(v['worst_P'],2),v['over20'])for v in timing])
def values(label,n=0):
    spec=data('recheck/'+label+'.gz');n=n or spec['n']
    assert n in [12,24,48,96]and n<=spec['n']
    assert spec['cases']==collect(label,'native',105)
    pop=roster('native');boots=weights(pop)
    shape=(len(pop),n)
    fields={k:{m:np.zeros(shape)for m in ['T']+MODES}for k in ['hp','win','drink','paid']}
    visited=set();detail=[]
    for j,g in enumerate(spec['cases']):
        worlds=[recv(label,spec,j,k)['runs']for k in range(n)]
        u=g['j'];r=pop[u];t=data(answer('native',u,'T'))['result']
        for m,ix in g['methods'].items():
            assert (m,u)not in visited;visited.add((m,u))
            y=data(answer('native',u,m))['result'];p=point(y,g['at'])['resource']
            assert int(p['status']=='changed')==int(label=='final')
            q=dict(arm=m,j=u,donor=r['i'],at=g['at'],turn=g['turn'],cell=r['cell'],index=ix,
                pil=p['gain'][p['indices'].index(p['challenger'])-1][0],confirm=p['outcome'][0],choice=p['outcome'][2],
                actual=y['settled']-t['settled'] if label=='final'else '')
            for k,f in fields.items():
                val=lambda z:float(z['settled'if k=='hp'else 'won'if k=='win'else k])
                v=np.array([val(s[ix])-val(s[0])for s in worlds]);f[m][u]=v
                q[k]=v.mean();q[k+'_se']=v.std(ddof=1)/n**.5
            q['utility']=q['hp']+22*q['win'];q['reversed']=int((q['utility']<0)==(label=='final')and q['utility']!=0)
            detail.append(q)
    means={k:{m:u.mean(axis=1)for m,u in f.items()}for k,f in fields.items()}
    out=[]
    for m,b in PAIRS:
        if 'P'in (m,b):continue
        q=paired(pop,means,m,b,boots)
        delta=(fields['hp'][m]-fields['hp'][b])
        q.update(worlds=n,changed=sum((m,j)in visited for j in range(105)),relevant=sum((m,j)in visited or(b,j)in visited for j in range(105)),
            se_column=delta.mean(axis=0).std(ddof=1)/n**.5,se_independent=np.linalg.norm(delta.std(axis=1,ddof=1))/(n**.5*105),
            half_a=delta[:,:n//2].mean(),half_b=delta[:,n//2:].mean())
        out.append(q)
    base=label.upper()+'-'+str(n)
    if detail:save(DOC/(base+'-SITES.csv'),detail)
    save(DOC/(base+'-EFFECTS.csv'),out)
    print(label,n,len(detail),[(v['arm'],v['base'],round(v['hp'],3),round(v['hp_lo'],3),round(v['hp_hi'],3))for v in out[:6]])
if __name__=='__main__':
    if sys.argv[1]in ('native','repeat'):metrics(sys.argv[1])
    else:values(sys.argv[1],*map(int,sys.argv[2:]))
