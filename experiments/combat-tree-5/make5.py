"""Build isolated runner from the pinned TREE-4 service. No changes to its commands."""
from site5 import *
from build5 import compile5,once
def build(tag):
    pins();guard()
    d=OUT/'build'/tag;d.mkdir(parents=True)
    aux=['definitions5.rs','facts5.rs','online5.rs']
    for f in aux:save(d/f,(LOADER/f).read_bytes())
    new=['proof5.rs','handoff.rs']
    src=(LOADER/'serve.rs').read_text('utf8')
    src=once(src,'pub(super) fn execute(){','\n'.join((HOME/f).read_text('utf8')for f in new)+'\npub(super) fn execute(){')
    src=once(src,'    let mut ctx=None;','    let mut controller=None;\n    let mut ctx=None;')
    src=once(src,'"tree4"=>execute4','''"end5"=>end5(&g,initial,&net,&mut x),
            "live5"=>live5(&g,initial,&net,&mut x,&mut controller),
            "probe5"=>probe5(&g,&mut x),
            "tree4"=>execute4''')
    save(d/'serve.rs',src.encode())
    t=elapsed()
    cmd=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    rec=dict(at=now(),sha=digest(d/'serve.exe'),cmd=cmd,lib=digest(LIB),src=digest(d/'serve.rs'),dt=elapsed()-t,
        local={n:digest(HOME/n)for n in new},reuse={f:digest(LOADER/f)for f in aux+['serve.rs']})
    save(d/'meta.json',rec);print(tag,rec['sha'],rec['dt'])
if __name__=='__main__':build(sys.argv[1])
