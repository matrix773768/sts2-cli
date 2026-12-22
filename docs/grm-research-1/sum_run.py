"""Adaptive search using only totals over four distinct objects, sharing anchors across worlds."""
from numbers_io import *
from peel_active import choose,load,gather,multiple
from family_check import strict
from flat import seed_all
POOL=192;NQUERY=128;DOSE=[5,8,16,32,64]
TOP=D/'sum-learning'
SEEDS=(44017,44021,44029,44053,44087)
SETTINGS=(804513,12,32)
def dataset(seed,per,wide):
    book=strict()
    r=np.random.default_rng(seed)
    cases=[];pos=[]
    for k,num in ((3,3),(4,9),(5,wide),(6,wide)):
        names=[i for i in range(len(forms(k)))if k==6 or (book[k,i][0]==i and not book[k,i][1])]
        for t in sorted(r.choice(names,num,False).tolist()):
            for i in range(per):
                cases.append((k,t,i))
                pos.append(r.permutation(8)[:k].tolist())
    x=r.integers(0,8,(len(cases),8,POOL+NQUERY),dtype=np.int32)
    x[:,:,96:POOL]=r.choice(np.array([0,0,1,2,4,5,7,7],np.int32),(len(cases),8,96))
    x[:,:,POOL+64:]=r.integers(0,15,(len(cases),8,64),dtype=np.int32)
    repeat=0
    for v in x:
        old=set()
        for j in range(v.shape[1]):
            while v[:,j].tobytes()in old:
                repeat+=1
                if 96<=j<POOL:v[:,j]=r.choice(np.array([0,0,1,2,4,5,7,7],np.int32),8)
                else:v[:,j]=r.integers(0,15 if j>=POOL+64 else 8,8,dtype=np.int32)
            old.add(v[:,j].tobytes())
    y=np.stack([exact(forms(k)[j],p,v)for (k,j,_),p,v in zip(cases,pos,x)])
    return cases,pos,x,y,repeat
def acquire(net,x,ask,width,kind,device,rseed,path):
    assert x.shape[2]==POOL
    ids=np.arange(len(x))[:,None];idx=np.tile(np.arange(5),(len(x),1))
    r=np.random.default_rng(rseed)
    available=np.ones((len(x),POOL),bool)
    y0=None;bank=None;results=[];times=[]
    for n in DOSE:
        start=time.perf_counter()
        new=idx[:,0 if y0 is None else y0.shape[1]:]
        assert available[ids,new].all()
        available[ids,new]=False
        q=ask(new)
        y0=q if y0 is None else np.hstack((y0,q))
        assert idx.shape==y0.shape==(len(x),n)
        observed=x[ids,:,idx].transpose(0,2,1)
        path0,hits,choices,best,hyp,prior=gather(net,observed,y0,width,device)
        dt=time.perf_counter()-start
        # Always retain current winner and all considered alternatives.
        nowpaths=np.concatenate([path0[:,None],hyp],axis=1)
        nowpriors=np.concatenate([best[:,None]+.001,prior],axis=1)
        vals=multiple(nowpaths,x)
        est=vals[:,0].copy()
        assert np.array_equal((est[ids,idx]==y0).all(1),hits.sum(1)>0)
        if bank is not None:
            oldpaths,oldv,prev=bank
            nowpaths=np.concatenate([nowpaths,oldpaths],1)
            vals=np.concatenate([vals,oldv],1)
            nowpriors=np.concatenate([nowpriors,prev],1)
        fitted=np.take_along_axis(vals,idx[:,None],2)==y0[:,None]
        accept=fitted.all(2)&(nowpriors>-1.e8)
        merit=np.where(accept,nowpriors,2*fitted.mean(-1)-1)
        merit[nowpriors<=-1.e8]=-1.e9
        # Old hypotheses can only override a cold failure with a complete fit.
        bestid=np.where((best>80)|(~accept.any(1)),0,merit.argmax(1))
        warm=nowpaths[ids[:,0],bestid]
        retained=merit.argsort(1)[:,-32:]
        bank=(nowpaths[ids,retained].copy(),vals[ids,retained].copy(),nowpriors[ids,retained].copy())
        destination=path/(str(n)+'.npz')
        z=dict(support=idx.copy(),observed=y0.copy(),action=path0,warm=warm,menu=hyp.astype(np.int16),exact=hits.sum(1),accepted=accept.any(1),valid=choices.sum(1),selection=bestid,edge=(idx>=96).sum(1),nonzero=(y0>0).sum(1))
        if n<DOSE[-1]:
            nextids=choose(kind,available,est,vals,accept,merit,3 if n==5 else n,r)
            idx=np.concatenate([idx,nextids],1)
        if destination.exists():
            old=get_np(destination)
            assert all(np.array_equal(old[k],v)for k,v in z.items())
        else:save_np(destination,**z)
        results.append(z)
        times.append(dict(n=n,seconds=time.perf_counter()-start,search=dt,digest=fh(destination),health=safety()))
        print(now(),kind,n,'sealed choices',round(times[-1]['seconds'],2),flush=True)
        if left()<7280 or (X/'PAUSE').exists():return None,None
    return results,times

