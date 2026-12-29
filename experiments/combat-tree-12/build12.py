from compact12 import *
def engine():
    src=once((bundle()/'tree.rs').read_text(),'        q.emit(at.elapsed().as_nanos(),cmd!="grove");','        q.survival12(salt);\n        q.emit(at.elapsed().as_nanos(),cmd!="grove");')
    return once(src,'pub(super) fn execute(){',(HOME/'risk12.rs').read_text()+'\npub(super) fn execute(){')
def build(label):
    verify()
    import make2
    target=OUT/label
    assert label.isidentifier() and not target.exists()
    source=save(label+'/tree.rs',engine().encode())
    lib=bundle()/'libcombat_math_engine.rlib'
    compile_here=types.FunctionType(make2.b.compile_one.__code__,dict(vars(make2.b),
       write=lambda p,v:save(p.relative_to(OUT),v)))
    compile_here(target,'tree',['--cfg','full','--extern','combat_math_engine='+str(lib),'tree.rs','-o','tree.exe'])
    info(label,save(label+'/pin.json',dict(source=source,tree=digest(target/'tree.exe'),lib=digest(lib),g=digest(ft.G1))))
if __name__=='__main__':build(sys.argv[1])
