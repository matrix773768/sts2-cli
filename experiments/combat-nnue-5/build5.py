"""Build a standalone derived service. Original tree and engine files stay read only."""
from env5 import *
TOOL=ROOT.parent/'infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu'
V=Z/'v35p'
def compile5(d,label,opts):
    env=dict(os.environ,PATH=str(TOOL/'bin')+os.pathsep+os.environ['PATH'],TMP=str(d),TEMP=str(d))
    linker=TOOL/'lib/rustlib/x86_64-pc-windows-gnu/bin/self-contained/x86_64-w64-mingw32-gcc.exe'
    cmd=[str(TOOL/'bin/rustc.exe'),'--edition=2021','-O','-C','overflow-checks=on','-C','target-cpu=native','-C',f'linker={linker}',*opts]
    p=subprocess.run(cmd,env=env,cwd=d,stdout=-1,stderr=-2)
    save(d/(label+'.log'),p.stdout)
    if p.returncode:print(p.stdout.decode('utf8','replace')[:1620]);p.check_returncode()
    return cmd
def once(s,a,b):
    assert s.count(a)==1,(s.count(a),a)
    return s.replace(a,b)
def build(tag):
    guard();check_v2()
    d=OUT/'math'/tag;d.mkdir(parents=True)
    src=(V/'experiment.rs').read_text('utf8')
    assert digest(V/'experiment.rs')==get(Z/'closed.json')['private']['v35p/experiment.rs'][1]
    src=once(src,'pub(super) fn execute(){',(HOME/'lesson5.rs').read_text('utf8')+'\npub(super) fn execute(){')
    src=once(src,'match cmd{\n            "collect"','match cmd{\n            "teach5"=>teach5(&g,initial,&net,&mut x),\n            "collect"')
    lib=V/'libcombat_math_engine.rlib'
    assert digest(lib)==get(Z/'closed.json')['private']['v35p/libcombat_math_engine.rlib'][1]
    if tag.startswith('net'):
        from wire5 import extend
        src,lib=extend(src,d)
    save(d/'serve.rs',src.encode())
    t=elapsed()
    cmd=compile5(d,'serve',['--cfg','full','--extern','combat_math_engine='+str(lib),'serve.rs','-o','serve.exe'])
    h=digest(d/'serve.exe')
    save(d/'meta.json',dict(sha=h,cmd=cmd,src=digest(d/'serve.rs'),lib=digest(lib),dt=elapsed()-t))
    print(tag,h,round(elapsed()-t,2))
def executable(tag):
    d=OUT/'math'/tag
    path=d/'serve.exe'
    assert digest(path)==get(d/'meta.json')['sha']and digest(G1)==G1HASH
    return path
if __name__=='__main__':build(sys.argv[1])
