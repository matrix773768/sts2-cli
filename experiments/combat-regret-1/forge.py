"""Append one offline observer command to an isolated copy of the sealed g service."""
from lab import *
from build5 import compile5,once
def build(tag):
    pins();assert tag.isidentifier()
    src=R7/'build/g';d=OUT/'build'/tag
    assert not d.exists()
    for n in ('definitions5.rs','facts5.rs','online5.rs'):save(d/n,(src/n).read_bytes())
    body=[];inputs={}
    for n in ('bounds.rs','recheck.rs','compare.rs','focus.rs'):
        inputs[n]=save(d/n,(HOME/n).read_bytes())
        body.append((d/n).read_text('utf8'))
    s=(src/'serve.rs').read_text('utf8')
    s=once(s,'pub(super) fn execute(){','mod regret { use super::*;\n'+'\n'.join(body)+'\n}\npub(super) fn execute(){')
    s=once(s,'"band7"=>band7(&g,&mut x),','"regret"=>regret::run(&g,&mut x),\n            "band7"=>band7(&g,&mut x),')
    save(d/'serve.rs',s.encode())
    args=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    print(save(d/'meta.json',dict(inputs=inputs,source=digest(d/'serve.rs'),sha=digest(d/'serve.exe'),cmd=args,parent=digest(src/'serve.rs'))))
@contextmanager
def serve(tag):
    p=OUT/'build'/tag/'serve.exe'
    assert digest(p)==get(p.parent/'meta.json')['sha']
    with subprocess.Popen([p,G1],stdin=-1,stdout=-1,env=dict(os.environ,MODELS_N5=old.weights(MODELS),RUST_MIN_STACK='33554432'))as h:
        try:yield h
        finally:
            if h.poll()is None:h.stdin.close()
            assert h.wait()==0
if __name__=='__main__':build(sys.argv[1])
