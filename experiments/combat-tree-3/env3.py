"""Read archived work by absolute path. Run outputs are strictly append-only."""
import sys,os
from pathlib import Path
HOME=Path(__file__).resolve().parent
V5=HOME.parent/'combat-nnue-5'
sys.path.insert(1,str(V5))
from env5 import (LOG,ROOT,ASSET,Z,G1,check_v2,digest,sha,raw,number,now,watch,
                  json,io,csv,shutil,time,subprocess,gzip,Counter,defaultdict,contextmanager)
import env5
OUT=LOG/'combat-tree-3'/os.environ.get('TREE3_RUN','run01')
assert __debug__ and OUT.resolve().parent==LOG/'combat-tree-3'
DOC=ROOT/'docs/combat-tree-3' if OUT.name=='run01' else OUT/'tables'
KIT=OUT/'kit/COMBAT-TREE-3'
sys.path.insert(1,str(KIT))
B=LOG/'combat-nnue-5/run01'
L8=LOG/'combat-solve-8/run01'
G3=LOG/'combat-optimal-5/run01/build/g3'
SIM=LOG/'combat-por-2/run01/build/guarded/simulation'
BASE='78319a751542b967efbc4e3d2c65e50a5de553e3'
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
env5.OUT=OUT;env5.DOC=DOC
get,save,table,tab,guard=env5.get,env5.save,env5.table,env5.tab,env5.guard
def pins():
    check_v2()
    assert digest(B/'closed.json')=='998fa0c7ab3f0fdfb63d7ce61419c3ee26f5af82f26f915d09c22950c688bc52'
    import bridge3
    x=bridge3.preflight(ROOT,ASSET)
    assert set(x['weights'].values())=={'ok'} and all(x['source_present'].values())
    assert digest(B/'math/net3/serve.exe')==get(B/'lock.json')['integrity'][str(Path('math/net3/serve.exe'))]
    assert get('start.json')['base']==BASE
    for row in (KIT/'SHA256SUMS').read_text().splitlines():
        h,f=row.split();assert digest(KIT/f)==h
    return x
def base():
    import acquire
    t=acquire.base()
    t.b.OUT=t.c.OUT=OUT;t.b.DOC=t.c.DOC=DOC
    return t
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def unpackword(x,n):return list(x.to_bytes(n,'little'))
def post(p,data):
    p.stdin.write(data+b'\n');p.stdin.flush()
    line=p.stdout.readline()
    if not line:raise RuntimeError('subprocess exited '+str(p.args))
    return line
