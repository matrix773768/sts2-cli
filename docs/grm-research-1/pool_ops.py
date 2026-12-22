"""A bounded sample of exact fits per formula length. Pure numerical stdin, one line per independent problem."""
from exact_meter import *
PROGRAM=EX/'ExactPool.exe'
def invoke(seq,n,mode,offset,cap=6):
    cfg=js('pool-compiler.json')
    assert cfg['source']==fh('ExactPool.cs')and cfg['binary']==fh(PROGRAM)
    assert mode in ('first','all')
    message=[]
    for j,(x,y)in enumerate(seq):
        assert x.shape==(8,n)and y.shape==(n,)
        p=np.argsort(-y,kind='stable')
        head=[n,int(mode=='first'),17819+offset+j+10000*n]
        message.append(' '.join(map(str,head+np.column_stack((x[:,p].T,y[p])).flatten().tolist())))
    raw0=('\n'.join(message)+'\n').encode()
    t=time.perf_counter()
    process=subprocess.Popen([PROGRAM,str(cap)],cwd=X/'tmp',stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    try:r,error=process.communicate(raw0,timeout=240)
    except subprocess.TimeoutExpired:
        process.kill();process.wait();raise
    assert process.returncode==0 and not error,error[:200]
    stamps=[ctypes.c_ulonglong() for _ in range(4)]
    assert ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(process._handle)),*[ctypes.byref(k)for k in stamps])
    cpu=(stamps[2].value+stamps[3].value)*1.e-7
    rows=[]
    for line,(x,y)in zip(r.decode().splitlines(),seq,strict=True):
        head,*results=line.split('|')
        examined,duration,comp=head.split()
        cells=[];action=None
        for k,a in enumerate(results,1):
            size,*w=a.split()
            if int(size):
                if action is None:action=w[0]
                assert len(set(w[1:]))==len(w)-1==min(32,int(size))
                for z in set(w):assert len(z)==2*k-1 and np.array_equal(word(z,x),y)
                cells.append((k,int(size),w[0],w[1:]))
        assert action is not None
        rows.append(dict(action=action,formulas=int(examined),ms=float(duration),tests=sum(map(int,comp.split(','))),cells=cells))
    return rows,dict(pid=process.pid,n=len(rows),paid=n,offset=offset,hash=sha(raw0),cpu=cpu,seconds=time.perf_counter()-t,health=safety())
def select(cells,pool,available,count,gen):
    # Round robin over strata for "all". First canonical answer and reservoir at each level, max 18 distinct committee predictions.
    ranked=[list(dict.fromkeys([a]+q))for k,size,a,q in cells]
    kept=set();v=[]
    for j in range(33):
        for bank in ranked:
            if j>=len(bank):continue
            value=word(bank[j],pool)
            if value.tobytes()in kept:continue
            kept.add(value.tobytes());v.append(value)
            if len(v)==18:break
        if len(v)==18:break
    a,b=np.triu_indices(len(v),1)
    diff=np.asarray(v)[a]!=np.asarray(v)[b]
    weights=np.ones(len(a));out=[]
    for k in range(count):
        h=weights@diff
        h[~available]=-1
        # Seeded uniform fallback only if no pair disagrees.
        q=int(h.argmax())if h.max()>0 else int(gen.choice(np.flatnonzero(available)))
        available[q]=False
        out.append(q)
        weights[diff[:,q]]*=.25
    return out,len(v)
def pilot():
    from numbers_io import evaluation
    c,p,x,y=evaluation(72481,1,8,levels=(4,5,6))
    data=[(u[:,:64],v[:64])for u,v in zip(x,y)]
    baseline,_=batch(data)
    counts=[]
    for mode,n in [('all',5),('all',16),('first',16)]:
        a,t=invoke([(u[:,:n],v[:n])for u,v in data],n,mode,0)
        greedy=[]
        rng=np.random.default_rng(51471)
        for j,w in enumerate(a):
            if n==16:assert w['cells'][0][:3]==tuple(baseline[j]['stages']['16'][:2]+baseline[j]['stages']['16'][2][:1])
            avail=np.ones(128,bool);avail[:n]=False
            ids,nv=select(w['cells'],x[j],avail,8,rng)
            assert min(ids)>=n and len(set(ids))==8
            greedy.append(nv)
        counts.append(dict(mode=mode,receipt=t,mean=np.mean(greedy)))
        print(mode,n,len(c),t['seconds'],t['cpu'],sum(r['tests']for r in a),np.mean(greedy))
    print(put('pool-pilot.json',dict(times=counts,source=fh('pool_ops.py'),executable=fh('pool-compiler.json'))))
if __name__=='__main__':
    with job('pool-pilot'):pilot()
