"""Second implementation for forecast execution, acquisition evidence, uncertainty weights and exact baselines."""
from lab import *
from integer_check import truth_all,eq,execute
from itertools import zip_longest
def expr(text,x):
    # Read postfix from the right; no producer code.
    body=iter(reversed(text))
    names=set()
    def take():
        h=next(body)
        if h in 'abcdefgh':
            assert h not in names
            names.add(h);return x['abcdefgh'.index(h)]
        b=take();a=take()
        if h=='+':return a+b
        if h=='*':return a*b
        assert h=='-'
        return np.where(b<a,a-b,0)
    v=take()
    assert next(body,None)is None and 1<=len(names)<=6
    return v
def support(data,receipt):
    z=receipt['queries']
    y=data[3]
    ids=receipt['ids']
    assert np.all((z>=0)&(z<192))and np.all(np.diff(np.sort(z,axis=2),axis=2)>0)
    assert np.all(np.diff(np.sort(ids,1),axis=1)>0)
    for k in range(5):assert (z[:,k]==np.delete(np.arange(5),k)).all()
    assert (z[:,5:,:3]==np.arange(3)).all() and np.array_equal(z[:,5:,3],ids[:,5:])
    q=np.stack([x[b].sum(1)for x,b in zip(y,z)])
    eq(receipt,replies=q,paid=np.take_along_axis(y,ids,1))
    total=q[:,:5].sum(1,keepdims=True)
    pre=(total-4*q[:,:5])//4
    eq(receipt,paid=np.hstack((pre,q[:,5:]-pre[:,:3].sum(1,keepdims=True))))
def select_again(item,pool,seen,n,rng):
    # Rebuild the round robin commission, using Python set and exact powers of four for comparison.
    streams=[]
    for k,count,first,reservoir in item['cells']:
        assert 0<count and len(reservoir)==min(32,count)
        streams.append([first]+[p for p in reservoir if p!=first])
    predictions=[];taken=set()
    for level in zip_longest(*streams):
        for script in level:
            if not script or len(predictions)>=18:continue
            v=expr(script,pool)
            h=v.tobytes()
            if h not in taken:predictions.append(v);taken.add(h)
    unknown=np.ones(192,bool);unknown[seen]=False
    topics=np.asarray(predictions)
    ia,ib=np.triu_indices(len(topics),1)
    diff=topics[ia]!=topics[ib]
    picks=[];scale=np.ones(len(ia))
    for j in range(n):
        score=np.sum(diff*scale[:,None],axis=0)
        score[~unknown]=-1
        v=int(np.argmax(score)) if score.max()>0 else int(rng.choice(np.nonzero(unknown)[0]))
        unknown[v]=False
        picks.append(v)
        scale*=np.where(diff[:,v],.25,1)
    return picks
