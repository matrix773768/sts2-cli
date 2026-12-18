from outer import *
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
    with (copy/'src/environment.rs').open('a',encoding='utf8') as f:
        f.write('''\nimpl Environment {
    pub fn oe_room(&self) -> Option<String> {
        self.rm.run_state.current_room.map(|q|format!("{:?}",q.room_type))
    }
}
''')
    cargo=copy/'Cargo.toml'
    with cargo.open('a') as f:f.write('\n[[bin]]\nname="world"\npath="src/bin/world.rs"\n')
    shutil.copyfile(CE/'world.rs',copy/'src/bin/world.rs')
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tools/'build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked',
                    '--release','-j','5','--features','rep3-probe','--bin','world','--manifest-path',cargo],check=True,env=env)
    binary=target/'release/world.exe'
    print(put(B/'ready.json',dict(engine=ref,binary=pin(binary),overlay=sha(CE/'world.rs'),room=sha(copy/'src/environment.rs'),
          source={str(f.relative_to(source)):sha(f) for f in source.rglob('*') if f.is_file()})))
if __name__=='__main__':build()
