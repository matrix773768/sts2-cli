"""Host shared only by the new isolated studies. Run with python -B -X utf8."""
from pathlib import Path
import os,sys,time,subprocess,shutil,csv,math,random,statistics,inspect,itertools,multiprocessing as mp
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,as_completed
for key in ['MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[key]='1'
sys.dont_write_bytecode=True
H25=Path(__file__).resolve().parent
W=next(x for x in H25.parents if (x/'sts2-rep').is_dir())
R=W/'sts2-rep'
sys.path.insert(0,str(R/'experiments/combat-night-20261224'))
import nightfixed as nf,nengine as eng,exportpanel as xp,nmenu,pohost,orjson,gzip
from nbase import T,L,U,A,fh,sha,sig,read,raw,now,guard,health,clock
from nengine import lab,poentry,battle,head,cut
from nmenu import policy
K=L/'combat-kernel-1/run01'
DL=L/'combat-deep-lethal-1/run01'
B=T/'pool/b2'
BASE='7eca67dd763c4eebb31e9468fea5adee6c59d91b'
assert __debug__ and W==eng.W and R==eng.R
def emit(p,x,level=2):
    p=Path(p)
    assert str(p.resolve()).removeprefix(chr(92)*2+'?'+chr(92))==str(p),p
    dst=next(q for q in (K,DL)if q in p.parents)
    assert not (dst/'closed.json').exists()
    p.parent.mkdir(exist_ok=True,parents=True)
    v=x if type(x)==bytes else raw(x)
    if p.suffix=='.gz':v=gzip.compress(v,compresslevel=level,mtime=0)
    if p.exists():assert p.read_bytes()==v,p
    else:
        tmp=p.with_name(p.name+f'.{os.getpid()}.{time.time_ns()}.partial')
        with tmp.open('xb')as f:f.write(v);f.flush();os.fsync(f.fileno())
        tmp.rename(p)
    return sha(v)
def git(*a):return subprocess.check_output(['git','-C',str(R),*a],encoding='utf8').strip()
def ensure(cost=3e9):
    assert (W/'storage-4/closed.json').exists() and (W/'storage-4/reconciled.json').exists()
    delta=read(W/'storage-4/reconciled.json')
    assert delta['pending']==delta['unexplained']==0
    return guard(cost)
def panel():
    base=read(B/'verified.json')
    assert base['sha']==fh(B/'done.json') and base['count']['indexed']==32768
    pool,rows=xp.roster('b2',32768)
    assert len({r['entry_key']for r in rows})==len(rows)==32768
    assert len({r['world_key']for r in rows})==6265
    aliases={}
    for m in {r['world_key']for r in rows}:
        c=nf.canon(pool[m][2]);assert c['master']==m==aliases.setdefault(c['low32'],m)
    return pool,rows
def cell(r):return r['act']+'/'+r['room']
def bound(r,a,x):
    j=int(r['j']);m=r['world_key'];s=xp.bound(m,x,j,a)
    assert all(r[k]==v for k,v in s.items())
    return poentry.encounter(a,j)
def split(rows,count,ban=set(),salt='Kernel25'):
    cells=defaultdict(list)
    for r in rows:
        if r['world_key'] not in ban:cells[cell(r)].append(r)
    assert len(cells)==8
    for k in cells:cells[k].sort(key=lambda r:sig([salt,r['entry_key']]))
    out=[cells[k][j]for j in range(count)for k in sorted(cells)]
    return out
def prep(path,binary,spec):
    ensure()
    m=read(U/'build.json');m['binary']=binary
    assert fh(A/binary['path'])==binary['sha256']
    assert not path.exists(),path
    emit(path/'build.json',m);emit(path/'start.json',dict(at=now(),**spec))
def boot(path,slots=None,mask=6):
    global current
    ensure();current=path
    eng.HOME=next(d for d in (K,DL)if d in path.parents);eng.put=emit
    eng.boot(path,slots,mask)
    import atexit
    atexit.register(lab.live.nv.LAB.close)
    emit(path/'ready'/f'{os.getpid()}.json',dict(at=now(),slot=lab.slot,group=mask))
def jobs_for(rows):
    pool,base=panel()
    listed={r['entry_key']:r for r in base}
    groups=defaultdict(list)
    for i,r in enumerate(rows):
        assert r==listed[r['entry_key']]
        groups[r['world_key']].append((i,r))
    return [(m,pool[m],g)for m,g in groups.items()]
def loadfight(r,x):return bound(r,xp.getdata(x),x)
def sources(directory):return {p.name:fh(p) for p in directory.iterdir()if p.suffix in ('.rs','.py')}
def pair_eq(a,b):
    # Full recursive comparison after discarding clocks and private search instrumentation only.
    def obj(x):
        w=x['world'];p=x.get('proof',{})
        core=[w.get(k) for k in ('world','tape','settled','ov_end','ov_fights','act2_milestones','hash','audit_root_public','cards')]
        z=w['por'];r=x['result']
        return eng.scrub([core,w['search_log'],z['cHead'],z['additional'],r['b_receipts'],r['c_receipts'],
                     x['lanes'],[p.get(k) for k in ('trace','settlement','boundary','counts')]]),[v.get('submission') for v in w['search_log']]
    return obj(a)==obj(b)
def elapsed_store(path):return sum(p.stat().st_size for p in path.rglob('*')if p.is_file())
def launch(path,fun,jobs,n,initializer,extra=(),reserve=4e9):
    t=clock();chosen=[]
    for job in jobs:
        f=path/'parts'/(job[0]+'.gz')
        if f.exists():
            v=read(f);assert v['job']==sig(job)and v['start']==fh(path/'start.json')
        else:chosen.append(job)
    print(now(),path.name,'remaining',len(chosen),'workers',n,flush=True)
    if chosen:
        ctx=mp.get_context('spawn')
        with ProcessPoolExecutor(n,mp_context=ctx,initializer=initializer,initargs=(path,ctx.Value('i',0),*extra))as pool:
            batches=iter(chosen);todo={}
            while True:
                ensure(reserve)
                for j in itertools.islice(batches,n*2-len(todo)):
                    todo[pool.submit(fun,j)]=j[0]
                if not todo:break
                f=next(as_completed(todo));ident=todo.pop(f)
                assert f.result()==ident
                if not hasattr(launch,'count'):launch.count=0
                launch.count+=1
                if launch.count%50==0:print(now(),launch.count,'groups',round(clock()-t,1),flush=True)
    if not (path/'done.json').exists():
        files={j[0]:fh(path/'parts'/(j[0]+'.gz'))for j in jobs}
        emit(path/'done.json',dict(start=fh(path/'start.json'),files=files,seconds=clock()-t,new=len(chosen),stop=now()))
    print(now(),path.name,len(jobs),round(clock()-t,2),flush=True)
def publish(path,job,rows):
    ensure()
    emit(path/'parts'/(job[0]+'.gz'),dict(start=fh(path/'start.json'),job=sig(job),rows=rows))
    return job[0]
