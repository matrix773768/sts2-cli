"""Fixed-cost, shared-input active comparison. Never reads main exam data."""
from pool_ops import *
import sum_run as s
import lesson5 as f
from integer_check import truth_all
from numbers_io import forms,exact
from family_check import strict
HOME=D/'tournament'
OPTIONS=['mixed','minimum','longer',*[str(j)for j in s.SEEDS[:3]]]
def experiment():
    spec=f.validate()[0][0]
    cx=set([(j[0],j[-2])for j in spec])
    prev=f.check_lock()[0]
    cx.update((j[0],j[-2])for j in prev)
    previous=s.dataset(*s.SETTINGS)
    cx.update((j[0],j[-2])for j in previous[0])
    book=strict();rng=np.random.default_rng(581609)
    cases=[];pos=[]
    for k,t,n in [(3,'short',3),(4,'short',9),(5,'long',24),(6,'skew',12),(6,'both',12)]:
        if k<=5:
            candidates=[j for j in range(len(forms(k)))if book[k,j]==(j,0)and (k<5 or (k,j)not in cx)]
        else:
            candidates=[j for j,z in enumerate(forms(k))if (k,j)not in cx and bool(f.traces(f.dataforms(z)))==(t=='skew')]
        assert len(candidates)>=n
        for num in sorted(rng.choice(candidates,n,False).tolist()):
            for r in range(12):
                cases.append([k,t,num,r])
                pos.append(rng.permutation(8)[:k].tolist())
    b=len(cases);assert b==720
    x=rng.integers(0,8,(b,8,320),np.int32)
    x[:,:,96:192]=rng.choice(np.array([0,0,1,2,4,5,7,7],np.int32),(b,8,96))
    x[:,:,256:]=rng.integers(0,15,(b,8,64),np.int32)
    for v in x:
        seen=set()
        for j in range(320):
            while v[:,j].tobytes()in seen:
                if 96<=j<192:v[:,j]=rng.choice(np.array([0,0,1,2,4,5,7,7],np.int32),8)
                else:v[:,j]=rng.integers(0,15 if j>=256 else 8,8,np.int32)
            seen.add(v[:,j].tobytes())
    target=np.stack([exact(forms(k)[j],p,v)for(k,g,j,_),p,v in zip(cases,pos,x)])
    return cases,pos,x,target
def lock():
    data=experiment();truth_all(data)
    source='TOURNAMENT.md tournament.py tournament_score.py sum_run.py five-lock.json number-lock.json sum-lock.json pool_ops.py ExactPool.cs pool-compiler.json exact_meter.py ExactRead.cs exact-compiler.json pool-pilot.json integer_check.py'.split()
    weights={str(seed):fh(D/'inverse-fit/learn'/str(seed)/'32768.pt')for seed in s.SEEDS[:3]}
    h=put('tournament-lock.json',dict(time=now(),data=f.stamp(data),doses=s.DOSE,options=OPTIONS,source={key:fh(key)for key in source},weights=weights))
    print(put(HOME/'identity.json',dict(plan=h)),f.stamp(data))
def setup():
    z=js('tournament-lock.json')
    for file in ['sum-lock.json','five-lock.json','tournament-lock.json']:
        q=js(file)
        assert all(fh(k)==v for k,v in q.get('source',q.get('sources',q.get('files',{}))).items())
    assert js(HOME/'identity.json')['plan']==fh('tournament-lock.json')
    data=experiment()
    assert f.stamp(data)==z['data']
    return data
