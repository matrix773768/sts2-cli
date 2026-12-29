"""H2 overlay in a private build. Original executable and native rules remain frozen."""
from local10 import *
BASE=OUT/'build'
SOURCE=BASE/'src'
TARGET='rep22_act2_1'
def once(s,a,b):
    assert s.count(a)==1
    return s.replace(a,b)
def overlay(s):
    old='if pc.observe{por::observation::record();}'
    hook="""
        if job["por"]["look"].is_object() && sampled.is_none() {
            assert!(job["por_entry"]==true && open && !train && !online && !assisted && !ncut);
            let proposal=if queued.is_empty(){vec![native]}else{queued.iter().copied().collect()};
            let (change,receipt)=look10::compare(d,v,steps,choices.as_slice(),&proposal,&job["por"]["look"]);
            log["look10"]=receipt;
            if let Some(path)=change {
                if let Some(ix)=choices.iter().position(|x|x["actions"]==json!(path)) {
                    queued=path.into_iter().collect();
                    expected=choices[ix]["end"].clone();
                    card_table.expand(&mut expected);
                } else {
                    assert_eq!(path.len(),1);
                    queued.clear();expected=Value::Null;native=path[0];
                }
            }
        }
"""
    return '#[path="look10.rs"] mod look10;\n'+once(s,old,hook+old)
def looksource(tag):
    s=(HOME/'look10.rs').read_bytes()
    if tag.startswith('confirm'):
        i=s.index(b'    let mut best=0;')
        s=s[:i]+(HOME/'confirm10.inc').read_bytes()
    return s
def build(tag):
    guard(True); verify()
    assert tag.isidentifier()
    r=old.get('native/input.json')
    assert digest(old.OUT/'native/input.json')==old.get('native/dune1/build.json')['base']
    assert all(digest(SIM/k)==v for k,v in r['rules'].items())
    out=BASE/tag;out.mkdir(parents=True)
    def put(k,v):
        p=SOURCE/k
        assert p.resolve()==p and SOURCE in p.parents
        p.parent.mkdir(exist_ok=True,parents=True)
        if not p.exists() or p.read_bytes()!=v:p.write_bytes(v)
    for k,h in r['base'].items():
        v=(H2/'source'/k).read_bytes();assert sha(v)==h
        if k=='src/bin/collect.rs' and tag!='base':v=overlay(v.decode()).encode()
        put(k,v)
    if tag!='base':
        put('src/bin/look10.rs',looksource(tag))
        for k in ('look10.rs','collect.rs'):write(out/k,(SOURCE/'src/bin'/k).read_bytes())
    inputs={p.relative_to(SOURCE).as_posix():digest(p)for p in SOURCE.rglob('*')if p.is_file()}
    args=nine.get('start.json')['args'];args[-1]=str(SOURCE/'Cargo.toml');args[-3]=TARGET
    args[args.index('-j')+1]='3'
    tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(BASE/'target'),
        CARGO_HOME=str(BASE/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    write(out/'input.json',dict(inputs=inputs,reference=digest(old.OUT/'native/input.json'),args=args,build=digest(__file__)))
    with (out/'build.log').open('xb')as fp:
        result=subprocess.run(args,cwd=out,stdout=fp,stderr=-2,env=env)
    if result.returncode:
        print((out/'build.log').read_text('utf8',errors='replace')[-2700:]);result.check_returncode()
    exe=out/(TARGET+'.exe');shutil.copyfile(BASE/'target/release'/exe.name,exe)
    info(tag,save(f'build/{tag}/pin.json',dict(input=digest(out/'input.json'),binary=dict(path=exe.relative_to(LOG.parent).as_posix(),bytes=exe.stat().st_size,sha256=digest(exe)),at=now())))
def binary(tag):
    base=BASE/tag
    rec=read(base/'pin.json')
    assert rec['input']==digest(base/'input.json')
    assert rec['binary']['sha256']==digest(LOG.parent/rec['binary']['path'])
    return rec['binary']
if __name__=='__main__':build(sys.argv[1])
