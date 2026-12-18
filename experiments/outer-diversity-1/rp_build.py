from diversity import *
B=Z/'build'
def build():
    safe()
    ref=read(legacy.OS1/'start.json')['engine']['wire']
    source=open_pin(ref).parents[2]
    assert ref['sha256']=='de63ddb824b1e423d5429f1b99eea26d461f45ea68489505efd23cadb585833a'
    tools=REPO.parent/'infra3a-tools'
    bins=next((tools/'build-rustup/toolchains').glob('*/bin'))
    target=B/'target'
    copy=B/('src'+str(time.time_ns()))
    shutil.copytree(source,copy)
    cargo=copy/'Cargo.toml'
    with cargo.open('a') as f:f.write('\n[[bin]]\nname="gate"\npath="src/bin/gate.rs"\n')
    shutil.copyfile(D/'gate.rs',copy/'src/bin/gate.rs')
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tools/'build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked',
                    '--release','-j','5','--features','rep3-probe','--bin','gate','--manifest-path',cargo],check=True,env=env)
    binary=target/'release/gate.exe'
    catalog=orjson.loads(subprocess.check_output([binary,'catalog']))
    tags={r['token'] for r in catalog['cards']}
    missing=set(read(Z/'sources.json')['cards'])-tags
    print(len(tags),len(missing),sorted(missing)[:15],flush=True)
    print(put(B/'ready.json',dict(engine=ref,binary=pin(binary),overlay=sha(D/'gate.rs'),catalog=catalog,
             missing=sorted(missing),core=sha(SIM/'crates/sts2-core/src/cards.rs'),
             index=sha(SIM/'crates/sts2-content/src/cards/spec_index.rs'),manifest=sha(cargo))))
if __name__=='__main__':build()
