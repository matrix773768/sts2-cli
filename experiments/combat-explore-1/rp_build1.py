from hub import *
from rp_compile import compile_rs
def build():
    safe()
    cfg=read(CD/'build/ready-rep22_act2_1.json')
    orig=CD/'build'/cfg['dir']
    target=Z/'build'/('active'+str(time.time_ns()))
    shutil.copytree(orig,target)
    code=target/'src/bin/collect.rs';s=code.read_text('utf8')
    mark='            if choices.len()<2 {ending_refusals=0;}'
    assert s.count(mark)==1
    witness=CD/'build'/read(CD/'build/ready-witness.json')['dir']/'src/bin/witness.rs'
    src=witness.read_text('utf8');tail=src[src.index('fn route_bindings'):]
    code.write_text(s.replace(mark,(D1/'ce_choice.rs').read_text('utf8')+'\n'+mark)+'\n'+tail,encoding='utf8')
    refs=compile_rs(target,['rep22_act2_1'],Z/'build/worker')
    print(put(Z/'build.json',dict(src=pin(code),prev=pin(orig/'src/bin/collect.rs'),route=pin(witness),binary=refs['rep22_act2_1'],
           adapter=pin(CD/'build/active.json'),overlay=sha(D1/'ce_choice.rs'))))
if __name__=='__main__':build()
