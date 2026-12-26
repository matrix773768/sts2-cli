"""Developer counterexamples. Only public legal actions. Traces stay in development."""
from trial import *
def examples():
    lab=Probe();ss=masters('development')
    seen=Counter();goal={'empty','kill_before_draw','draw2','intent','shuffle','recycle_after_play'}
    for j,s in enumerate(itertools.islice(ss,5000,5450)):
        a=(19,22,3,18,19)[j%5];i=(0,4)[j%2]
        n=seed(s,i,a);f=lab.start(n);v=[f];tape=[]
        while 'board'in f:
            b=f['board'];m=f['menu'];one=not b['bag']
            def rank(k):
                idx=m.index(k);l=k[0]
                dmg={'S':6,'B':8,'P':9}.get(l,0)
                if dmg and dmg*(1.5 if 'Vulnerable'in dict(b['enemies'][0]['powers'])else 1)>=b['enemies'][0]['hp']:return -10 if l=='P'else 3
                if one and l in 'PR':return -8
                if one and l in 'SD' and b['energy']>1 and j%2:return -9
                if l in 'PR':return -6 if j%3 else 1
                if l=='D':return -4 if j%4 else 0
                if l=='E':return 2
                return 0
            k=min(m,key=rank);idx=m.index(k);f,=lab(actions=[idx]);v.append(f);tape.append(idx)
        c=Counter();r,l,h=replay(n,v,c)
        new={k for k in goal if c[k] and not seen[k]}
        if new:
            print(j,n,sorted(new),flush=True)
            store(f'qa/sample-{n}.gz',dict(n=n,tape=tape,c=c,loss=l,frames=v))
        seen.update(c)
        if all(seen[k]for k in goal):break
    lab.close()
    print(dict(seen),now())
    store('qa/events.json',seen)
def reject():
    lab=Lab();s=next(masters('development'));f=lab.start(seed(s,0,1))
    state=opening(0,1,f)
    def fail(fn):
        try:fn()
        except (AssertionError,ValueError):return 1
        raise AssertionError('accepted')
    n=0
    n+=fail(lambda:boundary(1,*state,('S1',)))
    n+=fail(lambda:boundary(1,*state,('D',)*4))
    n+=fail(lambda:boundary(1,*state,('R',)))
    n+=fail(lambda:opening(4,1,f))
    n+=fail(lambda:opening(0,0,f))
    n+=fail(lambda:check(1,dict(f,menu=f['menu'][::-1]),*state,64))
    bad=dict(f,board=dict(f['board'],bag=[]))
    n+=fail(lambda:opening(0,1,bad))
    swapped=dict(f,board=dict(f['board'],bag=f['board']['bag'][::-1]))
    assert opening(0,1,swapped)==state
    # Two simultaneous cache owners. Within a process reset also has to be cold.
    p,q=Roll('v02'),Roll('v02')
    def fixed(p,a,st):
        x=p.quote(st,a,4,2,700000,True);del x['ns'];return x
    y=fixed(p,1,state);z=fixed(q,1,state);assert y==z
    other=opening(19,10,lab.start(seed(s,19,10)))
    u=fixed(p,10,other)
    assert fixed(q,10,other)==u and fixed(p,1,state)==y
    p.close();q.close();lab.close()
    print('reject',n,now())
    store('qa/negative.json',dict(n=n,first=y,other=u))
if __name__=='__main__':reject();examples()
