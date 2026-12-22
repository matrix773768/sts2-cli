"""Learn a composition order from a public pool using only one final endpoint of each paid command."""
from junction import *
DOSES=(0,1,2,4,8,16)
RND=(95011,95021,95027,95039,95047,95053,95063,95083,95101,95107,95111,95131,95143,95153,95177,95189)
def examples():
    import tabletop as e
    rng=np.random.default_rng(155792)
    deck=js(J/'attributes.json')
    rng0=lambda x,y:int(rng.integers(x,y+1))
    out=[]
    for index in range(180):
        rule=index%10
        v=rng.choice(['Bash','Tremble','Taunt']).item()
        w=rng.choice(['StrikeIronclad','IronWave','TwinStrike']).item()
        seq=[[v,'DefendIronclad'],[v,'Slimed'],[v,'Tremble',w],['RageCard','RageCard',w],['RageCard',w],['RageCard','IronWave'],[v,'RageCard',w],['Breakthrough'],['Expose'],[v,'Impervious',w]][rule]
        names=[s+'+'*rng0(0,1)for s in seq]
        hand=[deck[k]for k in names]
        x=[8,rng0(52,80),rng0(0,12),rng0(0,5),rng0(0,4),rng0(0,4),rng0(0,4),rng0(1,7),3*rng0(0,1)]
        if rule in (4,7):x[1]=rng0(1,9);x[2]=0
        if rule==1:x[8]=3
        if rule==8:x[2]=rng0(25,47)
        out.append(dict(id=index,kind=rule,x=x,names=names,command=e.cmd(63107111+index,hand,x)))
    return out
def forecast():
    cases=examples()
    deck=js(J/'attributes.json')
    pred=np.asarray([[run(u['x'],[deck[j]for j in u['names']],r)for r in HYP]for u in cases],np.int32)
    assert pred.shape==(180,512,9)
    z=dict(bits=BITS,doses=DOSES,random=RND,cases=put(J/'support.gz',cases),code={p:fh(p)for p in ['junction.py','junction_fit.py','tabletop.py']},deck=fh(J/'attributes.json'),pred=save_np(J/'support-pred.npz',before=pred))
    print(put('junction-support.json',z),len(np.unique(pred.transpose(1,0,2).reshape(len(HYP),-1),axis=0)))
def labels():
    import tabletop as e
    p=js('junction-support.json')
    assert all(fh(f)==h for f,h in p['code'].items())
    assert fh(J/'support.gz')==p['cases']and fh(J/'support-pred.npz')==p['pred']
    cases=unpack(J/'support.gz')
    raw0=e.dual('junction/support',[u['command']for u in cases],mode='tree')
    out=[]
    for u,records in zip(cases,raw0):
        state={str(q[0]).lstrip('0'):q for q in records}
        r='1234'[:len(u['names'])]
        while r not in state:r=r[:-1]
        q=state[r]
        assert len(r)==len(u['names'])or not q[4],(u,r)
        out.append(read(q))
    print(put(J/'truth.gz',out))
def schedule(policy,templates,respond):
    # Candidate distribution uniform over tied minima of lexicographic count and absolute error.
    n,m=templates.shape
    miss=np.zeros(m,np.int32);dist=miss.copy();mask=miss==0
    allowed=np.ones(n,bool)
    order=np.random.default_rng(policy).permutation(n) if policy else None
    history={};bounds=[]
    for t in range(17):
        mask=(miss==miss.min())
        mask&=dist==dist[mask].min()
        live=np.where(mask)[0]
        history[t]=live.tolist()
        if t==16:break
        if policy:j=int(order[t])
        else:
            def score(k):
                a=np.bincount(templates[k,live])
                return (-(a@a),-k)
            j=int(max(np.where(allowed)[0],key=score))
        assert allowed[j]
        allowed[j]=False
        errors=respond(j)
        miss+=errors>0;dist+=errors
        bounds.append([j,int(len(live)),int(miss.min())])
    return history,bounds
def fit():
    plan=js('junction-support.json')
    assert all(fh(f)==h for f,h in plan['code'].items())
    assert plan['pred']==fh(J/'support-pred.npz')
    pred=get_np(J/'support-pred.npz')['before']
    lab=np.asarray(unpack(J/'truth.gz'),np.int32)
    cats=np.asarray([np.unique(v,axis=0,return_inverse=True)[1].ravel()for v in pred])
    def lookup(j):return np.abs(pred[j]-lab[j]).sum(1,dtype=np.int32)
    rows=[];out={};ids=set()
    for p in (0,*RND):
        h,b=schedule(p,cats,lookup)
        out[str(p)]=dict(trace=b,eligible=h)
        for n,z in h.items():
            rows.append(dict(policy='active'if not p else 'uniform',seed=p,dose=n,remain=len(z),first=z[0],questions=' '.join(str(a[0])for a in b[:n]),min_wrong=b[n-1][2] if n else 0))
            if n in DOSES:ids.add(z[0])
    err=np.abs(pred-lab[:,None]).sum(2)
    total=(err>0).sum(0);best=np.lexsort((err.sum(0),total))[0]
    failures=[dict(case=i,error=err[i,best],predict=str(pred[i,best].tolist()),actual=str(lab[i].tolist()))for i in range(len(lab))if err[i,best]]
    put(J/'fits.json',dict(seed=RND,rows=out,options=sorted(ids),best=int(best),diagnostic=failures))
    table('junction-adaptation',rows)
    print('active',[r for r in rows[:17]if r['dose'] in DOSES])
    print('best',best,HYP[best],len(failures),failures[:3],len(ids))
    print('random',[(i,np.mean([r['remain']for r in rows if r['dose']==i and r['seed']]))for i in DOSES])
if __name__=='__main__':
    for key in sys.argv[1:]:
        with job('junction-'+key):dict(forecast=forecast,labels=labels,fit=fit)[key]()
