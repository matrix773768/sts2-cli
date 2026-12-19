from base_or import *
from od_build import inventory
import subprocess
def main():
    guard()
    orig=CO/'build'/load(CO/'build.json')['source']
    assert inventory(orig)==load(CO/'build.json')['code']
    root=U/'build'
    t=root/('observer'+str(time.time_ns()))
    shutil.copytree(orig,t)
    shutil.copyfile(D/'observer.rs',t/'src/bin/route_observer.rs')
    with (t/'Cargo.toml').open('a',encoding='utf8') as f:
        f.write('\n[[bin]]\nname="route_observer"\npath="src/bin/route_observer.rs"\n')
    tools=R.parent/'infra3a-tools'
    tool=next((tools/'build-rustup/toolchains').glob('*/bin'))
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(root/'target'),
            CARGO_HOME=str(tools/'build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    with (root/(t.name+'.log')).open('xb') as f:
        subprocess.run([tool/'cargo.exe','--config',tools/'local.toml','build','--locked','--offline','--release',
            '-j','5','--features','rep3-probe','--bin','route_observer','--manifest-path',t/'Cargo.toml'],env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
    binary=root/'target/release/route_observer.exe'
    put(U/'observer.json',dict(path=binary.relative_to(A).as_posix(),sha256=digest(binary),source=t.name,code=inventory(t)))
if __name__=='__main__':main()
