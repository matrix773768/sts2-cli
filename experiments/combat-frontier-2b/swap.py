"""Local draw / payload isolation. Original transition kernel after exactly one controlled card."""
from account import *
PAIRS=[(15,14),(19,18),(23,20),(24,21)]
CELLS=[a for x in PAIRS for a in x]
DEST=W/'swap'
def lock():
    DEST.mkdir(exist_ok=True)
    add=[DOC/'SWAP.md',OLD/'LOCK-CACHE.json',DOC/'LOCK-ORDER.json']
    for a in CELLS:
        assert read(result(a).with_suffix('.ok'))['gaps']==0
        add.append(result(a).with_suffix('.ok'))
    stamp('LOCK-SWAP',dict(pairs=PAIRS,diagnostic=True,actors=M,n=360),add)
def loadq(a):
    p=result(a)
    assert digest(p)==read(p.with_suffix('.ok'))['sha']
    with gzip.open(p)as stream:
        head=orjson.loads(next(stream));pos={}
        for ln in stream:
            data=orjson.loads(ln)
            if data[0]=='retry':continue
            j,turn,st,t,lo,hi,_,opt,choices=data
            assert lo==hi and j not in pos
            g,h,b,e,d=st
            menu={w:(c,F(l))for w,c,l,r in choices if l==r}
            assert len(menu)==len(choices)
            pos[j]=(turn,(tuple(g),tuple(h),tuple(b),e,d),t,F(lo),opt,menu)
    assert len(pos)==head['count']
    return head,pos
def point_of_use(a,st,w):
    g,h,b,e,d=st
    for u in w[:-1]:
        assert u[0]not in 'EPR'
        g,h,e,d,c=op.step(a,g,h,e,d,u)
        assert not c and not op.dead(g)
    assert w[-1][0]in 'PR'
    return g,h,b,e,d,w[-1]
def terms(a,ctx,J):
    g,h,b,e,d,x=ctx
    assert x in op.legal(a,g,h,e)
    gg,hh,ee,dd,c=op.step(a,g,h,e,d,x)
    assert ee==e-1 and c==0
    if x=='R':assert gg==g and dd==d+8
    else:assert x[0]=='P'and dd==d
    outs,n=op.extra(a,hh,b,g[-1],op.LET.index(x[0]))
    assert sum(y[-1]for y in outs)==n
    ans=[]
    for before,shield in [(g,d),(gg,dd)]:
        if op.dead(before):ans.extend([F(),F()]);continue
        ans.append(J(before,b,hh,ee,shield))
        ans.append(sum(F(p,n)*J(before,b1,h1,ee,shield)for h1,b1,p in outs))
    return ans
def local(a,small=False):
    safe()
    out=DEST/f'm-{a}.gz';marker=out.with_suffix('.ok')
    if marker.exists():assert digest(out)==read(marker)['sha'];return
    t0=time.perf_counter();head,pos=loadq(a)
    requests=defaultdict(dict);index={}
    for s,m,idx,z,off,key,u,p,dead,options,f in head['events']:
        w=op.word(u)
        if w[-1][0]not in 'PR':continue
        turn,st,t,V,opt,menu=pos[key];assert turn==z and menu[u][0]==0
        ctx=point_of_use(a,st,w)
        key0=(t,ctx)
        val=menu[u][1]
        if key0 not in index:
            index[key0]=len(index);requests[t][ctx]=[len(index)-1,val,[]]
        i,price,entries=requests[t][ctx]
        assert price==val
        entries.append((s,m,idx,key))
    print('coverage',a,len(index),sum(len(r[2])for items in requests.values()for r in items.values()),flush=True)
    extra=0;stats=[];done=[];cache={};high=0;count=0;prev=0
    version='k'+str(op.width(a,max(requests)))
    def new(v):
        exe=location(v)
        assert digest(exe)==read(OLD/'LOCK-CACHE.json')['sha256'][exe.relative_to(R.parent).as_posix()]
        return Packed(v)
    with closing(new(version))as oracle:
        for t in sorted(requests,reverse=True):
            def J(g,b,h,e,d):
                nonlocal count,high,prev
                key=(t,g,b,h,e,d)
                if key in cache:return cache[key]
                if not count%25:safe(False)
                l,u,*_=oracle.call(int(count==0),a,t,g,b,h,e,d,False)
                count+=1
                high=max(high,peak(oracle.p));assert high<5.5e9
                if high>4.1e9 and count-prev>50:
                    oracle.close();oracle.__init__(version);prev=count
                if l!=u:
                    stats.append([t,g,b,h,e,d,l,u])
                    for inc in (3,6):
                        with closing(new('k'+str(op.width(a,t+inc))))as more:
                            l,u,*_=more.call(1,a,t+inc,g,b,h,e,d,False)
                            assert peak(more.p)<5.5e9
                        if l==u:break
                assert l==u,(key,l,u)
                cache[key]=F(l)
                return cache[key]
            for ctx,(i,price,entries)in requests[t].items():
                z=terms(a,ctx,J)
                assert z[3]==price,(a,i,z[3],price)
                done.append([i,t,ctx,[str(x)for x in z],entries])
                if small and len(done)>=3:
                    print(version,count,high,[list(map(float,map(F,x[3])))for x in done])
                    return
            print(a,t,count,len(done),high,round(time.perf_counter()-t0),flush=True)
    assert len(done)==len(index)
    with gzip.open(out,'xb',compresslevel=2)as fp:fp.write(orjson.dumps(dict(a=a,rows=done,pending=stats)))
    dump(marker,dict(v=version,count=count,peak=high,extra=len(stats),cases=len(done),Q=digest(result(a)),sha=digest(out),elapsed=time.perf_counter()-t0))
def run():
    # Stagger with original exact readers and respect the independent stop margin.
    for a in [18,14,15,20,21,23,19,24]:
        if now()>HAND:return
        while ram()<8.e9:safe(False);time.sleep(30)
        local(a)
if __name__=='__main__':
    if 'register'in sys.argv:lock()
    elif len(sys.argv)>1:local(int(sys.argv[1]),True)
    else:run()
