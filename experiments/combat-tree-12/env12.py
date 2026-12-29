"""TREE-12. Parent data are read-only. No new world generation."""
from pathlib import Path
import sys
BASE12=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE12.parent/'combat-tree-11'))
import env11 as prev
from env11 import *
HOME=BASE12
OUT=LOG/HOME.name/'run01'
DOC=ROOT/'docs'/HOME.name
HEAD='d50e5ee36884fb2735628c47928f126f3bfdb3c6'
PARENT='fd49dbaaee048571e4bc1f71c581b217f3ca201c61c8ae45b8a46bc0e5a3ea6a'
PLAN='bdce6b50bb4ceb573fe3392598ce12535a28457112d1235466e4c86137a32178'
def verify():
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')==BRANCH
    assert digest(prev.OUT/'closed.json')==PARENT and digest(ten.OUT/'assignment.json')==PLAN
    assert digest(ROOT/'configs/rep-outer-official.json')==nine.get('start.json')['config']
def guard(start=False):
    z=watch()
    assert z['free']>(75 if start else 72)*10**9 and z['ac']==1 and z['ram']>=4*10**9,z
    assert not any((OUT/k).exists() for k in ('hold','closed.json'))
    return z
def save(key,obj):
    guard()
    p=OUT/key
    assert OUT in p.parents and p.resolve()==p and not p.exists(),p
    write(p,obj)
    return digest(p)
def get(k):return read(OUT/k)
def inputs():
    import host10 as h
    h.pv.ac.OUT=h.pv.h.OUT=OUT
    h.p.guard=guard
    return h
if __name__=='__main__':
    verify()
    assert not git('diff','--cached','--name-only')
    h=inputs()
    assets=h.math8.inputs()
    assert assets==ten.get('freeze.json')['binds']['assets']
    info('start',save('start.json',dict(at=now(),head=HEAD,parent=PARENT,plan=PLAN,assets=assets,
       resources=guard(True),branch=BRANCH,initial=git('status','--short'),protocol='One mathematical tree. No policy routing. TREE8 DEV only for development. Reuse both historic panels solely for regression. Act I coverage and survival first. Then Act II. No fallback.')))
