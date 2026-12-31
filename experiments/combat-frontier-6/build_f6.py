"""Install stable hooks in a copy of F5-generated source. No legacy source is edited."""
from lab_f6 import *
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def transform(k,v):
    if k not in ('src/bin/engine5.rs','src/bin/collect.rs','src/bin/por.rs','src/environment.rs'):return v
    s=v.decode().replace('\r\n','\n')
    if k.endswith('/collect.rs'):
        s='#[path="frontier6.rs"] mod frontier6;\n'+s
        s=once(s,'assert_eq!(size.0,192);','''let size=(frontier6::begin(v,&job["por"],size.0),0);''')
        s=once(s,'por::end(&log,!queued.is_empty(),native,baseline);','''frontier6::choose(d,v,&job["por"],steps,&mut log,&choices,&card_table,&mut native,&mut queued,&mut expected);
            por::end(&log,!queued.is_empty(),native,baseline);''')
    if k.endswith('/engine5.rs'):
        s=once(s,'let count=(order.len()-1)',r'''frontier6::visit(after.view(),&actions,&order,out.transitions);
                    let count=(order.len()-1)''')
    if k.endswith('/por.rs'):
        s=once(s,'fn request(q:Value)','pub(super) fn request(q:Value)')
    if k.endswith('environment.rs'):
        s=once(s,'pub fn paired_world_profile(', (X/'permutation.rs').read_text('utf8')+'\n    pub fn paired_world_profile(')
    return s.encode()
def build(tag):
    guard(True)
    assert tag.isidentifier()
    folder=HOST/('clean'if tag.startswith('cold')else 'build')
    out=folder/tag;src=out/'src'
    out.mkdir(parents=True)
    entries={}
    def write(k,v):
        p=src/k;assert src in p.resolve().parents
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb')as fp:fp.write(v)
        entries[k]=digest(p)
    input=get(LIB/'build/run2/input.json')
    for name,h in ref_inputs().items():assert digest(old.ref.build.SIM/name)==h
    for k,h in input['inputs'].items():
        z=(LIB/'build/run2/source'/k).read_bytes()
        assert hashlib.sha256(z).hexdigest()==h
        write(k,transform(k,z))
    write('src/bin/frontier6.rs',(X/'frontier6.rs').read_bytes())
    args=input['args'];args[-1]=str(src/'Cargo.toml')
    tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(folder/'target'),
        CARGO_HOME=str(folder/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    record(out/'input.json',dict(inputs=entries,args=args,build=digest(X/'build_f6.py'),base=digest(LIB/'build/run2/input.json')))
    t=tick()
    with (out/'build.log').open('xb')as fp:
        r=subprocess.run(args,cwd=out,env=env,stdout=fp,stderr=-2)
    if r.returncode:
        s=(out/'build.log').read_text('utf8',errors='ignore')
        print(s[s.find('error'):][:1350]);r.check_returncode()
    exe=out/'f5.exe'
    shutil.copyfile(folder/'target/release/rep22_act2_1.exe',exe)
    record(out/'pin.json',dict(sha=digest(exe),elapsed=(tick()-t)/1e9,input=digest(out/'input.json'),at=now()))
    print(get(out/'pin.json'),guard())
def ref_inputs():return old.ref.build.old.get('native/input.json')['rules']
if __name__=='__main__':build(sys.argv[1])
