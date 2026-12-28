"""Read-only ancestor bindings. Redirect only new logs and tables to a fresh slot."""
import sys,os
from pathlib import Path
T4=Path(__file__).resolve().parent.parent/'combat-tree-4'
sys.path.insert(1,str(T4))
import runner4 as old,env4
from env4 import *
from concurrent.futures import ThreadPoolExecutor
from statistics import mean,median
import zipfile
HOME=Path(__file__).resolve().parent
R4=env4.OUT
V35=Z/'v35p'
S8=LOG/'combat-solve-8/run01'
BASE='16b3b5ed427f7bf07059f71b8074cefa59dd96f0'
OUT=LOG/'combat-tree-5'/os.environ.get('TREE5_RUN','run01')
assert OUT.resolve().parent==LOG/'combat-tree-5' and __debug__ and R4.name=='run01'
DOC=ROOT/'docs/combat-tree-5'if OUT.name=='run01'else OUT/'tables'
KIT=OUT/'kit'
sys.path.insert(1,str(KIT))
env5.OUT=OUT;env5.DOC=DOC
LOADER=R4/'build/v1'
LIB=SRC/'libcombat_math_engine.rlib'
MODELS=[51,173,'aJ51','aJ173']
CONF=dict(E=[0,58],J51=[7,50],J173=[8,50])
def ro(name):return get(R4/name)
def group(name):return ro(f'groups/{name}.gz')
def pins():
    env4.pins()
    assert digest(R4/'closed.json')=='9e0fad4bc52496c14cf12d66b1ec71fa2bda5acf7eec221237356960c02fb51a'
    assert digest(LOADER/'serve.rs')==ro('build/v1/meta.json')['source']
    assert digest(LIB)==ro('build/v1/meta.json')['lib']
    assert ro('lock.json')['modelSHA'][:4]==[digest(Path(n))for n in old.weights(MODELS).split(os.pathsep)]
    assert digest(V35/'service.exe')==get(V35/'build.json')['service']
    for row in (KIT/'SHA256SUMS').read_text().splitlines():
        h,n=row.split();assert digest(KIT/n)==h
def launch(path):
    guard();path=Path(path)
    assert digest(path)=='4d940d1b91281edc5003f1f37c78a12e399007a8619a932c1fbaaacca2ebb9f7'
    with zipfile.ZipFile(path)as z:
        for n in z.namelist():
            assert n==Path(n).name
            save(KIT/n,z.read(n))
    pins()
    assert subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()==BASE
    ref=get(V35/'build.json')
    delta={}
    for n,h in ref['lib'].items():
        f=Path(n).name;a=V35/'engine'/f;b=SRC/'engine'/f
        assert digest(a)==h
        if digest(b)!=h:
            assert b.read_bytes().startswith(a.read_bytes())
            delta[f]=b.read_bytes()[a.stat().st_size:].decode()
    assert list(delta)==['lib.rs']and 'show5'in delta['lib.rs']and 'intent5'in delta['lib.rs']
    w=ro('design.json')['input']
    hist={r['master']for g in get(H/'roster.gz')['data'].values()for r in g}
    size={};risk=set()
    for name in ('dev','diag','test','native'):
        assert digest(R4/f'groups/{name}.gz')==w[name]
        rows=group(name);pool={r['master']for r in rows}
        assert not pool&(hist|risk)and len(pool)==len(rows)
        risk.update(pool)
        size[name]=len(rows)
        for r in rows:assert len(r['state'])==387 and not r['state'][124]
    assert ro('checks/cross.json')['roles']['banned']==len(hist)
    rec=dict(at=now(),began='2026-12-28T15:57:37+08:00',free=watch(),branch='research/m1-rep-9d2a',base=BASE,package=digest(path),
      ancestors=ro('start.json')['versions'],weights=ro('lock.json')['modelSHA'][:4],roles=w,sizes=size,delta=delta,files=len(ref['lib']),
      driver=digest(V35/'service.exe'),lib=digest(LIB),oldlib=digest(V35/'libcombat_math_engine.rlib'),tags=ref['tags'])
    print(rec['sizes'],len(ref['lib']),delta);print(save('start.json',rec))
if __name__=='__main__':launch(sys.argv[1])
