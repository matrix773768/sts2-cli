"""All winnable T4 hands after a fixed Leaf first three turns."""
from matron_menu import *
def build(tag='ml9'):
    d=OUT/tag;d.mkdir(parents=True)
    lib=OUT/'v55c/libcombat_math_engine.rlib'
    x=OUT/'ml8/proof.rs'
    assert pin(x)==get('ml8/proof.json')['code'] and pin(lib)==get('ml8/proof.json')['lib']
    s=patch(code(x),'if v.w>v2.w{','if i==3 || v.w>v2.w{')
    save(d/'proof.rs',s.encode())
    b.compile_one(d,'proof',['--extern','combat_math_engine='+str(lib.resolve()),'proof.rs','-o','proof.exe'])
    save(d/'proof.json',dict(code=pin(d/'proof.rs'),exe=pin(d/'proof.exe'),lib=pin(lib),start=sha(root())))
if __name__=='__main__':build(*sys.argv[1:])
