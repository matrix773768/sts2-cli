from compile3 import *
def make_reader(label):
    guard()
    d=OUT/label
    d.mkdir()
    s=build.source()
    assert s==(PREV/'r2/experiment.rs').read_text('utf8')
    s=s[:s.index('fn lesson(')]+(HOME/'src/reader.rs').read_text('utf8')+'\n}\nfn main(){solver::execute()}'
    save(d/'reader.rs',s.encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','reader.rs','-o','full.exe'])
    print(label,pin(d/'full.exe'))
if __name__=='__main__':make_reader(sys.argv[1])
