"""Instrument the frozen executable with new, isolated TREE commands."""
from envtree import *
import build1 as b
def src():
    f=Z3/'v1/experiment.rs'
    assert pin(f)=='7c76e885f3b86903297bbf05815aab635132251a08429f7059657a40863b1916'
    s=b.replace(f.read_text(),'pub(super) fn execute(){',(HOME/'src/tree.rs').read_text()+'\npub(super) fn execute(){')
    return b.replace(s,'"bench"=>benchmark','"forest"|"branch"|"frozen"=>forest(&g,initial,&net,cmd,&mut x),\n            "bench"=>benchmark')
def make(name):
    guard()
    d=OUT/name;d.mkdir()
    save(d/'experiment.rs',src().encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(name,pin(d/'full.exe'))
if __name__=='__main__':make(sys.argv[1])