def play(mode,x,observe,d):
    # x contains only the public observation pool. No family, answers or queries.
    who=np.arange(len(x))[:,None]
    if mode.isdigit():
        assert fh(D/'inverse-fit/learn'/mode/'32768.pt')==js('tournament-lock.json')['weights'][mode]
        s.seed_all(17020)
        net=s.load('learn',int(mode),32768,'cpu')
        rows,times=s.acquire(net,x,observe,4,'disagree','cpu',950901,d)
        assert rows
        return rows[-1]['support'],rows[-1]['observed'],times
    rng=np.random.default_rng(314592)
    ix=np.tile(np.arange(5),(len(x),1));answer=np.zeros((len(x),0),np.int32)
    records=[]
    for n,nextn in zip(s.DOSE,s.DOSE[1:]+[64]):
        start=time.perf_counter()
        answer=np.hstack((answer,observe(ix[:,answer.shape[1]:])))
        assert answer.shape==ix.shape==(len(x),n)
        file=d/f'{n}.npz'
        if file.exists():assert all(np.array_equal(get_np(file)[k],v)for k,v in [('support',ix),('observed',answer)])
        else:save_np(file,support=ix,observed=answer)
        digests=[];committee=0
        if nextn>n:
            available=np.ones((len(x),192),bool);available[who,ix]=False
            batch_size=nextn-n
            if mode=='mixed':
                z=rng.random(available.shape);z[~available]=-1
                more=np.argsort(-z,axis=1)[:,:batch_size]
            else:
                output=np.empty((len(x),batch_size),int)
                op='all' if mode=='longer'else 'first'
                for offset in range(0,len(x),48):
                    path=d/'choices'/f'{n}-{offset}.gz'
                    r=range(offset,min(offset+48,len(x)))
                    if not path.exists():
                        resp,usage=invoke([(x[i][:,ix[i]],answer[i])for i in r],n,op,offset)
                        put(path,dict(rows=resp,cost=usage))
                    z=unpack(path)
                    for i,row in zip(r,z['rows'],strict=True):
                        chosen,w=select(row['cells'],x[i],available[i],batch_size,rng)
                        output[i]=chosen;committee+=w
                    digests.append(fh(path))
                    safety()
                    if left()<8200 or (X/'PAUSE').exists():raise InterruptedError()
                more=output
            ix=np.hstack([ix,more])
        records.append(dict(n=n,digest=fh(file),committee=committee,blocks=digests,seconds=time.perf_counter()-start,health=safety()))
        print(now(),mode,n,round(records[-1]['seconds'],2),flush=True)
    return ix,answer,records
def process(mode,data):
    d=HOME/mode
    if (d/'done.json').exists():return
    c,p,x,y=data
    ids=np.arange(len(x))[:,None,None]
    args=[];observed=[]
    def query(z):
        assert z.min()>=0 and z.max()<192 and np.array_equal(z.shape[2:],(4,))
        assert np.diff(np.sort(z,axis=2),axis=2).min()>0
        reply=y[ids,z].sum(2,dtype=np.int32)
        args.append(z.copy());observed.append(reply.copy());return reply
    if not (d/'run.json').exists():
        ix,truth,cost=play(mode,x[:,:,:192].copy(),s.overlap(query),d)
        assert (np.diff(np.sort(ix,1),axis=1)>0).all()
        assert np.array_equal(truth,np.take_along_axis(y,ix,1))
        dest=d/'receipt.npz'
        if not dest.exists():save_np(dest,queries=np.concatenate(args,1),replies=np.concatenate(observed,1),ids=ix,paid=truth)
        put(d/'run.json',dict(plan=fh('tournament-lock.json'),receipt=fh(dest),notes=cost))
    rec=get_np(d/'receipt.npz')
    assert js(d/'run.json')['receipt']==fh(d/'receipt.npz')
    seq=[(u[:,v],w)for u,v,w in zip(x[:,:,:192],rec['ids'],rec['paid'])]
    digests=[]
    for i in range(0,len(seq),48):
        dest=d/'final'/f'{i}.gz'
        if not dest.exists():
            rows,cost=batch(seq[i:i+48])
            put(dest,dict(rows=rows,cost=cost))
        digests.append(fh(dest))
        if left()<8200 or (X/'PAUSE').exists():raise InterruptedError()
    print(now(),mode,put(d/'done.json',dict(summary=fh(d/'run.json'),proof=digests)),flush=True)
def main():
    if sys.argv[1]=='lock':
        with job('tournament-lock'):lock()
    else:
        data=setup()
        for m in OPTIONS:
            if m not in sys.argv[1:]and 'all'not in sys.argv:continue
            if (X/'PAUSE').exists()or left()<8600 or (X/'freeze.json').exists():return
            with job('tournament-'+m):process(m,data)
if __name__=='__main__':main()
