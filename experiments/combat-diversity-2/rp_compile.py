"""Build two separate frozen actor/replay sources with a common pre-combat entry only."""
from cd import *
B=Z/'build'
def inventory(src):
    return {f.relative_to(src).as_posix():sha(f) for f in src.rglob('*') if f.is_file()}
def compile_rs(source,bins,dest):
    tools=REPO.parent/'infra3a-tools';tool=next((tools/'build-rustup/toolchains').glob('*/bin'))
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(dest),CARGO_HOME=str(tools/'build-cargo'),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    subprocess.run([tool/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked',
                    '--release','-j','6','--features','rep3-probe',*[x for name in bins for x in ('--bin',name)],
                    '--manifest-path',source/'Cargo.toml'],check=True,env=env)
    return {n:pin(dest/'release'/(n+'.exe')) for n in bins}
def patch(src):
    f=src/'src/environment.rs'
    s=f.read_text(encoding='utf8');key='pub fn new(seed: u32) -> Self {';assert s.count(key)==1
    f.write_text(s.replace(key,'fn cd_base(seed: u32) -> Self {')+'\n'+(D1/'entry.rs').read_text(encoding='utf8'),encoding='utf8')
def register(src,name,p):
    with (src/'Cargo.toml').open('a') as f:f.write(f'\n[[bin]]\nname="{name}"\npath="src/bin/{name}.rs"\n')
    shutil.copyfile(p,src/'src/bin'/(name+'.rs'))
def main():
    safe();original=obj(REG)['engines']
    for ix,(name,folder) in enumerate([('rep22_act2_1','source'),('rep22_act2_proof','proof-source')]):
        if sys.argv[1:] and ix!=int(sys.argv[1]):continue
        path=B/(name+'.json')
        if path.exists():open_pin(read(path)['bins'][name]);continue
        source=open_pin(original[ix]).parents[2]/folder
        target=B/('compile'+str(ix));copy=B/('src'+str(time.time_ns()))
        shutil.copytree(source,copy);patch(copy)
        bins=[name]
        if ix==0:
            register(copy,'preflight',D1/'preflight.rs');register(copy,'retrace',PREV/'retracer.rs')
            bins=['preflight','retrace',name]
        roots=inventory(source);edited=inventory(copy)
        assert [k for k,v in roots.items() if edited[k]!=v and k!='Cargo.toml']==['src/environment.rs']
        files=compile_rs(copy,bins,target)
        print(put(path,dict(parent=original[ix],src=roots,changed=edited,overlay=sha(D1/'entry.rs'),bins=files,dir=copy.name)),flush=True)
    print('two independent adapters',flush=True)
if __name__=='__main__':main()