def check_tournament():
    import tournament as a
    root=a.HOME;data=a.setup()
    truth_all(data)
    c,p,x,y=data;x=x.astype('int64')
    record=js('tournament-account.json')
    assert len({tuple(row[:-1])for row in c})==js('tournament-sized.json')['groups']==60
    stats=readtab('tournament-results')
    outputs={};guesses=0;receipts=0;moves=0;examples=0;seen=[]
    for who in a.OPTIONS:
        d=root/who
        run=js(d/'run.json');done=js(d/'done.json')
        assert done['summary']==fh(d/'run.json')and run['receipt']==fh(d/'receipt.npz')
        s=get_np(d/'receipt.npz')
        support(data,s);receipts+=s['paid'].size
        ix=s['ids'];rng=np.random.default_rng(314592)
        summary=[]
        for k,h in enumerate(done['proof']):
            z=d/'final'/f'{48*k}.gz'
            assert fh(z)==h;summary.extend(unpack(z)['rows'])
        for j,note in enumerate(run['notes']):
            n=note['n'];nextn=[8,16,32,64,None][j]
            file=d/f'{n}.npz'
            assert fh(file)==note['digest']
            z=get_np(file)
            eq(z,support=ix[:,:n],observed=s['paid'][:,:n])
            if nextn:
                if who in ('longer','minimum'):
                    for batch,b in enumerate(note['blocks']):
                        path=d/'choices'/f'{n}-{48*batch}.gz'
                        assert fh(path)==b
                        cache=unpack(path)['rows']
                        assert len(cache)==48
                        for m,item in enumerate(cache):
                            k=48*batch+m
                            selected=select_again(item,x[k,:,:192],ix[k,:n],nextn-n,rng)
                            assert selected==ix[k,n:nextn].tolist()
                            moves+=len(selected)
                            for _,_,first,v in item['cells']:
                                for q in [first]+v:
                                    assert np.array_equal(expr(q,x[k][:,ix[k,:n]]),s['paid'][k,:n])
                                    examples+=1
                elif who=='mixed':
                    score=rng.random((len(ix),192));score[np.arange(len(ix))[:,None],ix[:,:n]]=-1
                    assert np.array_equal(np.argsort(-score,axis=1)[:,:nextn-n],ix[:,n:nextn])
            if n==5:continue
            codes=[u['stages'][str(n)][2][0]for u in summary]
            pred={'complete':np.stack([expr(w,u)for w,u in zip(codes,x)])}
            if who.isdigit():
                pred['proposed']=execute(z['warm'],x,True)[0]
                pred['cold_search']=execute(z['action'],x,True)[0]
            for tag,v in pred.items():
                fit=np.take_along_axis(v==y,ix[:,:n],axis=1).all(1)
                z1=(v[:,192:]==y[:,192:]).all(1)
                h=next(j for j in stats if j['strategy']==who and j['readout']==tag and int(j['n'])==n)
                assert int(h['ok'])==z1.sum()and int(h['fit'])==fit.sum()
                if tag=='complete':assert fit.all()
                L=[z1[np.asarray([t[0]==k for t in c])].mean()for k in range(3,7)]
                assert abs(float(h['macro'])-sum(L)/4)<1.e-10
                guesses+=len(c)
                if tag=='complete':outputs[who,n]=z1
            if n==16:
                # Compare independent 4-dose and one-dose C# run on one fixed minibatch per policy.
                t0=48*2
                group=[(x[i][:,ix[i,:n]],s['paid'][i,:n])for i in range(t0,t0+48)]
                independent,note0=a.invoke(group,16,'first',t0)
                for i,w in enumerate(independent,t0):
                    assert w['action']==codes[i]
                    assert w['cells'][0][1]==summary[i]['stages']['16'][1]
                seen.append(dict(mode=who,**note0))
            safety()
        print(now(),who,moves,guesses,flush=True)
    diff=np.mean([outputs[j,16].astype(float)-outputs['longer',16]for j in a.OPTIONS if j.isdigit()],axis=0)
    effect=sum(np.mean(diff[[r[0]==k for r in c]]) for k in range(3,7))/4
    z=next(r for r in readtab('tournament-paired')if r['n']=='16'and r['pair']=='learn-all')
    assert abs(effect-float(z['delta']))<1.e-10 and guesses==record['actions']
    print(put('tournament-verified.json',dict(source=fh('challenge_verify.py'),release=fh('tournament-account.json'),verified=guesses,change=effect,queries=receipts,replayed_nonlearned_choices=moves,matching_expressions=examples,child_checks=seen)))
def check_exact():
    from exact_study import STREAMS,answers,TOP,SETTINGS,dataset,STEPS,inputs
    data=dataset(*SETTINGS)
    truth_all(data)
    cases,p,x,y,_=data
    stats=readtab('exact-summary')
    verified=0;count=0;allcpu=0.
    for tag in STREAMS:
        results,fees=answers(tag);allcpu+=sum(r['cpu']for r in fees)
        keys,paid=inputs(TOP/tag)
        for n in STEPS:
            groups=[r['stages'][str(n)] for r in results]
            passed=[];other=[]
            for i,(k,num,words)in enumerate(groups):
                assert 1<=k<=cases[i][0]and len(words)==min(16,num)
                v=np.array([expr(w,x[i].astype('int64')) for w in words])
                assert np.all(v[:,keys[i,:n]]==paid[i,:n])
                count+=len(words);verified+=1
                passed.append(np.all(v[0,192:]==y[i,192:]))
                other.append(np.any(v[:,192:]!=v[0,192:]))
            z=next(r for r in stats if r['source']==tag and int(r['n'])==n and r['arity']=='0')
            assert sum(passed)==int(z['correct'])and sum(other)==int(z['conflict'])
            safety()
        print(now(),tag,verified,flush=True)
    print(put('exact-verified.json',dict(source=fh('challenge_verify.py'),lock=fh('exact-study.json'),decisions=verified,submissions=count,child_cpu=allcpu)))
if __name__=='__main__':
    kind=sys.argv[1];assert kind in ('tournament','exact')
    with job(kind+'-independent'):(check_tournament if kind=='tournament' else check_exact)()
