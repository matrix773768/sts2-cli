"""Development-only checkpoint intervention. New target-length templates excluded from both pretraining pools."""
from number_cohort import IDS,strict,forms,identity,sha,exact,js,fh,raw,put,D,X,np,traces,dataforms,check_lock,save_np,get_np
from inverse_domain import MAP,TO,BIT,FAN,inverse,all_atoms,synth
from lab import job,now,Path,sys,safety,state,left
from functools import lru_cache
Y=D/'five'
STAGES=(0,4,16,64,256,1024,4096)
ROUTES={'init':None,'short':('learn',2048),'late':('learn',32768),'wide':('extend',32768),'review':('learn',32768),'repeat':('learn',32768)}
def choose_templates():
    old=check_lock()[0]
    lookup=strict()
    r=np.random.default_rng(6147721)
    def pick(k,n,known):
        seen={id for key,t,id,i in old if key==k}
        if k in [3,4,5]:
            candidates=[i for i in range(len(forms(k)))if lookup[k,i]==(i,known)and (k!=5 or i not in seen)]
        else:
            candidates=[i for i,f in enumerate(forms(k))if i not in seen and bool(traces(dataforms(f)))==known]
        return sorted(r.choice(candidates,n,False).tolist())
    # Training and unseen exemplars drawn together, assigned by a second independent permutation.
    held=r.permutation(pick(5,64,0)).tolist()
    return [[3,'familiar',pick(3,8,1)],[3,'oldgap',pick(3,3,0)],[4,'familiar',pick(4,24,1)],[4,'oldgap',pick(4,9,0)],[5,'course',sorted(held[:24])],[5,'newgap',sorted(held[24:])],[6,'long',pick(6,20,True)],[6,'fork',pick(6,12,False)]]
def evaluation(selected):
    rng=np.random.default_rng(482781)
    cases=[];pos=[]
    for k,label,groups in selected:
        for j in groups:
            for i in range(8):
                cases.append([k,label,j,i])
                pos.append(rng.permutation(8)[:k].tolist())
    x=rng.integers(0,8,(len(cases),8,144),np.int32)
    x[:,:,80:]=rng.integers(0,15,(len(cases),8,64),np.int32)
    for row in x:
        z=set()
        for k in range(144):
            while row[:,k].tobytes()in z:row[:,k]=rng.integers(0,8 if k<80 else 15,8,np.int32)
            z.add(row[:,k].tobytes())
    y=np.stack([exact(forms(k)[a],p,v)for(k,t,a,j),p,v in zip(cases,pos,x)])
    return cases,pos,x,y
