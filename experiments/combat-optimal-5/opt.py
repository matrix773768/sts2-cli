"""Fifth controlled study. Only J is writable for data. Parent imports remain read-only."""
from pathlib import Path
import sys,os,time,io,random
HOME=Path(__file__).resolve().parent
FOUR=HOME.parent/'combat-optimal-4'
sys.path.append(str(FOUR))
from delta import *
import check5 as spec
J=L/'combat-optimal-5/run01'
DOC=R/'docs/combat-optimal-5'
PACK=W/'CombatLab25/kit/COMBAT-OPTIMAL-5-NIGHT'
NIGHT=L/'combat-night-20261224/run01'
POOL=NIGHT/'pool/b2'
DL=L/'combat-deep-lethal-1/run01'
ORDER=(0,4,7,19)
DECK=spec.DECK
START='2026-12-25T23:49:03+08:00'
MONO=998886.78
def left():return min(36000+MONO-time.monotonic(),36000+datetime.datetime.fromisoformat(START).timestamp()-time.time())
def safe(reserve=4e9):
    free=shutil.disk_usage(J).free
    assert free>70e9+reserve and not (J/'closed.json').exists() and left()>0
    return free
def store(f,v):
    safe()
    f=J/f
    assert J in f.resolve().parents
    f.parent.mkdir(exist_ok=True,parents=True)
    b=v if type(v)==bytes else raw(v)
    if f.suffix=='.gz':b=gzip.compress(b,compresslevel=2,mtime=0)
    if f.exists():assert f.read_bytes()==b,f
    else:
        tmp=f.with_name(f.name+str(os.getpid())+'.partial')
        with tmp.open('xb')as o:o.write(b)
        tmp.rename(f)
    return sha(b)
def publish(name,b):
    p=DOC/name
    b=b if type(b)==bytes else raw(b)
    if p.exists():assert p.read_bytes()==b,p
    else:
        with p.open('xb')as f:f.write(b)
    return sha(b)
def sheet(name,rows):
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    return publish(name+'.csv',out.getvalue().encode())
def boot(tag,label='v1'):
    safe()
    host.K=J
    import inspect
    v=inspect.getsource(host.boot).replace('c.boot(path)','c.boot(path,mask=0)')
    ns=vars(host).copy()
    exec(v,ns)
    ns['boot'](J/f'hosts/{tag}-{time.time_ns()}',label)
    for key in ['c','bb','live','nv','engine']:setattr(host,key,ns[key])
    assert [host.bb.config(k)for k in ('P','RC')]==read(K/'lock.json')['confirmation_lock']['code_and_weights']['cfg']
def panel():
    f=POOL/'bound-v12/bound-32768.csv'
    assert hashfile(f)==read(POOL/'done.json')['files'][f.name]
    v=list(spec.read(f))
    assert len(v)==len({r['entry_key']for r in v})==32768
    return [r for r in v if r['act']=='1'and r['room']in ('Weak','Normal')]
def split():
    return read(J/'split.gz')
def lockread():
    assert hashfile(J/'initial.json')==hashfile(DOC/'INITIAL.json')
    return read(J/'initial.json')
def masters(domain):
    rule=lockread()['initial']['seed_domain_registry']
    lo,hi=rule[domain];ban=set(read(J/'exclude.gz'))
    seen=set()
    for j in range(300000):
        s=lo+int(sha(f'OPT5/v1/{domain}/{j}'.encode())[:12],16)%(hi-lo)
        if s in seen or s in ban:continue
        seen.add(s)
        yield s
