from env2 import *
import build1 as b
def cold():
    guard()
    src=(OUT/'r2/experiment.rs').read_text()
    # No online picker or trial clocks are used for label recomputation.
    src=b.replace(src,'pub(super) fn execute(){',(HOME/'src/cold.rs').read_text()+'\npub(super) fn execute(){')
    src=b.replace(src,'match cmd{\n            "train"=>lesson','match cmd{\n            "attest"=>attest(&g,initial,&net,&mut x),\n            "train"=>lesson')
    d=OUT/'reader'
    d.mkdir()
    save(d/'experiment.rs',src.encode())
    b.compile_one(d,'lib',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'read',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
if __name__=='__main__':cold()
