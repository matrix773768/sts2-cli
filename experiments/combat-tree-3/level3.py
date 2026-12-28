"""Optional DEV B2 build. Leave all release source snapshots intact."""
from env3 import *
def build(tag):
    pins()
    base=OUT/'native'
    prev=base/'n1'
    d=base/tag;d.mkdir(parents=True)
    tree=base/(tag+'src')
    for f in (base/'src').rglob('*'):
        if not f.is_file():continue
        k=f.relative_to(base/'src')
        value=f.read_bytes()
        if f.name=='fork.rs':
            assert digest(f)==get(prev/'meta.json')['mods']['fork.rs']
            s=one(value.decode(),'fn cut3(s:', '''thread_local!{static THROUGH3:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}
fn cut3(s:''')
            s=one(s,'    if n == -12 {','''    if n == -12 {
        if THROUGH3.with(|x|x.replace(false)){return}''')
            s=one(s,'    expand3(&base,i,q["script"].as_array().unwrap(),arena,reader,q["audit"]==true)','''    let skip=q["skip"]==true;
    THROUGH3.with(|x|x.set(skip));
    let mut ret=expand3(&base,i,q["script"].as_array().unwrap(),arena,reader,q["audit"]==true);
    if skip { ret["crossed"]=json!(!THROUGH3.with(|x|x.replace(false))); }
    ret''')
            value=s.encode()
        save(tree/k,value)
    args=get(prev/'meta.json')['args'];args[-1]=str(tree/'Cargo.toml')
    tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(base/'target'),CARGO_HOME=str(base/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    t=time.perf_counter()
    with (d/'build.log').open('xb')as fp:p=subprocess.run(args,env=env,cwd=d,stdout=fp,stderr=-2)
    if p.returncode:print((d/'build.log').read_text('utf8',errors='replace')[-1100:]);p.check_returncode()
    exe=d/'host.exe';shutil.copyfile(base/'target/release/rep22_act2_1.exe',exe)
    print(save(d/'meta.json',dict(args=args,sha=digest(exe),seconds=time.perf_counter()-t,patch=digest(tree/'src/bin/fork.rs'))))
if __name__=='__main__':build(sys.argv[1])
