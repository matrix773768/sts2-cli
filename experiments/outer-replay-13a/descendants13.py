"""Within-root statistics. Keep paths, equivalence classes and diagnostic panels separate."""
from statistics13a import *
def topology(row):
    bags=[Counter(row['permanent'][i][v] for i,v in enumerate(path) if v!=3) for path in MOVES]
    fp=np.array(row['endpoints'])
    i,j=np.triu_indices(64,1)
    d=(MOVES[i]!=MOVES[j]).sum(1)
    lhs=np.array([sum((bags[u]-bags[v]).values()) for u,v in zip(i,j)])
    rhs=np.array([sum((bags[v]-bags[u]).values()) for u,v in zip(i,j)])
    dist=np.maximum(lhs,rhs)
    assert np.array_equal(dist==0,fp[i]==fp[j]) and np.all(dist<=d)
    assert list(np.bincount(d))==[0,288,864,864]
    unique,ids=np.unique(fp,return_inverse=True)
    ids=ids.reshape(-1)
    return d,dist,lhs+rhs,ids
def spread(v):
    return np.broadcast_to(v,(2,7,3))
def evaluate_root(y,h,p):
    # enemy, fold, path and enemy, model, init, path
    a,b=[t[:,None,None,:] for t in y.transpose(1,0,2)]
    mid=(a+b)/2
    r=p-a;s=p-b
    common=r.mean(-1)*s.mean(-1)
    local=((r-r.mean(-1,keepdims=True))*(s-s.mean(-1,keepdims=True))).mean(-1)
    total=(r*s).mean(-1)
    np.testing.assert_allclose(common+local,total,atol=1e-10)
    idx=p.argmin(-1)[...,None]
    def pick(x):return np.take_along_axis(x,idx,axis=-1)[...,0]
    dead=h.mean(1)[:,None,None,:]
    return dict(mse=total,common=common,local=local,bias=(p-mid).mean(-1),
        uniform=spread(mid.mean(-1)),death=spread(dead.mean(-1)),
        all_die=spread((dead==1).mean(-1)),noise=spread((((a-b)/2)**2).mean(-1)),
        x_hp=mid.mean(-1)-pick(mid),x_dead_pp=100*(dead.mean(-1)-pick(dead)),
        variation=spread(((a-a.mean(-1,keepdims=True))*(b-b.mean(-1,keepdims=True))).mean(-1)))
def contrasts(p,y,bins,store):
    i,j=np.triu_indices(y.shape[-1],1)
    diff=y[...,i]-y[...,j]
    a,b=[t[:,None,None,:] for t in diff.transpose(1,0,2)]
    mid=(a+b)/2
    u=p[...,i]-p[...,j]
    fields=dict(gap_mse=(u-a)*(u-b),signal=a*b,rank=signed(u,mid),
        repeat=signed(a,b),hp=.5*np.sign(u)*mid,
        predicted_tie=(u==0),tie=(mid==0),gap_sd2=u*u,abs_observed=np.abs(mid))
    for label,ok in bins.items():
        k=ok.sum()
        if k:
            store[label]={name:spread(v[...,ok].mean(-1)) for name,v in fields.items()}
            store[label]['pairs']=spread(k)
