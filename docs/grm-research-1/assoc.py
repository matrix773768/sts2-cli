"""Association learner. Detect contiguous stack expressions from instruction arities only."""
from memory import *
from cpu import run
from sparse import swap
import random
UNARY={CODE[k]for k in ('Z','SET','MAX','MIN','SUM')}
BINARY={CODE[k]for k in ('+','-','*','le','ge','KEEP')}
def phrases(c):
    # Only complete postfix trees. Skips multi-output/stack shuffles.
    stack=[];out=set()
    for i,a in enumerate(c):
        if 2<=a<=CODE['target']:j=i
        elif a in UNARY and stack:j=stack.pop()
        elif a in BINARY and len(stack)>1:stack.pop();j=stack.pop()
        else:stack=[];continue
        stack.append(j);out.add(c[j:i+1])
    return out
def association(examples,rule='f1'):
    n=Counter();u=Counter()
    both=defaultdict(Counter)
    for q,bit,c in examples:
        v=phrases(c)
        u.update(v)
        for k in q[:3]:
            if k>=0:n[k]+=1;both[k].update(v)
    keys={}
    for k,hist in both.items():
        def value(v):
            p=hist[v];precision=p/u[v]
            score=2*p/(n[k]+u[v]) if rule=='f1' else precision
            return (-score,-precision,-p,-len(v),v)
        if hist:keys[k]=min(hist,key=value)
    return keys
def compile_model(rows,rule='f1'):
    z=[(q,s,swap(c,None,canon=True)) for q,s,c in rows]
    return learn(z,'full',association(z,rule))
class Honest(Controller):
    def generate(self,qs,signals):
        out=super().generate(qs,signals)
        return [((LOOK,)+c if self.skeleton(q,s)[:1]==(LOOK,) and c[:1]!=(LOOK,) else c) for q,s,c in zip(qs,signals,out)]
def go():
    check()
    z=training()
    dev=pool_rows(visible('development'))
    from lesson import expert
    full=[a[1:]for a in z];true=lexicon([a[1:]for a in z if not a[0]])
    true={k:swap(c,None,canon=True)for k,c in true.items()}
    target=[swap(expert(q,w[3]),None,canon=True)for name,i,q,w,y in dev]
    result=[]
    for seed in [30011,30029,30047,30059,30071]:
        t=time.time()
        rng=np.random.default_rng(seed)
        order=rng.permutation(len(z))
        for mode in ('random','mixed','isolated'):
            ids=[i for i in order if mode!='mixed' or max(z[i][1][1:3])>=0]
            if mode=='isolated':
                ids=list(dict.fromkeys([i for i,(j,q,s,c)in enumerate(z) if j==0 and q[1]==q[2]==-1]+ids))
            for n in (48,72,96,144,256,512,1024,2048):
                rows=[full[i]for i in ids[:n]]
                start=time.perf_counter()
                model=compile_model(rows)
                secs=time.perf_counter()-start
                net=Honest(model)
                v=dev_score(net.generate,dev)
                result.append(dict(seed=seed,mode=mode,n=n,learn_s=secs,labels=sum(len(c)for q,s,c in rows),phrases=sum(v==true[k]for k,v in net.keys.items()),ambiguity=model['conflict'],controls=model['seen'],exact=sum(a==b for a,b in zip(v['actions'],target)),total=len(target),**v['summary']))
        safety()
        print('finished',seed,round(time.time()-t,1),flush=True)
    table('association',result)
    for mode in ('random','mixed','isolated'):
        for n in (48,72,96,144,256,512,1024,2048):
            a=[r for r in result if (r['mode'],r['n'])==(mode,n)]
            print(mode,n,*[round(np.mean([r[j] for r in a]),2)for j in ('phrases','core','early','late')])
if __name__=='__main__':
    with job('associate'):go()
