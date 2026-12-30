"""Relink the exact DRAW-2 release inputs with research-only hooks in a new folder."""
from envss import *
import compile2 as compiler
once=compiler.once
build=bind(compiler.build)
def source():
    v={}
    for f,h in read(E2/'pin.json')['generated'].items():
        assert digest(E2/f)==h
        v[f]=(E2/f).read_text('utf8')
    return v
def research(v):
    x=v['math12.rs']
    x=once(x,'    q.solve12(index);\n    let r=&q.nodes[0];',
        '''    if opt_d("SS1_GRID",0)>0 {
        let ans=q.grid_ss();return Ok((q.pool12.as_ref().unwrap().fronts[0].seq.clone(),ans))
    }
    q.solve12(index);
    let r=&q.nodes[0];''')
    x=once(x,'pub(super) fn execute(){',(HOME/'grid.rs').read_text('utf8')+'\npub(super) fn execute(){')
    v['math12.rs']=x
    v['wide12.rs']+='\n'+(HOME/'public.rs').read_text('utf8')+'\n'+(HOME/'short.rs').read_text('utf8')
    return v
if __name__=='__main__':
    build(sys.argv[1],research(source()))
