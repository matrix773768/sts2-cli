"""Minimal compatible expressions. Child only receives support arrays in fixed batches of increasing dose."""
from lab import *
EX=D/'exact'
BINARY=EX/'ExactRead.exe'
STEPS=(8,16,32,64)
def word(q,x):
    stack=[];seen=set()
    for op in q:
        if op in 'abcdefgh':
            assert op not in seen
            seen.add(op)
            stack.append(x[ord(op)-97])
        else:
            b=stack.pop();a=stack.pop()
            assert op in '+*-'
            stack.append(a+b if op=='+'else a*b if op=='*'else np.maximum(a-b,0))
    assert len(stack)==1 and 1<=len(seen)<=6
    return stack[0]
def pack(x,y):
    assert x.shape==(8,64)and y.shape==(64,)
    ix=np.concatenate([a+np.argsort(-y[a:b],kind='stable')for a,b in [(0,8),(8,16),(16,32),(32,64)]])
    return ' '.join(map(str,np.column_stack([x.T,y])[ix].flatten().tolist()))
def batch(seq,maximum=6):
    z=js('exact-compiler.json')
    assert z['binary']==fh(BINARY)and z['source']==fh('ExactRead.cs')
    feed='\n'.join(pack(u,v)for u,v in seq)+'\n'
    start=time.perf_counter()
    child=subprocess.Popen([BINARY,str(maximum)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=X/'tmp',creationflags=0x08000000)
    try:result,error=child.communicate(feed.encode(),timeout=300)
    except subprocess.TimeoutExpired:
        child.kill();child.wait();raise
    assert not child.returncode and not error,error[:220]
    lines=result.decode().strip().splitlines()
    assert len(lines)==len(seq)
    out=[]
    for w,(x,y)in zip(lines,seq):
        cost,*data=w.split('|')
        q,ms,st=cost.split()
        levels={}
        for step,a in zip(STEPS,data,strict=True):
            k,n,*v=a.split();k=int(k);n=int(n)
            assert min(n,16)==len(v)==len(set(v))
            for key in v:
                assert (len(key)+1)==2*k
                assert np.array_equal(word(key,x)[:step],y[:step])
            levels[str(step)]=[k,n,v]
        out.append(dict(test=int(q),ms=float(ms),comparisons=list(map(int,st.split(','))),stages=levels))
    return out,dict(elapsed=time.perf_counter()-start,observations=sha(feed.encode()),bytes=len(feed),count=len(seq),health=safety())
def pilot():
    from numbers_io import evaluation
    c,p,x,y=evaluation(74483,1,8,levels=(5,6))
    seq=[(u[:,:64],v[:64])for u,v in zip(x,y)]
    r,t=batch(seq)
    print(now(),t['elapsed'],[(row['test'],int(row['ms']),row['stages']['16'][:2])for row in r])
    print(put('exact-pilot.json',dict(rows=r,c=c,receipt=t,src=fh('exact_run.py'))))
if __name__=='__main__':
    with job('exact-pilot'):pilot()
