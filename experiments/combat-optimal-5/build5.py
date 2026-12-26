"""Versioned probe copy. Timers wrap real physical steps only. No branch simulator edits."""
from opt import *
def replace_one(v,a,b):
    assert v.count(a)==1,(a,v.count(a))
    return v.replace(a,b)
def patch(src):
    z=src/'src/environment.rs'
    v=z.read_text('utf8')
    v=replace_one(v,'    pub fn optimal(seed:u32)->Self{','''    pub fn optimal(seed:u32)->Self{
        if let Some(p)=std::env::var_os("OPT5_CELL"){
            let q:CdValue=serde_json::from_slice(&std::fs::read(p).unwrap()).unwrap();
            if !q.is_null(){return Self::controlled(seed,&q)}
        }
        Self::fixed5(seed)
    }
    pub fn fixed5(seed:u32)->Self{''')
    v+='\n'+(HOME/'controlled.rs').read_text('utf8')
    z.write_bytes(v.encode())
    p=src/'src/bin/lab.rs';v=p.read_text('utf8')
    v=replace_one(v,'if let Some(s)=q["seed"].as_u64(){state=Some(begin(s as u32))}',(HOME/'resume.rs').read_text('utf8').strip())
    v=replace_one(v,'"deck":v.run.deck','"deck":v.run.deck,"detail":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>()')
    p.write_bytes(v.encode())
    p=src/'src/bin/collect.rs';v=p.read_text('utf8')
    v=replace_one(v,'let snapshot_timer = Instant::now();','''let billing0=front::ticks();
        let snapshot_timer = Instant::now();''')
    v=replace_one(v,'let mut frame = d.observe();','''let mut frame = d.observe();
        let bill_clock=Instant::now();
        let mut bill_first=0u64;
        let mut bill_env=front::ticks().0-billing0.0;
        let mut bill_wall=snapshot_timer.elapsed().as_nanos() as u64;''')
    v=replace_one(v,'let physical_timer = Instant::now();','''if steps==0 {bill_first=bill_clock.elapsed().as_nanos() as u64;}
            let billing1=front::ticks().0;
            let physical_timer = Instant::now();''')
    v=replace_one(v,'if od && !combat{\n                if let Some(mut mark)', '''bill_env+=front::ticks().0-billing1;
            bill_wall+=physical_timer.elapsed().as_nanos() as u64;
            if od && !combat{
                if let Some(mut mark)''')
    v=replace_one(v,'if ndebug{episode["night"]','if ndebug{episode["opt5"]=json!([bill_first,bill_env,bill_wall]); episode["night"]')
    p.write_bytes(v.encode())
def build(tag):
    safe(8e9)
    b=J/'build';out=b/tag;out.mkdir()
    src=out/'source';orig=K/'build/v1/source'
    meta=read(K/'build/v1/meta.json')
    assert source(orig)==meta['source']
    shutil.copytree(orig,src);patch(src)
    args=meta['args'][:];args[-1]=str(src/'Cargo.toml');tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(b/'target'),CARGO_HOME=str(b/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    t=time.monotonic()
    with (out/'build.log').open('xb')as f:res=subprocess.run(args,env=env,cwd=out,stdout=f,stderr=subprocess.STDOUT)
    if res.returncode:print((out/'build.log').read_text('utf8',errors='replace')[-1850:]);res.check_returncode()
    exe=out/'lab.exe';shutil.copyfile(b/'target/release/rep22_act2_1.exe',exe)
    store(out/'meta.json',dict(args=args,binary=dict(path=exe.relative_to(A).as_posix(),bytes=exe.stat().st_size,sha256=hashfile(exe)),seconds=time.monotonic()-t,source=source(src)))
    print(tag,hashfile(exe),now())
if __name__=='__main__':build(sys.argv[1])
