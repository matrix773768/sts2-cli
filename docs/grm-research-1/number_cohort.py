"""Exploratory replication only. Shared fresh probes, fixed conditions, no main exam files."""
from family_check import *
from inverse_domain import traces,dataforms
from inverse_search import assemble
from numeric_search import decode,interp
OUT=D/'replicate'
IDS=(44017,44021,44029,44053,44087)
DATASEED=574818
ARMS=('cohere','fixed','correlation','learn','extend','profile','raw')
BASIC=('cohere','fixed','correlation')
BACK=('cohere','fixed','learn','extend')
def fresh():
    book=strict()
    r=np.random.default_rng(DATASEED)
    spec=[];pos=[]
    for k,topic,limit in ((3,'known',8),(3,'novel',3),(4,'known',12),(4,'novel',9),(5,'long',32),(6,'skew',24),(6,'balanced',12)):
        if k<=5:
            bank=[v for v in range(len(forms(k)))if book[k,v][0]==v and bool(book[k,v][1])==(topic=='known')]
        else:
            bank=[i for i,u in enumerate(forms(6))if bool(traces(dataforms(u)))==(topic=='skew')]
        assert len(bank)>=limit
        for v in sorted(r.choice(bank,limit,False).tolist()):
            for rep in range(16):
                spec.append([k,topic,v,rep])
                pos.append(r.permutation(8)[:k].tolist())
    b=len(pos)
    x=r.integers(0,8,(b,SIZE,192),dtype=np.int32)
    x[:,:,128:]=r.integers(0,15,(b,SIZE,64),dtype=np.int32)
    # Avoid repeated inputs within a task, independent of the unknown answers.
    for z in x:
        _,idx=np.unique(z,axis=1,return_index=True)
        if len(idx)<192:
            for i in sorted(set(range(192))-set(idx)):
                while True:
                    z[:,i]=r.integers(0,8 if i<128 else 15,(8,),dtype=np.int32)
                    if ((z.T==z[:,i]).all(1)).sum()==1:break
    # One intervention per coordinate at each of four bases. Opposite boundary is always a change.
    base=x[:,:,64:68].repeat(8,axis=2)
    flips=base.copy()
    for j in range(8):flips[:,j,j::8]=np.where(base[:,j,j::8]<4,7,0)
    x=np.concatenate((x,base,flips),axis=2)
    y=np.array([exact(forms(k)[u],z,q)for (k,_,u,_),z,q in zip(spec,pos,x)],np.int32)
    assert y.min()>=0
    for i in range(len(x)):
        assert np.unique(x[i,:,:192],axis=1).shape[1]==192
    return spec,pos,x,y
def identity(data):
    c,p,x,y=data
    return dict(instances=len(c),structures=len(c)//16,design=sha(raw([c,p])),observations=sha(x.tobytes()),outputs=sha(y.tobytes()))
def conditions(arm):
    final=0 if arm in BASIC else 32768 if arm in BACK else 49152
    want=[(final,4,n)for n in (4,8,16,32,64)]
    want+=[(final,1 if arm in BACK else 18,16)]
    if arm not in BASIC:want+=[(2048 if arm in BACK else 16384,4,16)]
    return want
def lock():
    data=fresh();info=identity(data)
    files='NUMERIC-PLAN.md number_cohort.py cohort_run.py cohort_stats.py guide.py guide_fit.py numeric_search.py numbers_io.py inverse_domain.py inverse_net.py inverse_search.py inverse_fit.py family_check.py flat.py lab.py families.json tables/number-equivalence.csv'.split()
    out=dict(ids=IDS,data=DATASEED,arms={a:conditions(a)for a in ARMS},code={p:fh(p)for p in files},**info)
    h=put('number-lock.json',out)
    print(h,info['instances'],info['structures'])
    put(OUT/'plan.json',dict(sha=h,**out))
def check_lock():
    z=js(OUT/'plan.json')
    assert z['sha']==fh('number-lock.json')
    assert all(fh(k)==v for k,v in z['code'].items())
    data=fresh()
    assert all(z[k]==v for k,v in identity(data).items())
    return data
def assess(data,arm,choices,hits,n):
    c,p,x,y=data
    formula=[assemble(z) if arm in BACK else decode(z) for z in choices]
    predicted=np.stack([interp(e,v) for e,v in zip(formula,x)])
    fit=(predicted[:,:n]==y[:,:n]).all(1)
    assert np.array_equal(fit,hits)
    valid=predicted==y
    uniform=valid[:,64:128].all(1);wide=valid[:,128:192].all(1)
    cause=y[:,192:224]!=y[:,224:256]
    both=valid[:,192:224]&valid[:,224:256]
    return dict(action=choices,match=fit,normal=uniform,wide=wide,ok=uniform&wide,count=valid[:,64:192].sum(1),pairs=both.sum(1),move=cause.sum(1),change=(both&cause).sum(1),fixed=(both&~cause).sum(1),mae=np.abs(predicted[:,64:192]-y[:,64:192]).mean(1),dep=np.array([sorted(indices(t))==sorted(z)for t,z in zip(formula,p)]))
def indices(t):
    if isinstance(t,int):return [t]
    return indices(t[1])+indices(t[2])
if __name__=='__main__':
    if sys.argv[1]=='preview':print(identity(fresh()))
    else:
        assert sys.argv[1]=='lock'
        with job('cohort-lock'):lock()
