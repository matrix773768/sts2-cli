"""Named, isolated native builds. The F6 pinned source tree is an immutable input."""
from hub7 import *
from build_f6 import once,ref_inputs
def transform(k,v):
    if k!='src/bin/frontier6.rs':return v
    s=v.decode('utf8')
    s=once(s,'    if words.len()>1 || reply["inspect"]==true{','''    if cfg["market"]==true{
        best=calculate7(d,v,log,&words,&reply,&mut receipt);
    }else if words.len()>1 || reply["inspect"]==true{''')
    return (s+'\ninclude!("forward7.rs");\n').encode()
def build(tag):
    assert tag.isidentifier()and tag not in ('beta','cold1','pilot7','pilotB')
    ensureprep()if not g else guard(True)
    pulse('compile'+tag,True)
    folder=H/('clean'if tag.startswith('cold')else'build')
    out=folder/tag;src=out/'src'
    out.mkdir(parents=True)
    mapping={}
    def write(k,data):
        p=src/k;assert src in p.resolve().parents
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb')as f:f.write(data)
        mapping[k]=digest(p)
    f6=H6/'build/beta'
    assert digest(f6/'input.json')==get(f6/'pin.json')['input']
    base=get(f6/'input.json')
    for k,h in ref_inputs().items():assert digest(old.ref.build.SIM/k)==h
    for k,h in base['inputs'].items():
        f=f6/'src'/k;assert digest(f)==h
        write(k,transform(k,f.read_bytes()))
    for p in sorted(X.glob('*.rs')):write('src/bin/'+p.name,p.read_bytes())
    args=base['args'];args[-1]=str(src/'Cargo.toml');tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(folder/'target'),
        CARGO_HOME=str(folder/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    log(out/'input.json',dict(inputs=mapping,args=args,build=digest(X/'build7.py'),base=digest(f6/'input.json')))
    t=tick()
    with (out/'build.log').open('xb')as fp:r=subprocess.run(args,cwd=out,env=env,stdout=fp,stderr=-2)
    if r.returncode:
        s=(out/'build.log').read_text('utf8',errors='ignore')
        print(s[s.find('error'):][:1450]);r.check_returncode()
    exe=out/'f5.exe'
    shutil.copyfile(folder/'target/release/rep22_act2_1.exe',exe)
    log(out/'pin.json',dict(sha=digest(exe),elapsed=(tick()-t)/1e9,input=digest(out/'input.json'),clock=pulse('built'+tag)))
    print(get(out/'pin.json'))
if __name__=='__main__':build(sys.argv[1])
