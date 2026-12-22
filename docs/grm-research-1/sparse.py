"""Development only. Vary how many demonstrations and how consistently they are written."""
from memory import *
from cpu import run
from lesson import expert
def swap(code,rng,prob=0.,canon=False):
    c=list(code)
    leaves=set(range(2,CODE['target']+1))
    sign={CODE['*'],CODE['+']}
    for i in range(2,len(c)):
        if c[i] in sign and c[i-1] in leaves and c[i-2] in leaves:
            if (c[i-2]>c[i-1] if canon else rng.random()<prob):
                c[i-1],c[i-2]=c[i-2],c[i-1]
    return tuple(c)
def trial(rows,train,seed,mode,amount):
    t=time.time()
    model=learn(train)
    fit=time.time()-t
    ctrl=Controller(model)
    def action(qs,signals):
        codes=ctrl.generate(qs,signals)
        return [((LOOK,)+c if ctrl.skeleton(q,s)[:1]==(LOOK,) and c[:1]!=(LOOK,) else c)for q,s,c in zip(qs,signals,codes)]
    v=dev_score(action,rows)
    good=sum(c==expert(q,w[3]) for (k,i,q,w,y),c in zip(rows,v['actions']))
    return dict(seed=seed,mode=mode,amount=amount,n=len(train),distinct=len(set(e[-1]for e in train)),labels=sum(len(e[-1])for e in train),phrases=len(model['keys']),conflicts=model['conflict'],cost=model['price'],learn_seconds=fit,exact=good,total=len(rows),**v['summary'])
def go():
    check()
    z=visible('training')
    rows=pool_rows(visible('development'))
    results=[]
    for seed in (30011,30029,30047,30059,30071):
        start=time.time()
        rng=np.random.default_rng(seed)
        base=[(Question(*q),w[3],tuple(c)) for j,q,w,y,c in z]
        free=[i for i,(j,q,w,y,c)in enumerate(z) if j==0 and q[1]==q[2]==-1]
        ordinal=sorted(set((tuple(q[3:]),s if c[0]==LOOK else 2)for q,s,c in base))
        order=rng.permutation(len(base))
        unique={}
        for i in order:
            q,s,c=base[i];unique.setdefault((q[3:],s if c[0]==LOOK else 2),i)
        assert len(unique)==len(ordinal)
        for mode,front in [('random',[]),('single',free),('coverage',free+list(unique.values()))]:
            ids=list(dict.fromkeys(front+order.tolist()))
            for n in [96,144,256,512,1024,2048,4096]:
                results.append(trial(rows,[base[i]for i in ids[:n]],seed,mode,n))
        for p in (.05,.5):
            data=[];norm=[];mut=0
            for (q,s,c),(_,_,w,y,_) in zip(base,z):
                u=swap(c,rng,p)
                a=swap(u,rng,canon=True)
                if c!=u:mut+=1
                if seed==30011:
                    assert run(u,w).answer==run(a,w).answer==y
                data.append((q,s,u));norm.append((q,s,a))
            for name,v in (('perturb',data),('canonical',norm)):
                obs=trial(rows,v,seed,name,int(100*p))
                obs.update(changed=mut);results.append(obs)
        safety()
        print(seed,len(results),round(time.time()-start,2),flush=True)
    table('sparse',results)
    for k in sorted({(r['mode'],r['amount'])for r in results}):
        a=[r['core'] for r in results if (r['mode'],r['amount'])==k]
        print(*k,round(np.mean(a),2),min(a),max(a))
if __name__=='__main__':
    with job('sparse'):go()
