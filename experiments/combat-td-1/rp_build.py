from night import *
B=X/'build'
def build():
    gate(2500000000)
    ref=read(OS1/'start.json')['engine']['wire']
    source=open_pin(ref).parents[2]
    assert ref['sha256']=='de63ddb824b1e423d5429f1b99eea26d461f45ea68489505efd23cadb585833a'
    tools=REPO.parent/'infra3a-tools'
    bins=next((tools/'build-rustup/toolchains').glob('*/bin'))
    target=B/'target'
    copy=B/('src'+str(time.time_ns()))
    shutil.copytree(source,copy)
    cargo=copy/'Cargo.toml'
    with cargo.open('a') as f:f.write('\n[[bin]]\nname="retracer"\npath="src/bin/retracer.rs"\n')
    shutil.copyfile(HERE/'retracer.rs',copy/'src/bin/retracer.rs')
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tools/'build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked',
                    '--release','-j','5','--features','rep3-probe','--bin','retracer','--manifest-path',cargo],check=True,env=env)
    binary=target/'release/retracer.exe'
    print(put(B/'ready.json',dict(engine=ref,binary=pin(binary),overlay=sha(HERE/'retracer.rs'),
          source={str(f.relative_to(source)):sha(f) for f in source.rglob('*') if f.is_file()})))
if __name__=='__main__':build()
