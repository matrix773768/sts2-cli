"""Only add a post-choice report to the frozen emitters."""
from narrow_build import *
def build(tag,gen):
    d=OUT/tag;d.mkdir()
    s=gen()
    s=b.replace(s,'fn replay_t(',(HOME/'src/mass.rs').read_text()+'\nfn replay_t(')
    s=b.replace(s,'if cmd!="forest"{','if cmd!="forest"{if auto && !e2_special(mode){inspect_t(&q)}'.replace('!e2_special(mode)','mode!="E2"'))
    s=b.replace(s,'for (y,child) in &b.children{','if flags&4==0{continue} for (y,child) in &b.children{')
    save(d/'experiment.rs',s.encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(tag,pin(d/'full.exe'))
if __name__=='__main__':
    for key in sys.argv[1:]:build(key,{'massF':full_source,'massW':narrow_source,'massS':src}[key])
