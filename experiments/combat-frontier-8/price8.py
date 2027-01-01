"""Offline replay using the independent OP4 rules and exact rational chance.
The solver is a separate, stdin-only child. No scores or observations supplied after launch."""
from lab8 import *
from wire8 import request
sys.path.insert(0,str(E.parent/'combat-frontier-2'))
from duolive import op
from trial import peak
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import concurrent.futures as cf
from hashlib import sha256
PAIRS=list(itertools.product(range(39,43),range(47,50)))
DECKS=(3,5,6,8,9,11,12,13,14,15,16,17,18,19,20,21,23,24,25,26,27)
CUT=(15,14,19,18,23,20,24,21)
def pack(counts):return sum(x<<(6*j)for j,x in enumerate(counts))
@lru_cache(None)
def encode(v):return pack(v)
@lru_cache(None)
def steps(w):
    out=[]
    while w:
        k,t=divmod((w&63)-1,2);assert 0<=k<10 and k!=3
        c=op.LET[k];out.append(c+str(t)if c in 'SBHIP'else c);w>>=6
    return out[::-1]
def exact(a,hp,lines):
    [g0]=[g for g in op.roots(19)if g[1:3]==hp]
    pending={};mass=Counter();end=loss=F(0);cnt=draw=last=0;error=0.
    def insert(t,g,h,b,e,d,v):
        k=(t,*g[1:5],g[10]//3*2,*g[8:10],encode(h),encode(op.active(a,g[-1])),encode(b),0,e,d,3-e)
        row=(g,h,b,e,d)
        assert pending.setdefault(k,row)==row
        mass[k]+=v
    def deal(t,g,b,w):
        v,n=op.draws(a,g[-1],b);assert sum(x[-1]for x in v)==n
        for h,r,m in v:insert(t,g,h,r,3,0,w*m/n)
    deal(0,g0,op.deck(a),F(1))
    for line in lines:
        tag,key,*r=line.split()
        assert key.decode()=='.'.join(map(str,hp))
        if tag==b'S':
            assert not pending and not mass and end==1 and cnt==int(r[0])
            assert abs(float(loss)-float(r[1]))<1.e-8 and abs(float(r[2])-1)<1.e-8 and error<1.e-10
            return dict(hp=key.decode(),cost=str(loss),status='ok',states=cnt,active=draw,maxturn=last,
                err=error,visits=int(r[3]),memo=int(r[4]),elapsedNs=int(r[-1]))
        assert tag==b'P'and len(r)==20 and int(r[17])==0
        k=tuple(map(int,r[:15]));t=k[0];last=max(t+1,last)
        g,h,b,e,d=pending.pop(k);w=mass.pop(k);assert w>0
        error=max(error,abs(float(w)-float(r[15])))
        commands=steps(int(r[16]))
        seq=commands+['E']
        paid,out,n,used=op.boundary(a,g,h,b,e,d,seq)
        # Trailing non-attacks planned beyond a lethal hit are never submitted.
        if used<len(commands):assert not out and all(u in ['D','R','V','F']for u in commands[used:])
        if used<=len(commands)and out:assert used==len(commands)
        assert int(r[18])==paid and math.isfinite(float(r[19]))
        cnt+=1;loss+=paid*w
        if not out:end+=w;continue
        assert sum(y[-1]for y in out)==n
        for change,gg,bb,hh,ee,dd,u in out:
            if change:deal(t+1,gg,bb,w*u/n)
            else:insert(t,gg,hh,bb,ee,dd,w*u/n);draw+=1
    raise ValueError('no final mass')
def launch(exe,raw):
    s=guard();start=time.perf_counter()
    with subprocess.Popen([exe],stdin=-1,stdout=-1,stderr=-1,env=dict(os.environ,RUST_BACKTRACE='0'))as p:
        try:
            while True:
                try:data,err=p.communicate(raw,timeout=2);break
                except subprocess.TimeoutExpired:
                    raw=None;guard(False);assert peak(p)<4.5e9
            mem=peak(p)
            assert not p.returncode,(p.returncode,err[:400])
        finally:
            if p.poll()is None:p.kill()
    return data,mem,time.perf_counter()-start
def batch(params):
    tag,exe,a,arm,lo,hi,reverse=params
    folder=W/tag/arm
    path=folder/f'{a}-{lo}-{hi}.gz';end=path.with_suffix('.ok')
    if end.exists():
        obj=get(end);assert digest(path)==obj['sha'] and obj['run']==list(params)
        return obj
    guard()
    req=request(op.deck(a),PAIRS[lo:hi],arm,reverse=reverse).encode()
    binary=W/'bin'/(exe+'.exe')
    assert digest(binary)==get(binary.with_suffix('.json'))['sha']
    start=time.monotonic()
    data,mem,wall=launch(binary,req)
    put(path,gzip.compress(data,compresslevel=1,mtime=0))
    now=time.monotonic()
    stream=io.BytesIO(data)
    todo=PAIRS[lo:hi][::-1]if reverse else PAIRS[lo:hi]
    results=[dict(a=a,method=arm,**exact(a,hp,stream))for hp in todo]
    assert stream.read()==b'.\n'
    obj=dict(run=params,seconds=wall,peak=mem,reader=time.monotonic()-now,
        total=time.monotonic()-start,results=results,sha=digest(path),query=sha256(req).hexdigest(),when=guard(False))
    log(end,obj)
    return obj
def jobs(phase,tag,exe):
    if phase=='pilot':return [(tag,exe,j,'D21',0,1,False)for j in (3,14,21,26)]
    return [(tag,exe,a,m,i,i+4,False)for a in DECKS for m in
        (['D21']if phase=='full'else ['K21']+(['D20','D10','D00','F00']if a in CUT else []))
        for i in range(0,12,4)]
def main(phase,tag,exe='proto',threads='2'):
    assert phase in ['pilot','full','compare'] and tag.isidentifier()
    if phase!='pilot':
        spec=verify('M_LOCK');assert spec['engine']==exe
    todo=jobs(phase,tag,exe)
    start=tick(tag,True);items=[]
    with ProcessPoolExecutor(int(threads))as pool:
        pending=[pool.submit(batch,q)for q in todo]
        for i,f in enumerate(cf.as_completed(pending)):
            obj=f.result();items+=obj['results']
            if phase=='pilot'or i%5==0:
                tick(tag)
                print(i,len(todo),obj['run'][2:5],round(obj['seconds'],2),round(obj['reader'],2),round(obj['peak']/1e6,1),round(time.monotonic()-start['clock']),flush=True)
    assert len(items)==sum(q[5]-q[4]for q in todo)
    table(tag.upper(),sorted(items,key=lambda u:(u['method'],u['a'],u['hp'])))
    log(H/(tag+'.json'),dict(args=sys.argv[1:],start=start,end=tick(tag),count=len(items)))
if __name__=='__main__':main(*sys.argv[1:])
