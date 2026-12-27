"""Pin the original assembler's product. Only add offline commands."""
from env4 import *
import build1 as b
def make(label):
    guard()
    src=Z3/'v1/experiment.rs'
    assert digest(src)=='7c76e885f3b86903297bbf05815aab635132251a08429f7059657a40863b1916'
    s=src.read_text()
    s=b.replace(s,'pub(super) fn execute(){',(HOME/'src/search.rs').read_text()+'\npub(super) fn execute(){')
    s=b.replace(s,'"bench"=>benchmark','"upgrade"=>upgrade(&g,initial,&net,&mut x),\n            "bench"=>benchmark')
    d=OUT/label
    d.mkdir()
    save(d/'experiment.rs',s.encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(label,pin(d/'full.exe'))
if __name__=='__main__':make(sys.argv[1])
