"""Build standalone readers against the policy sources in LOCK-TECH."""
from lab import *
def build(name,src='measure.rs'):
    ready()
    lock=read(D/'LOCK-TECH.json')
    for p in [E/'plan.rs',E/'fast.rs',W/'engine.rs',W/'adapters.rs']:
        assert lock['sha256'][p.relative_to(R.parent).as_posix()]==digest(p)
    rust=TOOL/'rustc.exe'
    env=dict(os.environ,FRONT_BUILD=str(W.resolve()),PATH=str(TOOL)+os.pathsep+os.environ['PATH'])
    flags=['--edition=2021','-O','-C','overflow-checks=on','-C','linker='+str(next(TOOL.parent.rglob('*gcc.exe')))]
    exe=W/(name+'.exe')
    assert name.isidentifier() and not exe.exists()
    subprocess.run([rust,*flags,E/src,'-o',exe],check=True,env=env)
    print(name,digest(exe),flush=True)
if __name__=='__main__':build(*sys.argv[1:])
