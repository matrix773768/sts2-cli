"""Separate, reproducible, offline build. Never write in the SOLVE-8 tree."""
from supervise import HERE, OUT
from ctx8 import TOOLS, Z3s, read, opening2, hashfile, Z, libs
import subprocess,os,sys

def build():
    assert hashfile(TOOLS/'rustc.exe')==opening2()['toolchain']
    assert libs()==read(Z/'build/end8/meta.json')['source']
    linker=read(Z3s/'build/prod/meta.json')['args'][6].split('=',1)[1]
    temp=OUT/'tmp'
    temp.mkdir(exist_ok=True)
    env=dict(os.environ,PATH=str(TOOLS)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(OUT/'target'),
             CARGO_BUILD_JOBS='1',TMP=str(temp),TEMP=str(temp),CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',
             CARGO_HOME=str(OUT/'cargo-home'),RUSTC=str(TOOLS/'rustc.exe'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=linker)
    if 'fmt' in sys.argv:
        subprocess.run([TOOLS/'rustfmt.exe','--edition','2021','--config','skip_children=true',
                        'build.rs',*sorted((HERE/'src').glob('*.rs'))],check=True,env=env,cwd=HERE)
    for cmd in (['test','build'] if 'test' in sys.argv else ['build']):
        subprocess.run([TOOLS/'cargo.exe',cmd,'--locked','--offline','--release','-j1'],check=True,env=env,cwd=HERE)
    print(hashfile(OUT/'target/release/tail-lab.exe'))
if __name__=='__main__':build()