def stamp(data):
    p,o,x,y=data
    return dict(roots=len(p),groups=len(p)//8,index=sha(raw([p,o])),x=sha(x.tobytes()),y=sha(y.tobytes()))
@lru_cache(None)
def schedule(ids):
    paths=[]
    for i in ids:
        bank=traces(dataforms(forms(5)[i]))
        assert bank
        for z in bank:paths.append([i,len(z),*z,*([0]*(4-len(z)))])
    return np.asarray(paths,np.int32)
def sample(r,n,ids):
    # Examples are sampled uniformly over legal syntactic traces, not uniformly over templates.
    b=48
    options=schedule(ids)
    chosen=options[r.integers(0,len(options),b)]
    size=chosen[:,1];lines=chosen[:,2:]
    col=r.random((b,8)).argsort(1)
    progress=(r.random(b)*(size-1)).astype(np.int32)
    x=r.integers(0,8,(b,8,n),np.int32)
    values=all_atoms(x)
    raw0=np.where(lines>=FAN,lines-FAN,lines//4)
    l,h,t=np.moveaxis(TO[raw0],-1,0)
    row=np.arange(b);pool=row[:,None]
    loc=MAP[col[pool,l],col[pool,h],t]
    assert loc.min()>=0
    atoms=values[pool,loc]
    target=atoms[row,size-1]
    for k in (2,1,0):
        a=atoms[:,k]
        op=lines[:,k,None]%4
        out=np.where(op==0,a+target,np.where(op==1,a*target,np.where(op==2,(a-target).clip(0),(target-a).clip(0))))
        target=np.where(size[:,None]>k+1,out,target)
    low=target.copy();high=target.copy();touched=np.zeros(b,dtype='int64')
    for k in (0,1):
        z=progress>k
        touched[z]|=BIT[loc[z,k]]
        for f in range(4):
            q=z&(lines[:,k]%4==f)
            low[q],high[q]=inverse(low[q],high[q],atoms[q,k],f)
    action=loc[row,progress].astype(np.int64)*4+lines[row,progress]%4
    return (x,low,high,touched,action),(chosen,col,progress,target)
def streams(seed):return np.random.default_rng(982714+seed),np.random.default_rng(213004+seed)
def draw(pair,arm,ids):
    r,second=pair
    n=(4,8,16,16,32)[int(r.integers(5))]
    batch=sample(r,n,ids)[0]
    if arm=='repeat':batch=tuple(np.concatenate((v,v[:16]))for v in batch)
    elif arm=='review':batch=tuple(np.concatenate((v,w))for v,w in zip(batch,synth(second,16,n,4,'source',False)))
    return n,batch
def proof(spec):
    from integer_check import truth_all,truth
    from numbers_io import apply
    from inverse_domain import relabel
    data=evaluation(spec);truth_all(data)
    ids=tuple(spec[4][2]);rng=np.random.default_rng(435134)
    nrows=0
    for n in [4,8,16,32]:
        for j in range(4):
            (x,l,u,m,t),(ch,c,steps,y)=sample(rng,n,ids)
            vals=all_atoms(x)
            for i,(template,length,*path) in enumerate(ch.tolist()):
                assert np.array_equal(truth(forms(5)[template],c[i,:5],x[i]),y[i])
                ops=[relabel(q,c[i])for q in path[:length]]
                assert t[i]==ops[steps[i]] and m[i]==sum(BIT[k//4]for k in ops[:steps[i]])
                v=vals[i,ops[-1]-FAN]
                for code in ops[int(steps[i]):-1][::-1]:v=apply(code%4,vals[i,code//4],v)
                assert (l[i]<=v).all()and (v<=u[i]).all()
                nrows+=1
    streams0=[streams(35021)for k in ROUTES]
    for _ in range(32):
        bs=[draw(s,arm,ids)for s,arm in zip(streams0,ROUTES)]
        assert all(t==bs[0][0]and all(np.array_equal(v[:48],u)for v,u in zip(p,bs[0][1]))for t,p in bs)
    return dict(tasks=stamp(data),labels=nrows,traces=len(schedule(ids)),compared=32*48,order=spec)
def validate():
    z=js('five-lock.json')
    assert z['number']==fh('number-lock.json')and all(fh(f)==h for f,h in z['sources'].items())
    assert z['seeds']==list(IDS)and z['doses']==list(STAGES)
    assert fh('five-lock.json')==js(Y/'plan.json')['digest']
    data=evaluation(z['order'])
    assert stamp(data)==z['tasks']
    return data,tuple(z['order'][4][2])
def freeze():
    z=proof(choose_templates())
    files=['FIVE.md','lesson5.py','five_fit.py','five_report.py','integer_check.py','inverse_fit.py','inverse_net.py','inverse_search.py','inverse_domain.py','number_cohort.py','numbers_io.py','lab.py','flat.py']
    cfg=dict(at=now(),seeds=IDS,versions=ROUTES,doses=STAGES,number=fh('number-lock.json'),sources={f:fh(f)for f in files},**z)
    h=put('five-lock.json',cfg)
    put(Y/'plan.json',dict(digest=h,**cfg));print(h,z['tasks'])
if __name__=='__main__':
    if sys.argv[1]=='preview':
        with job('five-proof'):
            a=proof(choose_templates());print(a['tasks'],a['labels'],a['traces'])
    else:
        assert sys.argv[1]=='lock'
        with job('five-lock'):freeze()
