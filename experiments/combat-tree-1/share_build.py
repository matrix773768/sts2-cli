"""Derived research hosts only. Never edit frozen source or compiled hosts."""
from narrow_build import *
def original(is_old):
    f=PREV/'r2/experiment.rs' if is_old else OUT/'narrow/experiment.rs'
    if is_old:assert pin(f)==history('closed.json')['private']['r2/experiment.rs'][1]
    else:assert f.read_text()==narrow_source()
    return f.read_text()
def shared(is_old):
    s=original(is_old)
    s=b.replace(s,'struct Propose<\'a> {',"struct Propose<'a> {\n    can_share:bool,")
    s=b.replace(s,'seen: HashMap::default(),','can_share:false, seen: HashMap::default(),') if s.count('seen: HashMap::default(),')==1 else b.replace(s,'root: s,\n            w: Work::default(),','can_share:false, root: s,\n            w: Work::default(),')
    key='fn at(&mut self, s: State, cap: usize) {'
    return b.replace(s,key,key+'\n'+(HOME/'src/share.rs').read_text())
def build(label):
    if label.startswith('probe'):
        from probe_build import measured
        s=measured(label=='probeOld')
    else:s=shared(label=='shareOld')
    d=OUT/label;d.mkdir()
    save(d/'experiment.rs',s.encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(label,pin(d/'full.exe'))
if __name__=='__main__':
    for label in sys.argv[1:]:build(label)
