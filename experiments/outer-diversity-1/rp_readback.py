"""Strengthen the native round trip without altering earlier binaries or the generated pool."""
from diversity import *
def main():
    safe();path=Z/'build/readback.json'
    if path.exists():open_pin(read(path)['binary']);return
    prior=read(Z/'build/ready.json');assert sha(D/'gate.rs')==prior['overlay']
    work=Z/'build'/('back'+str(time.time_ns()))
    shutil.copytree(open_pin(prior['engine']).parents[2],work)
    cargo=work/'Cargo.toml'
    with cargo.open('a') as f:f.write('\n[[bin]]\nname="readback"\npath="src/bin/readback.rs"\n')
    raw=(D/'gate.rs').read_text(encoding='utf8')
    assert raw.count('serde_json::to_vec(&w)')==1
    src=raw.replace('serde_json::to_vec(&w)','serde_json::to_vec(&extract(&a,&idx,&cards))').replace(
        'assert_eq!(a.master_deck,b.master_deck);','assert_eq!(extract(&b,&idx,&cards),w);assert_eq!(a.master_deck,b.master_deck);')
    code=work/'src/bin/readback.rs'
    code.write_text(src+'\n'+(D/'extract.rs').read_text(encoding='utf8'),encoding='utf8')
    tools=REPO.parent/'infra3a-tools'
    bins=next((tools/'build-rustup/toolchains').glob('*/bin'));target=Z/'build/target'
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
          CARGO_HOME=str(tools/'build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked',
                    '--release','-j','5','--features','rep3-probe','--bin','readback','--manifest-path',cargo],check=True,env=env)
    binary=target/'release/readback.exe'
    assert orjson.loads(subprocess.check_output([binary,'catalog']))==prior['catalog']
    open_pin(prior['binary'])
    print(put(path,dict(binary=pin(binary),source=sha(code),earlier=pin(Z/'build/ready.json'))))
if __name__=='__main__':main()
