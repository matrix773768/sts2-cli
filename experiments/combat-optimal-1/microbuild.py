from base import *
def build(tag):
    guard(6e9);o=read(K/'open.json');b=K/'build';out=b/tag;out.mkdir(exist_ok=False,parents=True)
    src=out/'source';orig=K2/'build/h2/source'
    assert source(orig)==o['engine']
    shutil.copytree(orig,src)
    f=src/'src/environment.rs'
    z=f.read_text('utf8');a='pub fn new(seed:u32)->Self{';assert z.count(a)==1
    z=z.replace(a,a+'''
        if std::env::var_os("OPTIMAL_1").is_some(){return Self::optimal(seed);}
''')
    f.write_text(z+'\n'+(X/'entry.rs').read_text('utf8'),'utf8')
    h=src/'src/bin/rep4a1.rs';z=h.read_text('utf8');assert z.count('fn main() {')==1
    h.write_text(z.replace('fn main() {','mod lab;\nfn main() {\n    if std::env::args().nth(1).as_deref()==Some("lab"){return lab::run()}'),'utf8')
    h.with_name('lab.rs').write_text((X/'lab.rs').read_text('utf8').replace('        let mut log=vec![];', (X/'micro.rs').read_text('utf8')+'        let mut log=vec![];'),'utf8')
    args=o['k2']['args'][:];args[-1]=str(src/'Cargo.toml');tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(b/'target'),CARGO_HOME=str(b/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    t=time.monotonic()
    with (out/'build.log').open('xb')as f:res=subprocess.run(args,env=env,cwd=out,stdout=f,stderr=subprocess.STDOUT)
    if res.returncode:print((out/'build.log').read_text('utf8',errors='replace')[-1450:]);res.check_returncode()
    exe=native(tag);shutil.copyfile(b/'target/release/rep22_act2_1.exe',exe)
    put(out/'meta.json',dict(args=args,binary=dict(path=exe.relative_to(A).as_posix(),bytes=exe.stat().st_size,sha256=hashfile(exe)),seconds=time.monotonic()-t,source=source(src)))
    print(tag,hashfile(exe),now())
if __name__=='__main__':build(sys.argv[1])
