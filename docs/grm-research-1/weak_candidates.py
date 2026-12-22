"""Enumerate legal read-once field clauses. Does not load the teacher, its coordinates or the dev set."""
from lab import *
from itertools import permutations,combinations,product
from functools import lru_cache
from numbers_io import forms
HOME=D/'weak'
def read_train():
    m=js('weak-input.json');p=HOME/'training.gz'
    assert fh(p)==m['data']['training']
    return unpack(p)
def replace(f,ids):
    order=iter(ids)
    def walk(e):
        if e=='v':return int(next(order))
        return (e[0],walk(e[1]),walk(e[2]))
    return walk(f)
def norm(f):
    if isinstance(f,int):return f
    t,a,b=f
    a=norm(a);b=norm(b)
    if t==2:return (t,a,b)
    v=[]
    for p in a,b:
        if not isinstance(p,int)and p[0]==t:v+=list(p[1:])
        else:v.append(p)
    return (t,*sorted(v,key=str))
def sequences(f):
    seq=[]
    def walk(e):
        if isinstance(e,int):return e
        a=walk(e[1]);b=walk(e[2]);seq.append((e[0],a,b))
        return len(seq)+3
    walk(f);return seq
@lru_cache(None)
def programs():
    out={}
    for k in range(1,5):
        for f in forms(k):
            for p in permutations(range(k)):
                tree=replace(f,p)
                out.setdefault(norm(tree),(k,tree))
    return list(out.values())
def interpret(tree,x):
    if isinstance(tree,int):return x[...,tree]
    op,l,r=tree
    a=interpret(l,x);b=interpret(r,x)
    return a+b if op==0 else a*b if op==1 else np.maximum(a-b,0)
def instantiate(j,fields):
    def sub(e):
        return fields[e] if isinstance(e,int)else(e[0],sub(e[1]),sub(e[2]))
    return sub(programs()[j][1])
def compile_tool():
    exe=HOME/'clauses.exe'
    if not exe.exists():
        compiler=Path(shutil.which('g++')).resolve()
        args=[str(compiler),'-O3','-std=c++17','-static','-o',str(exe),str(X/'weak_scan.cpp')]
        p=subprocess.run(args,capture_output=True,cwd=X/'tmp',timeout=60)
        if p.returncode:raise RuntimeError(p.stderr[:600])
        put(HOME/'compiler.json',dict(version=subprocess.check_output([compiler,'--version']).decode('ascii','replace').splitlines()[0],options=args[1:4],source=fh('weak_scan.cpp'),exe=fh(exe)))
    assert js(HOME/'compiler.json')['source']==fh('weak_scan.cpp')and js(HOME/'compiler.json')['exe']==fh(exe)
    return exe
def initial():
    # Only the first course and the presence of roles are visible here.
    pool=[(q,w,y)for c,q,w,y in read_train()if c==0 and q[1:3]==[-1,-1]]
    gs=sorted(set(q[4]for q,_,_ in pool))
    ds=sorted(set(q[5]for q,_,_ in pool))
    rs=sorted(set(q[3]for q,_,_ in pool))
    assert len(gs)==2 and len(ds)==len(rs)==1
    hypotheses=list(product(permutations([0,1]),permutations(range(4))))
    return pool,gs,ds,rs,hypotheses
def evidence(attrs):
    pool,gs,ds,rs,hypotheses=initial()
    bits=defaultdict(int)
    for i,(controls,reducers)in enumerate(hypotheses):
        for g in gs:
            for f in range(4):bits[g,f,controls[gs.index(g)],reducers[f]]|=1<<i
    lines=[]
    def add(*x):lines.append(' '.join(map(str,x)))
    add(len(programs()),len(attrs),len(hypotheses))
    for n,tree in programs():
        edges=sequences(tree)
        add(n,*[v for u in edges for v in u])
    p=js('weak-input.json')['roles']
    for a in attrs:
        own=[r for r in pool if r[0][0]==a]
        own.sort(key=lambda z:-z[2])
        add(a,len(own))
        for q,(_,table0),y in own:
            add(len(table0),y)
            for r in table0:add(int(r[p['cost']]<=r[p['energy']]),*r)
            add(*[bits[q[4],q[6],s,f]for s in [0,1]for f in range(4)])
    return ('\n'.join(lines)+'\n').encode()
def run(mode):
    p=compile_tool()
    attrs=[0]if mode=='first'else list(range(12))
    z=evidence(attrs)
    print('forms',Counter(k for k,v in programs()),'bytes',len(z),flush=True)
    t=time.perf_counter()
    res=subprocess.run([p],input=z,capture_output=True,cwd=X/'tmp',timeout=120)
    if res.returncode:raise RuntimeError((res.returncode,res.stderr[:500]))
    elapsed=time.perf_counter()-t
    total=list(map(int,res.stderr.decode().split()))
    data=[[int(a)for a in k.split()]for k in res.stdout.splitlines()]
    assert len(data)==total[-1]
    counts=np.zeros((12,48),np.int64)
    for a,j,b,c,d,e,g in data:
        for i in range(48):
            if(g>>i)&1:counts[a,i]+=1
    ok=np.where((counts[attrs]>0).all(0))[0].tolist()
    print('seconds',round(elapsed,2),total,'consistent',ok,counts[attrs][:,ok].T[:4].tolist())
    print('matches',Counter(n[0]for n in data))
    out=HOME/mode
    put(out/'candidates.gz',data)
    put(out/'note.json',dict(features=sha(z),provenance=fh('weak_candidates.py'),forms=sha(raw(programs())),work=total,results=fh(out/'candidates.gz'),ok=ok,counts=counts.tolist(),elapsed=elapsed))
    safety()
if __name__=='__main__':
    with job('weak-scan-'+sys.argv[1]):run(sys.argv[1])
