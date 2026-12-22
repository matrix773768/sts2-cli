"""Score after the whole tournament, using identical final solver ties."""
from tournament import *
from integer_check import execute
def load_decisions(d):
    a=js(d/'done.json')
    assert fh(d/'run.json')==a['summary']
    z=js(d/'run.json')
    assert z['receipt']==fh(d/'receipt.npz')and z['plan']==fh('tournament-lock.json')
    order=[]
    for i,digest in enumerate(a['proof']):
        p=d/'final'/f'{48*i}.gz'
        assert fh(p)==digest
        order.extend(unpack(p)['rows'])
    assert len(order)==720
    return order,z
def score():
    c,p,x,y=setup()
    assert all((HOME/k/'done.json').exists()for k in OPTIONS)
    correct={};native=[];details=[];perf=[]
    lengths=np.asarray([r[0]for r in c])
    idx=[np.flatnonzero(lengths==k).reshape(-1,12)for k in range(3,7)]
    def macro(v):return np.mean([v[...,u].mean((-1,-2))for u in idx],0)
    for mode in OPTIONS:
        d=HOME/mode
        stream,z=load_decisions(d)
        r=get_np(d/'receipt.npz')
        assert r['ids'].shape==(720,64)
        assert np.array_equal(np.take_along_axis(y,r['ids'],1),r['paid'])
        for note in z['notes']:
            n=note['n']
            assert fh(d/f'{n}.npz')==note['digest']
            if n not in STEPS:continue
            items=get_np(d/f'{n}.npz')
            assert np.array_equal(items['support'],r['ids'][:,:n])
            programs=[v['stages'][str(n)][2][0]for v in stream]
            pred=np.stack([word(w,u)for w,u in zip(programs,x)])
            assert np.array_equal(np.take_along_axis(pred,items['support'],1),items['observed'])
            candidates={'complete':pred}
            if mode.isdigit():
                candidates['proposed']=execute(items['warm'],x,True)[0]
                candidates['cold_search']=execute(items['action'],x,True)[0]
            for kind,answer in candidates.items():
                h=answer[:,192:]==y[:,192:]
                all_ok=h.all(1)
                fits=np.take_along_axis(answer==y,items['support'],1).all(1)
                correct[mode,kind,n]=all_ok.astype(np.int32)
                native.append(dict(strategy=mode,readout=kind,n=n,ok=all_ok.sum(),total=len(h),macro=macro(all_ok),fit=fits.sum(),normal=h[:,:64].all(1).sum(),wide=h[:,64:].all(1).sum()))
                if kind=='complete'and n==16:print(mode,n,int(all_ok.sum()),round(macro(all_ok),4))
                for k,layer in enumerate(idx,3):
                    for row in layer:
                        i=row[0]
                        details.append(dict(strategy=mode,readout=kind,n=n,k=k,split=c[i][1],form=c[i][2],ok=all_ok[row].sum(),fit=fits[row].sum(),total=len(row)))
        for who in ('choices','final'):
            for f0 in (d/who).glob('*.gz'):
                q=unpack(f0);cost=q['cost'];packets=q['rows']
                perf.append(dict(strategy=mode,part=who,file=f0.name,cpu=cost['cpu'],wall=cost.get('elapsed',cost.get('seconds')),examined=sum(v.get('test',v.get('formulas'))for v in packets),rows=len(packets),pid=cost['pid']))
        safety()
    table('tournament-resources',perf);table('tournament-results',native);table('tournament-templates',details)
    omit=[];stats=[]
    for n in STEPS:
        def full(k):return correct[k,'complete',n]
        v=np.stack([full(k)for k in OPTIONS if k.isdigit()])
        ranker=np.stack([correct[k,'proposed',n]for k in OPTIONS if k.isdigit()])
        for tag,u,w in [('learn-all',v,full('longer')),('learn-short',v,full('minimum')),('learn-mixed',v,full('mixed')),('all-short',full('longer')[None],full('minimum')),('all-mixed',full('longer')[None],full('mixed')),('complete-proposed',v,ranker)]:
            raw0=u-w
            z=raw0.mean(0)
            rng=np.random.default_rng(444622)
            b=np.zeros(5000);q=b.copy()
            for k,layer in enumerate(idx,3):
                a=z[layer];m=len(a)
                b+=a.mean(1)[rng.integers(m,size=(5000,m))].mean(1)/4
                q+=a[np.arange(m)[None,:,None],rng.integers(12,size=(5000,m,12))].mean((1,2))/4
                if n==16:
                    for j,rows in enumerate(layer):
                        omit.append(dict(pair=tag,k=k,form=c[rows[0]][2],retained=macro(z)+(np.delete(a,j,0).mean()-a.mean())/4))
            a=macro(raw0)
            stats.append(dict(pair=tag,n=n,seeds=len(u),gain=int((raw0>0).sum()),loss=int((raw0<0).sum()),total=raw0.size,delta=macro(z),min_seed=min(a),max_seed=max(a),lo=np.percentile(q,2.5),hi=np.percentile(q,97.5),class_lo=np.percentile(b,2.5),class_hi=np.percentile(b,97.5)))
    table('tournament-omit',omit);table('tournament-paired',stats)
    print(put('tournament-account.json',dict(lock=fh('tournament-lock.json'),matches=len(native),actions=len(native)*720,score_entries=sum(t['examined']for t in perf))))
if __name__=='__main__':
    with job('tournament-score'):score()
