from ctx6 import *
def env(target):
    d=read(Z3s/'build/prod/meta.json')
    assert hashfile(TOOLS/'rustc.exe')==opening2()['toolchain']
    env=dict(os.environ,PATH=str(TOOLS)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),CARGO_BUILD_JOBS='1',
        CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',CARGO_HOME=str(Z/'cargo-home'),RUSTC=str(TOOLS/'rustc.exe'),
        CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=d['args'][6].split('=',1)[1])
    return env
def execute(where,cmd,tag,target=None):
    target=target or Z/'target'
    path=Z/'logs'/f'{tag}-{time.time_ns()}.log'
    path.parent.mkdir(exist_ok=True)
    t=time.perf_counter()
    with path.open('xb')as fp:
        ret=subprocess.run(cmd,cwd=where,env=env(target),stdout=fp,stderr=-2)
    output=path.read_text(encoding='utf8',errors='replace')
    print(tag,round(time.perf_counter()-t,3),ret.returncode)
    if ret.returncode:
        print(output[:2200],output[-500:]);ret.check_returncode()
    return output
def cargo(where,cmd,tag,target=None):
    return execute(where,[str(TOOLS/'cargo.exe'),*cmd.split(),'--release','--locked','--offline','-j1'],tag,target)
def build(name):
    assert read(Z/"pilot.json")["tier"]=="L+"
    execute(LIB,[str(TOOLS/'cargo.exe'),'fmt','--all'],'format')
    execute(H/"driver",[str(TOOLS/"cargo.exe"),"fmt","--all"],"driverformat")
    print(cargo(LIB,'test --lib','unit')[-960:])
    out=cargo(H/'driver','build','driver')
    print(out[-620:])
    path=Z/'target/release/combat-research.exe'
    meta=dict(source=libs(),driver=hashfile(H/'driver/src/main.rs'),binary=hashfile(path),at=now())
    folder=Z/'build'/name
    save(folder/'service.exe',path.read_bytes());save(folder/'meta.json',meta)
if __name__=='__main__':build(sys.argv[1])
