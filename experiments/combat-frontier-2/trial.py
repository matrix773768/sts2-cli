"""Development only. Scores use all paths. Timing streams do not supply a score."""
from pilot import *
import ctypes as ct
def ram():
    state=(ct.c_uint64*8)()
    state[0]=64
    assert ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(state))
    return state[2]
def peak(p):
    d=(ct.c_size_t*10)()
    assert ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(int(p._handle)),ct.byref(d),80)
    return d[1]
def execute(exe,op,i,a,d,h,k,modes,path,hps=None):
    ready()
    runs=path.with_suffix('.run')
    cmd=[str(W/(exe+'.exe')),op,str(i),str(a),hps or health(i,a),str(d),str(h),str(k),modes]
    if path.exists():
        assert runs.exists()
        r=read(runs)
        assert r['rc']==0 and r['cmd']==cmd[1:] and r['sha']==digest(path) and r['binary']==digest(W/(exe+'.exe'))
        return path.read_text('utf8')
    log=dict(cmd=cmd[1:],binary=digest(W/(exe+'.exe')),utc=now(),ram=ram(),free=free())
    assert log['ram']>5e9
    t=time.perf_counter()
    with path.open('xb') as fp:
        p=subprocess.Popen(cmd,stdout=fp,stderr=subprocess.PIPE)
        while True:
            try:
                rc=p.wait(timeout=4);break
            except subprocess.TimeoutExpired:
                if free()<72e9 or ram()<4e9 or peak(p)>5.5e9:
                    p.terminate();rc=p.wait();break
        error=p.stderr.read().decode('utf8','replace')
        log.update(rc=rc,peak=peak(p),elapsed=time.perf_counter()-t,error=error)
    dump(runs,dict(log,sha=digest(path)))
    if rc!=0:raise RuntimeError(log)
    return path.read_text('utf8')
def scores(raw,i,a):
    data=[r for r in csv.reader(raw.splitlines()) if r[0]=='FLOW']
    out=[]
    for name in dict.fromkeys(r[1]for r in data):
        block=[x for x in data if x[1]==name]
        rs=roots(i,a)
        assert [int(x[2])for x in block]==[int(x['root'].split('.')[1])for x in rs]
        cost=sum(float(x[3])*float(F(y['weight'])) for x,y in zip(block,rs))
        mass=max(float(x[4])for x in block)
        out.append(dict(i=i,a=a,name=name,J=cost,ref=float(ref(i,a)),R=cost-float(ref(i,a))if not mass else None,mass=mass,states=sum(int(x[7])for x in block),ms=sum(int(x[8])for x in block)/1e3,work=block[-1][11],arcs=block[-1][13]))
    return out
def namepath(tag,op,i,a):return W/f'{tag}-{op}-{i}-{a}.csv'
def suite(tag,j,modes,exe='dev1',h=7):
    i,a=j
    n=18 if i==0 else 28
    results={}
    for op,k in [('bench',4),('flow',1)]:
        path=namepath(tag,op,i,a)
        raw=execute(exe,op,i,a,n,h,k,modes,path)
        if op=='bench':
            results={m:round(statistics.mean(int(r[8])/1e6 for r in csv.reader(raw.splitlines())if r[3]==m),3)for m in modes.split(',')}
            print(j,'bench',list(results.values()),flush=True)
        else:
            ans=scores(raw,i,a)
            for r in ans:r['bench_ms']=results[r['name']]
            print(j,'R',[round(r['R'],5)if r['R']!=None else 'tail' for r in ans],flush=True)
            return ans
def trial():
    tag='dev1'
    modes='C00,C10,C20,C11,C21,C22,C30,C31,C32,C33'
    lock('C1',dict(dev=dev,modes=modes,h=7,semantics='Cxy x true future supplies, first y have physical bonus draws, then full-bag iid non-curse capacities. Current action binding always through the next true observation. Costs rough for development only.'),[W/'dev1.exe'])
    with ThreadPoolExecutor(3) as p:
        rows2=list(p.map(lambda j:suite(tag,j,modes),dev))
    save(D/'PILOT.csv',itertools.chain.from_iterable(rows2))
if __name__=='__main__':trial()
