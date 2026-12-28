"""TREE-2 public-only offline host. Heavy outputs never use historical locations."""
from pathlib import Path
import sys, os
HERE=Path(__file__).resolve().parent
T=HERE.parent/'combat-tree-1'
sys.path.insert(1,str(T))
import envtree as E
Z=E.LOG/'combat-tree-1/run01'
E.HOME=HERE
E.OUT=E.env1.OUT=E.LOG/'combat-tree-2-night'/os.environ.get('TREE2_RUN','run01')
assert __debug__ and E.OUT.resolve().parent==E.LOG/'combat-tree-2-night'
E.DOC=E.env1.DOC=E.ROOT/'docs/combat-tree-2-night' if E.OUT.name=='run01' else E.OUT/'tables'
E.BASE='bb03e9bedd7b91d23e2a86215edd6d609be91149'
from envtree import *
TZ=ROOT/'docs/combat-tree-1'
C1='69d1c6d61f613757047864964912af2ac7f3f1a4663add7dff94c1756ae10cbd'
def old(name):
    return get(Z/name)
def precheck():
    assert digest(Z/'closed.json')==C1
    manifest=old('closed.json')
    refs={ROOT.parent/k:h for k,h in manifest['inputs'].items()}
    for k,f in [('private',Z),('code',T),('docs',TZ)]:
        for a,(size,h) in manifest[k].items():
            assert (f/a).stat().st_size==size,a
            assert refs.setdefault(f/a,h)==h
    for f,h in refs.items():assert digest(f)==h,f
    return {k:len(v) for k,v in manifest.items()}
def oldrows():
    return {r['rank']:r for r in old('pool.gz')['rows']+old('old.gz') if not r.get('compact_alias') and not r.get('public_alias')}
if __name__=='__main__':
    v=precheck()
    print(v,watch())
    save('tree1.json',dict(counts=v,manifest=C1,base=BASE))