def inspect_root(row,obs,v):
    # obs[enemy,fold,path,key,net/dead]
    d,dist,l1,ids=topology(row)
    stats={};choices={}
    y,h=obs.mean(3).transpose(3,0,1,2)
    p=v[...,20:]
    kinds=np.unique(ids)
    same=[];maxgap=[]
    for k in kinds:
        if (ids==k).sum()>1:
            same.append(np.ptp(obs[...,0][:,:,ids==k],axis=2))
            maxgap.append(np.ptp(p[...,ids==k],axis=3))
    agg=dict(unique=len(kinds),equivalent=int(sum(dist==0)),max_score_spread=float(np.max(maxgap)) if same else 0,
           max_same_key_loss_spread=float(np.max(same)) if same else 0)
    stats['paths']=evaluate_root(y,h,p)
    i,j=np.triu_indices(64,1)
    size=(MOVES!=3).sum(1)
    fixed=(size[i]==size[j])&(dist>0)
    bins=dict(all=d>0,distinct=dist>0,fixed_size=fixed)
    for k in [1,2,3]:
        bins['fixed_edit'+str(k)]=fixed&(dist==k)
    for key,z in [('d',d),('edit',dist),('l1',l1)]:
        for k in np.unique(z):bins[key+str(k)]=z==k
    contrasts(p,y,bins,stats)
    def group(x):return np.stack([x[...,ids==k].mean(-1) for k in kinds],-1)
    # Order classes by the earliest path so tied scores have the same stable precedence.
    sort=np.argsort([np.flatnonzero(ids==k)[0] for k in kinds])
    yp,hp,pp=(group(x)[...,sort] for x in [y,h,p])
    stats['classes']=evaluate_root(yp,hp,pp)
    contrasts(pp,yp,dict(unique=np.ones(len(kinds)*(len(kinds)-1)//2,bool)),stats)
    for mode,idx in choose(v).items():
        reference=np.stack([y,h*100],-1).mean(1)
        picked=reference[np.arange(2)[:,None,None],idx]
        uniform=reference.mean(1)[:,None,None]
        hist=reference[:,row['history']][:,None,None]
        choices[mode]=dict(loss=picked[...,0],death_pct=picked[...,1],uniform_hp=(uniform-picked)[...,0],
                           history_hp=(hist-picked)[...,0],uniform_dead_pp=(uniform-picked)[...,1],
                           history_dead_pp=(hist-picked)[...,1],path=idx)
    for m,t in choices.items():
        for alt,c in choices.items():
            if m==alt:continue
            t['vs_'+alt]=c['loss']-t['loss']
            t['changed_'+alt]=(t['path']!=c['path']).astype(float)
        t['vs_V7']=t['loss'][:,:1]-t['loss']
        t['dead_vs_V7']=t['death_pct'][:,:1]-t['death_pct']
        t['changed_V7']=(t['path']!=t['path'][:,:1]).astype(float)
    np.testing.assert_allclose(choices['X']['uniform_hp'],stats['paths']['x_hp'])
    return stats,choices,agg,Counter(zip(d,dist,l1))
def longrow(meta,fields,ix):
    return dict(meta,**{k:v[ix] for k,v in fields.items()})
LOWER={'mse','common','local','gap_mse'}
def collect(n,meta,name,z,kind,outputs):
    avail=[i for i,v in enumerate(z) if name in v]
    fields=[k for k in z[avail[0]][name] if k!='path']
    # Small disjoint act cuts and enemy cuts, in addition to the full panel.
    for act in [0,1,2]:
        ii=[k for k in avail if not act or meta[k]['act']==act]
        if not ii:continue
        x=np.array([[z[i][name][k] for k in fields] for i in ii])
        boot=weights(len(ii))
        for target,filt in [('both',slice(None)),('elite',slice(0,1)),('boss',slice(1,2))]:
            m=x[:,:,filt].mean(2)
            means=m.mean(0)
            init=[dict(panel=n,scope='all' if not act else 'A'+str(act),target=target,
                       bucket=name,worlds=len(ii),model=a) for a in ARMS]
            if not act and name in ['M','X','G','paths','classes','all','d1','d2','d3','edit1','edit2','edit3','unique']:
                for a,row in enumerate(init):
                    for b,seed in enumerate(INITS):
                        outputs['tree_init'].append(dict(row,init=seed,**dict(zip(fields,means[:,a,b]))))
            avg=m.mean(-1)
            point=avg.mean(0)
            sampled=evaluate(boot,avg)
            lo,hi=interval(sampled)
            dlo,dhi=interval(sampled-sampled[:,:,:1])
            for a,row in enumerate(init):
                for k,key in enumerate(fields):
                    center=point[k,a]
                    row[key]=center
                    if key=='mse':row['rmse']=rmse(center)
                    if key=='pairs':
                        row['total_pairs']=round(center*len(ii))
                        continue
                    if key in ['noise','abs_observed','gap_sd2','predicted_tie','changed_V7','changed_M','changed_X','changed_G']:continue
                    row[key+'_lo']=lo[k,a] if len(ii)>1 else None
                    row[key+'_hi']=hi[k,a] if len(ii)>1 else None
                    if key in LOWER or key in ['rank','hp','x_hp','uniform_hp']:
                        diff=point[k,a]-point[k,0]
                        gain=(-diff,-dhi[k,a],-dlo[k,a]) if key in LOWER else (diff,dlo[k,a],dhi[k,a])
                        col=key+'_gain'
                        row.update({col:gain[0],col+'_lo':gain[1] if len(ii)>1 else None,col+'_hi':gain[2] if len(ii)>1 else None})
                outputs[kind].append(row)
def panel(n,outputs):
    meta=read(OUT/f'inputs{n}.json.gz')
    z=load(OUT/f'observed{n}.npz')
    assert list(z['world'])==[t['seed'] for t in meta]
    p=load(OUT/f'scores{n}.npz')['prediction']
    obs=np.stack([z['loss'],z['dead']],-1)
    stats=[];methods=[];ordered_rows=[]
    for i in np.argsort(z['world']):
        row=meta[i];ordered_rows.append(row)
        s,c,agg,hist=inspect_root(row,obs[i],p[i])
        stats.append(s);methods.append(c)
        key=dict(panel=n,seed=row['seed'],act=row['act'],floor=row['floor'],cap=row['cap'],size=row['size'])
        outputs['duplicates'].append(dict(key,**agg))
        for (d,e,l),size in sorted(hist.items()):
            outputs['distances'].append(dict(key,d=d,edit=e,l1=l,pairs=size))
        for j,enemy in enumerate(row['enemies']):
            for a,arm in enumerate(ARMS):
                cells=dict(key,target=['elite','boss'][j],enemy=enemy,model=arm)
                for name,q in {**s,**c}.items():
                    root={k:(v[j,a].tolist() if k=='path' else v[j,a].mean()) for k,v in q.items()}
                    outputs['root_metrics'].append(dict(cells,bucket=name,**root))
        for dist in ['d','edit']:
            s[dist+'3_minus_1']={k:t-s[dist+'1'][k] for k,t in s[dist+'3'].items() if k!='pairs'}
    for bucket in sorted(set().union(*(set(d) for d in stats))):
        kind='terminal' if bucket in ['paths','classes'] else 'distance'
        collect(n,ordered_rows,bucket,stats,kind,outputs)
    for rule in ['M','X','G']:collect(n,ordered_rows,rule,methods,'methods',outputs)
    print('tree',n,len(stats),flush=True)
if __name__=='__main__':
    out=defaultdict(list)
    for n in (12,10,11):panel(n,out)
    for file,results in out.items():
        table(file+('.csv.gz' if file=='root_metrics' else '.csv'),results)
