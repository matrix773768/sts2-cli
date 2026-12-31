"""Same T comparison, identical 66 public streams. Retain all deterministic pairs too."""
from reveal_refresh import *
from duolive import op
from centre_report import best
from functools import lru_cache
@lru_cache(None)
def flags(u):
    t=op.word(u)
    return (t[-1][0]in 'RP',t[-1][0]=='R',t[-1][0]=='P','F'in t,'V'in t,any(v[0]=='B'for v in t))
TAGS=['active','shrug','pommel','inflame','impervious','bash']
def analyze(a):
    safe();f=QREF/f'{a}.npy'
    assert read(f.with_suffix('.ok'))['sha']==digest(f)
    next_cost=np.load(f)
    labels=['raw','first','hand','D21'];ctrl=[]
    for m in (['D21','D00','F00']if a in CELLS else ['D21']):
        p=locations(a,m)
        assert read(p.with_suffix('.ok'))['sha']==digest(p)
        v=np.load(p,mmap_mode='r')
        if m!='D21':v=v[:,:,2:];labels.append(m)
        ctrl.append(v)
    states,idx=cases(a);begin=0;noise=[];types0=[];weights=[]
    cost=collections.defaultdict(collections.Counter)
    methods=['T','optimal','direct','refresh','full','V4','R4','R12','R32','R66','C18','C66']
    optional=['refresh','full','V4','R4','R12','R32','R66','C18','C66']
    for j,seed,(_,_,lst,_)in load_q(a):
        z,s,_,V,opt,menu=states[j]
        old,words,proposal,members=idx[j]
        k=words.index(old);w=len(members)
        assert [v[0]for v in lst]==words
        end=begin+len(words)
        t=np.array([float(menu[u][1]-V)for u in words])
        direct=np.array([v[2]for v in lst]);full=np.array([v[3]for v in lst])
        h=next_cost[begin:end]
        raw=np.array([v[4]for v in lst],float)
        ctr=np.concatenate([v[begin:end]for v in ctrl],axis=2)
        corrected=np.concatenate([raw[...,None],raw[...,None]-ctr],axis=2)
        adj=corrected[:,:,3]
        mat=np.stack([h,full,adj[:,:4].mean(1),*[raw[:,:n].mean(1)for n in (4,12,32,66)],adj[:,:18].mean(1),adj.mean(1)])
        picks=[k,np.argmin(t),best(direct[None],k)[0],*best(mat,k)]
        b=t[picks[2]];c=t[picks[3]]
        for m,u in zip(methods,picks,strict=True):
            r=t[u]
            cost[m].update(dict(R=r*w,net=(t[k]-r)*w,versus_D=(b-r)*w,gain=max(0,b-r)*w,
               loss=max(0,r-b)*w,versus_H=(c-r)*w,Hgain=max(0,c-r)*w,Hloss=max(0,r-c)*w,edit=(u!=picks[2])*w))
        if len(words)>1:
            choose=[i for i in range(len(words))if i!=k]
            delta=corrected[choose]-corrected[k]
            var=delta.var(axis=1,ddof=1)
            truth0=full[choose]-full[k]
            errors=delta.mean(axis=1)-truth0[:,None]
            diff=np.column_stack([(v[choose]-v[k])-truth0 for v in (direct,h)])
            noise.append(np.concatenate([var,abs(errors),diff**2],axis=1))
            types0.extend([[p or q for p,q in zip(flags(words[i]),flags(old))]+[z<2,2<=z<5,z>=5,s[3]<3,all(s[0][1:3]),abs(t[k]-t[i])<1]for i in choose])
            weights.extend([w]*len(choose))
        begin=end
    assert len(next_cost)==begin
    g=np.stack(types0).astype(bool);q=np.concatenate(noise,axis=0);u=np.array(weights);rows0=[];c=len(labels)
    masks=[('all',np.ones(len(u),bool)),('no_draw',~g[:,0])]+list(zip(TAGS+['early','mid','late','after','double','gap1'],g.T))
    for key,m in masks:
        if not m.any():continue
        for k,v in enumerate(labels):
            vals=q[m];w=u[m];x=w@vals[:,k]
            rows0.append(dict(a=a,kind=key,mode=v,n=w.sum(),v=x,raw=w@vals[:,0],mae=w@vals[:,c+k],
                d2=w@vals[:,-2],h2=w@vals[:,-1],up=w@(vals[:,k]>vals[:,0]+1e-9),down=w@(vals[:,k]<vals[:,0]-1e-9)))
    print(a,begin,len(u),sum(weights),flush=True)
    return rows0,[dict(a=a,m=m,**{k:v/360 for k,v in r.items()}) for m,r in cost.items()]
def write_totals():
    moment=[];effects=[]
    for a in BATCH:
        v,r=analyze(a);moment+=v;effects+=r
    save(DOC/'PAIR-NOISE-BY-DECK.csv',moment);save(DOC/'PAIR-CHANGES-BY-DECK.csv',effects)
    out=[];choices=[]
    for group,grid in [('all',BATCH),('dev',CELLS),('extra',COHORT)]:
        for kind,mode in dict.fromkeys((v['kind'],v['mode'])for v in moment):
            if group!='dev'and mode in ['D00','F00']:continue
            subset=[r for r in moment if r['a']in grid and r['kind']==kind and r['mode']==mode]
            if not subset:continue
            s=lambda k:sum(v[k]for v in subset)
            n=s('n');ratio=s('v')/s('raw')if s('raw')else 1.
            out.append(dict(group=group,kind=kind,mode=mode,n=n,variance=s('v')/n,original=s('raw')/n,ratio=ratio,
               lower=s('down')/n,higher=s('up')/n,mae=s('mae')/n,rmse_D=(s('d2')/n)**.5,rmse_H=(s('h2')/n)**.5))
        for m in dict.fromkeys(v['m']for v in effects):
            sub=[v for v in effects if v['a']in grid and v['m']==m]
            choices.append(dict(group=group,m=m,**{k:mean(x[k]for x in sub)for k in sub[0]if k not in ('a','m')}))
    save(DOC/'PAIR-NOISE.csv',out);save(DOC/'PAIR-CHANGES.csv',choices)
    print(out[3]);print([(v['m'],round(v['R'],4))for v in choices[:12]])
if __name__=='__main__':write_totals()
