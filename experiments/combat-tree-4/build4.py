from env4 import *
from build5 import compile5,once
def build(tag):
    pins();guard()
    d=OUT/'build'/tag;d.mkdir(parents=True)
    meta=get(SRC/'meta.json')
    assert digest(SRC/'serve.rs')==meta['src']
    for name in ['definitions5.rs','facts5.rs','online5.rs']:
        assert digest(SRC/name)==digest(V/name)
        save(d/name,(SRC/name).read_bytes())
    lib=SRC/'libcombat_math_engine.rlib'
    assert digest(lib)==meta['lib']
    text=once((SRC/'serve.rs').read_text('utf8'),'pub(super) fn execute(){',(HOME/'engine4.rs').read_text('utf8')+'\npub(super) fn execute(){')
    text=once(text,'"encode5"=>dump5','"tree4"=>execute4(&g,initial,&net,&mut x),\n            "encode5"=>dump5')
    save(d/'serve.rs',text.encode())
    args=compile5(d,'build',['--cfg','full','--extern','combat_math_engine='+str(lib),'serve.rs','-o','serve.exe'])
    print(save(d/'meta.json',dict(parent=meta['src'],lib=meta['lib'],source=digest(d/'serve.rs'),extra=digest(HOME/'engine4.rs'),cmd=args,sha=digest(d/'serve.exe'))))
if __name__=='__main__':build(sys.argv[1])
