from envcx import *
from compile2 import once
def patch(v,embed):
    w=v['wide12.rs']
    assert 'fn pub_ss(' not in w
    v['wide12.rs']=w+'\n'+(ss.HOME/'public.rs').read_text('utf8')
    x=once(v['math12.rs'],'    self.transport_ss(index);','    self.transport_ss(index);\n    self.apply_cx();')
    v['math12.rs']=once(x,'pub(super) fn execute(){',embed+(HOME/'apply.rs').read_text('utf8')+'\npub(super) fn execute(){')
    return v
def ref():
    d=ss.OUT/'bin/grid2'
    src={k:(d/k).read_text('utf8')for k in historical('bin/grid2/pin.json')['generated']}
    src['wide12.rs']=once(src['wide12.rs'],'0xd4c067c126b^k','0xc82393081d523^k')
    return src
