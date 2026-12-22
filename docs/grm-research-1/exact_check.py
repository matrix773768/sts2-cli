"""Counts and witness replay by independent labeled expression generation up to 4 fields."""
from exact_run import *
from itertools import combinations
def all_small():
    # Explicitly deduplicate associative sets in canonical tuples. No least-variable recursion.
    z={(k,):{k}for k in range(8)}
    for n in range(2,5):
        for key in combinations(range(8),n):
            q=set()
            for u in range(1,n):
                for a in combinations(key,u):
                    b=tuple(i for i in key if i not in a)
                    for h in z[a]:
                        for g in z[b]:
                            q.add(('-',h,g))
                            for sign in ('+','*'):
                                def unpack0(t):return t[1:]if isinstance(t,tuple)and t[0]==sign else (t,)
                                q.add((sign,*sorted(unpack0(h)+unpack0(g),key=str)))
            z[key]=q
    banks=[[t for sub,trees in z.items()if len(sub)==n for t in trees]for n in range(1,5)]
    assert list(map(len,banks))==[8,112,2464,56840]
    return banks
def calculate(g,x):
    if isinstance(g,int):return x[g]
    t,*v=g
    p=calculate(v[0],x)
    for a in v[1:]:
        w=calculate(a,x)
        if t=='-':p=(p-w).clip(0)
        elif t=='*':p=p*w
        else:p=p+w
    return p
def proof():
    import math
    c=[0,1];s=[0,0];counts=[8]
    for k in range(2,7):
        n=sum(math.comb(k,i)*c[i]*c[k-i]for i in range(1,k))
        h=sum(math.comb(k-1,i-1)*(c[i]-s[i])*c[k-i]for i in range(1,k))
        s.append(h);c.append(n+2*h)
        counts.append(c[k]*math.comb(8,k))
    assert sum(counts)==20775840
    banks=all_small();data=[];ref=[];rng=np.random.default_rng(170717)
    for t in range(6):
        x=rng.integers(0,8 if t%2 else 3,(8,64),np.int32)
        values=[np.stack([calculate(tr,x)for tr in bank])for bank in banks]
        for k,b in enumerate(values):
            for i in rng.integers(len(b),size=3):
                y=b[i].copy()
                data.append((x,y))
                good=[np.flatnonzero(np.all(v[:,:8]==y[:8],1))for v in values[:k+1]]
                expected=[]
                for n in STEPS:
                    sizes=[int((v[match,:n]==y[:n]).all(1).sum())for match,v in zip(good,values)]
                    level=next(j for j,w in enumerate(sizes)if w)
                    expected.append([level+1,sizes[level]])
                ref.append(expected)
    actual,t=batch(data,4)
    assert all(expect==[v['stages'][str(k)][:2]for k in STEPS]for expect,v in zip(ref,actual))
    # Vary all future supports; the earlier response must be identical.
    idx=[0,6,15,25,37,44,61,70]
    for n in STEPS[:-1]:
        checks=[]
        for j in idx:
            x,y=data[j];cap=y.copy();v=x.copy();v[:,n:]=1;cap[n:]=2
            checks.append((v,cap))
        alt,_=batch(checks,4)
        for j,v in zip(idx,alt):
            assert v['stages'][str(n)]==actual[j]['stages'][str(n)]
    print(put('exact-checked.json',dict(counts=counts,oracle=len(data)*4,future=len(idx)*3,source=fh('exact_check.py'),compiler=fh('exact-compiler.json'))))
if __name__=='__main__':
    with job('exact-test'):proof()
