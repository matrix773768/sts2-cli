from share_build import *
def source_micro():
    s=shared(False)
    s=b.replace(s,'can_share:bool,','can_share:bool, active_reuse:bool,')
    s=b.replace(s,'can_share:false,','can_share:false, active_reuse:false,')
    s=b.replace(s,'if self.can_share &&','if self.active_reuse && self.can_share &&')
    s=b.replace(s,'fn mu_status(p:',(HOME/'src/paired.rs').read_text()+'\nfn run_status(p:')
    key='paid+=f.spent as u64;s=draw(g,f.m,&mut work,&mut outer);\n    }'
    return b.replace(s,key,key+'\n    compare_menus(g,initial);')
if __name__=='__main__':
    d=OUT/'paired';d.mkdir()
    save(d/'experiment.rs',source_micro().encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','experiment.rs','-o','full.exe'])
    print(pin(d/'full.exe'))
