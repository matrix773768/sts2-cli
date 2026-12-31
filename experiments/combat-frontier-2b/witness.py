"""Read the agreement with G9 before admitting a sibling-price probe."""
from variance_read import *
from components import moments,summary
import variance_run
LABELS=['next','pool','fixed','hp','full']
def register(tag):
    stamp('LOCK-WITNESS',dict(tag=tag,params=rule(),cases='all 47 DEV, no policy change',primary='next vs G9 own, 24 columns'),
        [DOC/'WITNESS.md',DOC/'LOCK-VARIANCE.json',DOC/'V-COMPONENTS.csv',OUT/f'build/{tag}/pin.json'])
def run(tag,n):
    s=inspect.getsource(variance_run.act).replace('LOCK-VARIANCE.json','LOCK-WITNESS.json').replace("target=f'variance/","target=f'witness/")
    env=dict(vars(variance_run));exec(s,env)
    env['act'](tag,n)
def additional(j,g):
    base=data(f'variance/{j}.gz')
    v=data(f'witness/{j}.gz')
    assert v['cfg']==base['cfg']and v['r']==base['r']and v['result']['tape']==base['result']['tape']
    q=point(base['result'],g['at']);p=point(v['result'],g['at'])
    assert strip(q)==strip(p)==g['prior']
    x=q['resource'];y=p['resource']
    assert {k:t for k,t in x.items()if k not in ('steps','alloc')}=={k:t for k,t in y.items()if k not in ('steps','alloc')}
    stops=0;panels=0;trajectories=0
    totals=np.zeros((24,len(g['paths']),5))
    diff=np.zeros_like(totals)
    initial=np.zeros_like(totals)
    for u,t in zip(x['alloc'],y['alloc'],strict=True):
        assert u[:2]==t[:2]
        k=g['ix'].index(u[0])
        for i,(row0,row)in enumerate(zip(u[2],t[2],strict=True)):
            for num,(w,z)in enumerate(zip(row0,row,strict=True)):
                assert z[:3]==w
                if i>=24:assert not z[3];continue
                panels+=1
                assert len(z[3])==4
                if any(a is None for a in z[3]):
                    stops+=1
                    continue
                trajectories+=4
                f=np.array(z[3])
                assert f.shape==(4,5)and np.isfinite(f).all()
                controls=f[0]-f.mean(axis=0)
                totals[i,k]+=controls
                if not num:initial[i,k]+=controls
                f9=np.array(w[1])
                diff[i,k]+=f9[0,1]-f9[:,1].mean()
    order=[x['indices'].index(a)for a in g['ix']]
    orig=np.array(x['rolls']).T[:24,order]
    v1=orig-diff[:,:,0]
    metrics=dict(j=j,donor=g['r']['i'],cell=g['r']['cell'],groups=panels,extra=trajectories,failed=stops,
        steps=y['steps']-x['steps'],total=v['result']['whole']/1e9,base=base['result']['whole']/1e9)
    out={'raw':orig,'direct':v1}
    for k,m in enumerate(LABELS):
        out[m]=orig-totals[:,:,k]
        out[m+'_first']=orig-initial[:,:,k]
    return metrics,out
def report(n):
    a=data('recheck/early.gz');b=data('recheck/deep.gz')
    stats=[];bins=collections.defaultdict(list);scores=collections.defaultdict(list)
    for j,g in enumerate(a['cases'][:n]):
        res,row=additional(j,g)
        stats.append(res)
        h=learn.block('early',a,j);d=patched()('deep',b,j)
        outcome=np.vstack([h,d])
        for m,v in row.items():
            for mode in ['single','paired']:
                f=lambda a:a if mode=='single'else learn.hp(a)[:,1:]
                bins[m,mode].append((g['r']['i'],moments(f(row['raw']),f(row['raw']-v))))
            gain=learn.hp(v).mean(axis=0)
            best=int(np.argmax(gain))
            if gain[best]<1.e-8:best=0
            q=learn.record(g,best,outcome)
            q.update(pilot=gain[best],early=learn.record(g,best,h)['delta'],last=learn.record(g,best,d[-24:])['delta'],
                missing=int(j==16 and best==7))
            scores[m].append(q)
        if j%10==0:print(j,now(),flush=True)
    var=[];data0=[];agg=[]
    for (m,role),u in bins.items():
        rows0=np.hstack([t for i,t in u])
        x=summary(rows0,rows0.shape[1],dict(m=m,role=role))
        err=0.
        for i in sorted(set(r for r,z in u)):
            test=np.hstack([z for t,z in u if t==i]).sum(axis=1)
            a0,b0,c0=rows0.sum(axis=1)-test
            w=b0/c0 if c0>1e-9 else 0.
            err+=test[0]-2*w*test[1]+w*w*test[2]
        x.update(held=err/rows0[0].sum());var.append(x)
        if role=='paired':print(m,*[round(x[k],4)for k in ('ratio','coef','ideal','held')])
    if n!=47:return
    for m,t in scores.items():
        r=learn.summary(t,dict(m=m));agg.append(r)
        r.update({k:mean(v[k]for v in t)for k in ('pilot','early','last')},missing=sum(v['missing']for v in t))
        data0.extend(dict(m=m,**v)for v in t)
    for tag,records in [('WORK',stats),('ALL',data0),('GAINS',agg),('MOMENTS',var)]:save(DOC/('WITNESS-'+tag+'.csv'),records)
if __name__=='__main__':
    if sys.argv[1]=='lock':register(sys.argv[2])
    elif sys.argv[1]=='report':report(int(sys.argv[2]))
    else:run(sys.argv[1],int(sys.argv[2]))