def overlap(total):
    # Only requests sums for four different indices in each observation.
    memo=[]
    def ask(q):
        if not memo:
            assert (q==np.arange(5)).all()
            x0=np.array([[k for k in range(5)if k!=j]for j in range(5)])
            a=total(q[:,x0])
            assert not (a.sum(1)%4).any()
            z=a.sum(1,keepdims=True)//4-a
            memo.append(z[:,:3].sum(1,keepdims=True))
            return z
        ref=np.broadcast_to(np.arange(3),(*q.shape,3))
        return total(np.concatenate([ref,q[:,:,None]],axis=2))-memo[0]
    return ask
def meta(cases,p,x,y,repeat):
    return dict(instances=len(cases),count=repeat,allocation=sha(raw([cases,p])),worlds=sha(x.tobytes()),values=sha(y.tobytes()))
def one(seed,kind,device='cpu',custom=None):
    assert seed in SEEDS and kind in ('passive','mixed','disagree')
    cfg=js('sum-lock.json')
    assert all(fh(p)==v for p,v in cfg['files'].items())
    data=dataset(*SETTINGS)
    cases,p,x,y,repeat=data
    assert meta(*data)==cfg['meta']
    f=D/f'inverse-fit/learn/{seed}/32768.pt'
    assert fh(f)==js(f.with_suffix('.json'))['weights']
    net=load('learn',seed,32768,device)
    where=TOP/f'{seed}-{kind}'
    put(where/'identity.json',dict(seed=seed,mode=kind,source=fh('sum-lock.json'),weights=fh(f),device=device))
    if (where/'complete.json').exists():return
    ids=np.arange(len(x))[:,None,None]
    hist=[];replies=[]
    def sum_only(z):
        assert z.shape[2]==4 and z.min()>=0 and z.max()<POOL
        assert np.diff(np.sort(z,axis=2),axis=2).min()>0
        v=y[ids,z].sum(2,dtype=np.int32)
        hist.append(z.copy());replies.append(v.copy())
        return v
    results,times=acquire(net,x[:,:,:POOL].copy(),overlap(sum_only),4,kind,device,950901,where)
    if not results:return
    a=np.concatenate(hist,1);b=np.concatenate(replies,1)
    assert a.shape==(len(cases),64,4)
    receipt=where/'receipt.npz'
    if not receipt.exists():save_np(receipt,queries=a,answers=b)
    else:assert np.array_equal(get_np(receipt)['queries'],a)
    # Decisions sealed before entering scoring.
    report={}
    for n,item in zip(DOSE,results):
        assert np.array_equal(y[ids[:,:,0],item['support']],item['observed'])
        scores={}
        for mode in ('action','warm'):
            v=multiple(item[mode][:,None],x[:,:,POOL:])[:,0]
            ok=v==y[:,POOL:]
            scores[mode]=dict(both=ok.all(1).tolist(),flat=ok[:,:64].all(1).tolist(),broad=ok[:,64:].all(1).tolist(),count=ok.sum(1).tolist())
        report[n]=scores
    put(where/'complete.json',dict(receipt=fh(receipt),hash=put(where/'scores.gz',report),records=times))
    print(now(),seed,kind,[(n,sum(v['action']['both']),sum(v['warm']['both']))for n,v in report.items()],flush=True)
def setup():
    data=dataset(*SETTINGS);info=meta(*data);print(info)
    files='sum_acquire.py peel_active.py peel_menu.py inverse_search.py inverse_fit.py inverse_net.py inverse_domain.py numbers_io.py family_check.py families.json tables/number-equivalence.csv'.split()
    print(put('sum-lock.json',dict(seeds=SEEDS,data=SETTINGS,doses=DOSE,meta=info,files={k:fh(k)for k in files},metric='16 worlds warm entire 128 query values; equal weight per named length then template; disagreement minus mixed')))
if __name__=='__main__':
    seed_all(17020)
    if sys.argv[1]=='lock':
        with job('sum-lock'):setup()
    else:
        seed=int(sys.argv[1])
        for mode in sys.argv[2:]:
            if left()<7800 or (X/'PAUSE').exists()or(X/'freeze.json').exists():break
            with job('sum-'+str(seed)+'-'+mode):one(seed,mode)
