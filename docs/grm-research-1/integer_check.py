"""Direct integer execution with a live register bank, independent of both production decoders."""
from lab import *
# Each of 28 unordered pairs contributes +, *, positive difference in both directions.
PAIRS0=[(a,b)for a in range(7)for b in range(a+1,8)]
def combine(t,p,q):
    if t==1:return p*q
    if t==2:return np.where(p>q,p-q,0)
    if t==3:return np.where(q>p,q-p,0)
    assert t==0
    return p+q
def eval_program(path,x,back):
    actions=list(map(int,path))
    while actions and actions[-1]==-1:actions.pop()
    assert actions and min(actions)>=0
    if back:
        end=actions.pop()
        assert 480<=end<600
        used=set()
        def use(k):
            assert k not in used
            used.add(k)
            return x[k]
        def sub(t):
            if t<8:return use(t)
            i,j=PAIRS0[(t-8)//4]
            return combine(t%4,use(i),use(j))
        val=sub(end-480)
        while actions:
            item=actions.pop()
            assert item<480
            val=combine(item%4,sub(item//4),val)
    else:
        regs={i:(x[i],{i})for i in range(8)}
        for item in actions:
            i,j=PAIRS0[item//4]
            a,u=regs.pop(i);b,v=regs.pop(j)
            val=combine(item%4,a,b);used=u|v
            regs[i]=(val,used)
    assert 1<=len(used)<=6
    return val,sorted(used)
def execute(actions,x,back):
    v=[eval_program(p,w,back)for p,w in zip(actions,x.astype(np.int64,copy=False),strict=True)]
    return np.stack([u[0]for u in v]),[u[1]for u in v]
def truth(expr,idx,x):
    operands=iter(idx)
    def post(t):
        if t=='v':yield -int(next(operands))-1
        else:
            yield from post(t[1])
            yield from post(t[2])
            yield t[0]
    stack=[]
    for item in post(expr):
        if item<0:stack.append(x[-1-item].astype(np.int64))
        else:
            b=stack.pop();a=stack.pop()
            stack.append([a+b,a*b,np.clip(a-b,0,None)][item])
    assert len(stack)==1 and next(operands,None)is None
    return stack[0]
def truth_all(data):
    from numbers_io import forms
    cases,pos,x,y=data[:4]
    for c,p,u,v in zip(cases,pos,x,y,strict=True):
        i=c[-2]
        assert len(p)==len(set(p))==c[0]
        assert np.array_equal(v,truth(forms(c[0])[i],p,u))
def eq(z,**v):
    for k,r in v.items():assert np.array_equal(z[k],r),k

def check_individual(cold,full):
    import number_cohort as g
    data=g.check_lock()
    truth_all(data)
    spec,pos,x,y=data
    assert np.array_equal(x[:,:,64:68].repeat(8,2),x[:,:,192:224])
    delta=x[:,:,192:224]!=x[:,:,224:]
    assert delta.sum(1).min()==delta.sum(1).max()==1 and (delta.argmax(1)==np.arange(32)%8).all()
    weights=np.zeros(len(spec),float)
    for i,(k,t,a,b) in enumerate(spec):
        if (k,t)==(4,'novel'):weights[i]=.5/144
        if (k,t)==(5,'long'):weights[i]=.5/512
    assert abs(weights.sum()-1)<1e-12
    cache={};records=0;repeat=0
    for a in g.ARMS:
        backward=a in ['learn','cohere','fixed','extend']
        for s in ([0] if a in g.BASIC else g.IDS):
            d=g.OUT/(a+'-'+str(s))
            if not (d/'done.json').exists():
                assert not full,(a,s)
                continue
            hist=js(d/'done.json')
            assert len(hist)==len(g.conditions(a))
            for r,(i,w,n)in zip(hist,g.conditions(a)):
                q=d/f'{i}-{w}-{n}.npz'
                assert r==js(q.with_suffix('.json'))and r['sha']==fh(q)
                z=get_np(q)
                v,f=execute(z['action'],x,backward)
                ok=v==y
                a1=ok[:,64:128].all(1);b1=ok[:,128:192].all(1)
                moving=y[:,192:224]!=y[:,224:]
                good=ok[:,192:224]&ok[:,224:]
                eq(z,match=ok[:,:n].all(1),normal=a1,wide=b1,ok=a1&b1,count=ok[:,64:192].sum(1),pairs=good.sum(1),move=moving.sum(1),change=(good&moving).sum(1),fixed=(good&~moving).sum(1),mae=abs(v[:,64:192]-y[:,64:192]).mean(1),dep=[p==sorted(t)for p,t in zip(f,pos)])
                records+=len(v)
                assert z['eligible'].sum()==r['eligible']
                if n==16 and w==4:
                    if cold:
                        from cohort_run import tester,bw,fw,seed_all
                        seed_all(770158+s)
                        net=tester(a,s,i)
                        fn=bw.peel_batch if backward else fw.score_batch
                        act=fn(net,x[:,:,:n].copy(),y[:,:n].copy(),w)[0]
                        eq(z,action=act)
                        repeat+=len(v)
                    if i==g.conditions(a)[0][0]:cache[(a,s)]=ok[:,64:192].all(1).astype(int)
            safety()
    if full:
        records2=0
        for item in readtab('cohort-paired'):
            u=item['arm'];v=item['other']
            delta=[cache[u,s]-cache[v,0 if v in g.BASIC else s]for s in g.IDS]
            assert abs((np.mean(delta,0)@weights)-float(item['delta']))<1e-12
            assert int(item['gain'])==(np.array(delta)[:,weights>0]>0).sum()
            assert int(item['loss'])==(np.array(delta)[:,weights>0]<0).sum()
            records2+=1
        assert records2==5 and records==158*1600
        if cold:put('cohort-verified.json',dict(truth=int(y.size),submissions=records,cold=repeat,paired=records2,lock=fh('number-lock.json'),source=fh('integer_check.py')))
    print(now(),records,repeat,[(k,round(a@weights,3))for k,a in cache.items()])
if __name__=='__main__':
    with job('independent-integer-'+sys.argv[1]):check_individual('cold'in sys.argv,sys.argv[1]=='final')
