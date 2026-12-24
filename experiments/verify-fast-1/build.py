"""Build independent role-specific pipe using the old proof source (offline)."""
from common import *
import pohost
def build(tag):
    print(now(),guard(1.5e9))
    assert tag.isalnum()
    a=L/'rep22-act2-0/native-query-v4'
    b=Q/'build/a2/source'
    out=T/'build'/tag
    assert not out.exists()
    t=out/'source'
    parent=read(a/'artifact.json')['act2_proof']['source']
    files={p.relative_to(a/'proof-source').as_posix():p.read_bytes() for r in parent for p in [pinned(r)]}
    for p in (a/'proof-source').rglob('*'):
        if p.is_file():files.setdefault(p.relative_to(a/'proof-source').as_posix(),p.read_bytes())
    def update(k,start,end):
        assert files[k].count(start)==1,(k,start)
        files[k]=files[k].replace(start,end)
    files['Cargo.toml']+=b'\n[[bin]]\nname="vfproof"\npath="src/bin/vfproof.rs"\nrequired-features=["rep3-probe"]\n'
    ov='src/outer_value.rs'
    files[ov]+=b'\npub fn act2_rng_stamp'+(b/ov).read_bytes().split(b'pub fn act2_rng_stamp')[1]
    files['src/bin/act2_evidence.rs']=(b/'src/bin/act2_evidence.rs').read_bytes()
    k='src/bin/act2_tape.rs'
    update(k,b'jobs:&Value,work:&Path){',b'jobs:&Value)->Value{')
    update(k,b'fs::write(work.join("episodes.json"),serde_json::to_vec(&result).unwrap()).unwrap();',b'Value::Array(result)')
    # Instrument actual constructor and step call sites in all roles.
    for f in ['act2_evidence','act2_tape','outer_value','paired']:
        path=('src/' if f=='outer_value' else 'src/bin/')+f+'.rs'
        if f=='paired':
            update(path,b'|| driver.step(&frame,local)',b'|| { super::physical_step();driver.step(&frame,local) }')
        elif f!='outer_value':
            update(path,b'Driver::new(',b'crate::new_world(')
            update(path,b'let next=',b'crate::physical_step();let next=') if f=='act2_tape' else update(path,b'let next = match native.step',b'crate::physical_step();let next = match native.step')
    files['src/bin/vfproof.rs']=(H/'vfproof.rs').read_bytes()
    manifest={k:put(t/k,v) for k,v in files.items()}
    target=T/'build/target'
    cmd=read(V/'build.json')['command']
    cmd[-1]=str(t/'Cargo.toml');cmd[cmd.index('-j')+1]='5';cmd[cmd.index('--bin')+1]='vfproof'
    tool=Path(cmd[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
        CARGO_HOME=str(W/'infra3a-tools/build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    log=out/'build.log';pohost.affinity(m=255);s=clock()
    with log.open('xb') as f:
        x=subprocess.run(cmd,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
    if x.returncode:
        z=log.read_text('utf8',errors='replace');print(z[z.find('error'):][:2200],z[-300:]);raise RuntimeError('offline build')
    exe=out/'vfproof.exe'
    put(exe,(target/'release/vfproof.exe').read_bytes())
    meta=dict(binary=bind(exe,A),manifest=manifest,source=sig(parent),command=cmd,seconds=clock()-s,script=fh(H/'build.py'))
    put(out/'meta.json',meta)
    print(now(),meta['binary'],meta['seconds'])
if __name__=='__main__':build(sys.argv[1])
