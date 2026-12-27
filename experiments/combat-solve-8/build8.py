"""One offline build at a time with checked source and private scratch."""
from ctx8 import *
import shutil
def env(target):
    d=read(Z3s/'build/prod/meta.json')
    assert hashfile(TOOLS/'rustc.exe')==opening2()['toolchain']
    temp=Z/'target-tmp';temp.mkdir(exist_ok=True)
    return dict(os.environ,PATH=str(TOOLS)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),CARGO_BUILD_JOBS='1',
        TMP=str(temp),TEMP=str(temp),CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',CARGO_HOME=str(Z/'cargo-home'),RUSTC=str(TOOLS/'rustc.exe'),
        CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=d['args'][6].split('=',1)[1])
def execute(where,cmd,tag,target=None):
    target=target or Z/'target'
    path=Z/'logs'/f'{tag}-{time.time_ns()}.log'
    t=time.monotonic()
    with path.open('xb')as fp:
        ret=subprocess.run(cmd,cwd=where,env=env(target),stdout=fp,stderr=-2)
    output=path.read_text(encoding='utf8',errors='replace')
    print(tag,round(time.monotonic()-t,3),ret.returncode,flush=True)
    if ret.returncode:
        print(output[-2300:]);ret.check_returncode()
    return output
def cargo(where,cmd,tag,target=None):
    return execute(where,[str(TOOLS/'cargo.exe'),*cmd.split(),'--release','--locked','--offline','-j1'],tag,target)
def build(name,test):
    assert not (Z/'freeze.json').exists() and name.isalnum()
    for p in [LIB,H/'driver']:execute(p,[str(TOOLS/'cargo.exe'),'fmt','--all'],'fmt')
    if test:print(cargo(LIB,'test --lib','unit')[-440:])
    out=cargo(H/'driver','build','driver')
    print(out[-280:])
    path=Z/'target/release/combat-research.exe'
    meta=dict(source=libs(),driver={p.relative_to(H).as_posix():hashfile(p)for p in (H/'driver').rglob('*')if p.is_file()},binary=hashfile(path),at=timestamp())
    folder=Z/'build'/name
    save(folder/'service.exe',path.read_bytes());save(folder/'meta.json',meta)
    # Keep each exact source snapshot separately. No changes to parent tools.
    import zipfile
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',8)as z:
        for d in [LIB,H]:
            for p in sorted(d.rglob('*')):
                if p.is_file()and p.suffix in {'.rs','.toml','.lock','.py'}:z.write(p,p.relative_to(R).as_posix())
    save(folder/'code.zip',buf.getvalue())
    print(meta['binary'])
if __name__=='__main__':build(sys.argv[1],'quick'not in sys.argv)
