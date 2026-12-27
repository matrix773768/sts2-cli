from compile4 import *
def make():
    guard()
    d=OUT/'reader';d.mkdir()
    f=Z3/'reader/reader.rs'
    assert pin(f)==get(Z3/'closed.json')['private']['reader/reader.rs'][1]
    s=b.replace(f.read_text(),'pub(super) fn execute(){',(HOME/'src/check.rs').read_text()+'\npub(super) fn execute(){')
    s=b.replace(s,'"check"=>replay_whole','"reprice"=>cold4(&g,initial,&net,&mut x),\n            "check"=>replay_whole')
    save(d/'reader.rs',s.encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','reader.rs','-o','full.exe'])
    print(pin(d/'full.exe'))
if __name__=='__main__':make()
