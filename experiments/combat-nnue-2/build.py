"""Link unchanged NNUE-1 full recompute and SOLVE-10 search to a local experiment."""
from env2 import *
import build1 as b
def source():
    src=b.source()
    fst=src[:src.index('fn opening(')]
    fst=b.replace(fst,'            if d > 0 && !forced_only(&s) {','            if telegraph(self.p.game,&s).0>170{return None;}\n            if d > 0 && !forced_only(&s) {')
    fst=b.replace(fst,'&h[..3] == b"NN1"', 'matches!(&h[..3],b"NN1"|b"NN2")')
    fst=b.replace(fst,'    v\n}\nstruct Net {','    if ENHANCED.get(){extended(g,m,&mut v);}\n    v\n}\nstruct Net {')
    parent=b.part(src,'fn parent_features','fn examples(')
    check=b.part(src,'fn check_decisions','pub(super) fn execute()')
    # Never use SOLVE-10's truncated high penalty as a training target. An
    # incomplete recursive decision aborts the quotation in decide().
    return '\n'.join([fst,parent,check,*[(HOME/'src'/s).read_text('utf8') for s in
                      ['extra.rs','labels.rs','policy.rs','driver.rs']],'}','fn main(){solver::execute()}'])
def build(label):
    guard()
    d=OUT/label
    d.mkdir()
    save(d/'experiment.rs',source().encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(label,pin(d/'full.exe'))
if __name__=='__main__':build(sys.argv[1])
