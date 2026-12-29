"""Reuse the sealed v30 transition library and G1 weights. No hand-coded leaf."""
from env11 import *
CLOSED='975da9acd0dfff79d80d86cc91dbc516bf8380929b266a769a0b7516e6a5fc8e'
def parent():
    d=LOG/'combat-tree-2-night/run01/v30'
    assert digest(d.parent/'closed.json')==CLOSED
    table=read(d.parent/'closed.json')['private']
    for name in ['experiment.rs','libcombat_math_engine.rlib','service.exe','build.json']:
        assert digest(d/name)==table['v30/'+name][1]
    return d
def patch(src):
    before='    s.x[121] != 0 || s.x[377]==200 || matches!(g.enemy,120..=123|127|128|201..=206)'
    assert src.count(before)==1
    # physical() in this front end selects a heuristic readout and skips the
    # evaluator context. LIFE and MAX_LIFE within the transition library are unchanged.
    return src.replace(before,'    let _ = (g,s); false')
def binary():
    d=parent()
    meta=get('build/pin.json')
    assert meta['old']==CLOSED and meta['source']==sha(patch((d/'experiment.rs').read_text()).encode())
    path=OUT/'build/tree.exe'
    assert digest(path)==meta['tree'] and digest(d/'service.exe')==meta['service']
    return path
if __name__=='__main__':
    verify()
    api=inputs()
    import make2,types
    d=parent()
    target=OUT/'build'
    source=save('build/tree.rs',patch((d/'experiment.rs').read_text()).encode())
    write_new=lambda p,v:save(p.relative_to(OUT),v)
    compile_here=types.FunctionType(make2.b.compile_one.__code__,dict(vars(make2.b),write=write_new))
    compile_here(target,'tree',['--cfg','full','--extern','combat_math_engine='+str(d/'libcombat_math_engine.rlib'),'tree.rs','-o','tree.exe'])
    pin=save('build/pin.json',dict(old=CLOSED,source=source,tree=digest(target/'tree.exe'),
             service=digest(d/'service.exe'),g1=digest(api.math8.ft.G1),rustc=digest(make2.b.TOOL/'bin/rustc.exe')))
    info(binary(),pin)
