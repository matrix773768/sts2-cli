"""Physical carrier setup. Do not import this file from the policy kernels."""
import clock7 as clk
import sys,os,hashlib,subprocess,json,time,csv,gzip,io,shutil,statistics as st,orjson
from pathlib import Path
from contextlib import ExitStack,closing
from collections import Counter,defaultdict
from time import perf_counter_ns as tick
from clock7 import X,D,BASE,pulse,state
F=X.parent/'combat-frontier-6'
assert not os.getenv('F6_SPACE')and not os.getenv('F5_REPLAY')
sys.path.insert(0,str(F))
import lab_f6 as six,host_f6 as host6
from lab_f6 import old,host5,get,digest,encode,sig,be,pv,prev,port,PC,bind,compare,L,A,R,CELLS
sys.path.insert(0,str(X))
W6=six.W;H6=six.SEA;D6=six.D
W5=six.ROOT;H5=six.LIB
g=os.environ.get('F7_SPACE','')
assert not g or (g.isidentifier()and len(g)<=20 and g!='run01')
H=old.HOST=host5.HOST=host6.HOST=clk.H=(clk.H.parent/g if g else clk.H)
W=old.W=host5.W=host6.W=clk.W=(clk.W.with_name(clk.W.name+'-'+g)if g else clk.W)
old.D=D
P2=L/'combat-tree-8-night/run01/p2/dev'
def guard(start=False):
    v=old.guard(start)
    if start:
        assert clk.state()['left']>0
    return v
setup=old.setup
def log(path,data):
    assert W in path.resolve().parents or H in path.resolve().parents or not g and D in path.resolve().parents
    old.record(path,data)
def table(label,entries):
    assert not g
    old.table(label,list(entries))
def read(name):
    return list(csv.DictReader((D/(name+'.csv')).open(encoding='utf-8-sig')))
def stamp(name,plan,extra=(),modules=None):
    assert not g
    files=[p for p in X.iterdir()if p.is_file()and(not modules or p.name in modules)]
    log(D/(name+'.json'),dict(parent=BASE,clock=pulse(name,True),plan=plan,files={
        p.relative_to(R.parent).as_posix():digest(p)for p in files+list(extra)}))
def checkpins(label):
    obj=get(D/(label+'.json'))
    assert all(digest(R.parent/q)==h for q,h in obj['files'].items())
    return obj['plan']
def entry(r,probe):
    path=P2/f"{r['i']:04}.gz"
    assert digest(path)==r['prefix']
    q=pv.from_p2(probe,'dev',(r['i'],r['j']))
    assert (str(q['prefix']['act'])+q['prefix']['room'])==r['cell']
    s=get(path)['master']
    assert q['donor']==pv.sha(s.encode())[:16]
    return q
def bdata(r):
    path=P2/f"{r['i']:04}.gz"
    assert digest(path)==r['prefix']
    b=pv.slim(get(path)['world'],r['j'])
    assert str(b['act'])+b['room']==r['cell']
    return b
def pack(name,roster):
    assert len(roster)==len({v['id']for v in roster})
    log(H/(name+'.gz'),[(r,bdata(r))for r in roster])
def panel(name):
    p=H/(name+'.gz')
    if not p.exists()and g:p=H.parent/'run01'/p.name
    return get(p)
def domains():
    return get(H/'domains.json')
def split(arm):
    return domains()[arm]
def ident(id,arms=('dev','reg')):
    return next(r for a in arms for r in split(a)if r['id']==id)
def ensureprep():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
    assert subprocess.check_output(['git','branch','--show-current'],cwd=R).decode().strip()=='research/m1-rep-9d2a'
    guard(True)
