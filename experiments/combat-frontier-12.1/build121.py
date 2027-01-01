"""Compile a private observer on the pinned offline rules. No rule edits."""
from lab121 import *
OUT=W/'build'
def build(v):
    guard()
    base=read(COLD/'input.json')
    assert digest(COLD/'input.json')==read(COLD/'pin.json')['input']
    src=OUT/('src' if v=='pr1' else 'trace' if v=='pr2'else 'trace'+v)
    if v!='pr1':
        from taps121 import tap
        space=OUT/('rules' if v=='pr2'else 'rules'+v)
        raw=tap(space)
    for k,t in base['inputs'].items():
        p=COLD/'src'/k
        assert digest(p)==t
        if k=='src/bin/rep4a1.rs':continue
        data=p.read_bytes()
        if v!='pr1'and k=='Cargo.toml':
            data=data.replace(raw.as_posix().encode(),space.as_posix().encode())
            assert space.as_posix().encode()in data
        if k=='src/environment.rs':
            marker=b'pub fn perf_action('
            assert data.count(marker)==1
            data=data.replace(marker,b'''pub fn lineage121(&self)->Vec<u32>{
                self.rm.combat.as_ref().map(|s|s.enemy_uids.iter()
                    .filter(|u|s.creatures.iter().any(|c|c.id.get()==u.get()))
                    .map(|u|u.get()).collect()).unwrap_or_default()
            }
            '''+marker)
        put(src/k,data)
    dest=src/'src/bin/rep4a1.rs'
    origin=E.parent/'combat-tree-8-night/tree8.rs'
    head=origin.read_text(encoding='utf8').split('mod pilot8;')[0]
    program=(F12/'probe.rs').read_text(encoding='utf8')
    def patch(before,after):
        nonlocal program
        assert program.count(before)==1,before
        program=program.replace(before,after)
    patch('if n== -12{','''if n== -12{
        if spec.with(|x|x.get()){
            std::panic::resume_unwind(Box::new(Cut121(spire_engine::public::boundary_board(s).into_121())));
        }'''.replace('spire_engine::public::boundary_board(s).into_121()', 'json!(spire_engine::public::boundary_board(s))'))
    patch('boundary_board(s),e]', 'boundary_board(s),e,s.enemy_uids.iter().map(|v|v.get()).collect::<Vec<_>>() ]')
    patch('let g=step','frame["ids"]=json!(d.environment().lineage121());let g=step')
    patch('root["cap"]=', 'root["ids"]=json!(d.environment().lineage121());root["cap"]=')
    patch('if depth>0{extend', '''if q["pay"]==true{
            walk(q,&d,&f,depth,depth+10,0,&mut nodes,&mut trunc);
        }else if depth>0{extend''')
    program=head+program+(E/'walk.rs').read_text(encoding='utf8')
    dest.write_text(program,encoding='utf8')
    args=base['args'];args[-1]=str(src/'Cargo.toml');tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(OUT/'target'),
        CARGO_HOME=str(OUT/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    t=time.monotonic()
    path=OUT/f'compile{time.time_ns()}.log'
    with path.open('xb')as fp:r=subprocess.run(args,cwd=OUT,env=env,stdout=fp,stderr=-2)
    if r.returncode:
        print(path.read_text(errors='replace')[-2600:]);r.check_returncode()
    exe=OUT/(v+'.exe');put(exe,(OUT/'target/release/rep22_act2_1.exe').read_bytes())
    save(exe.with_suffix('.json'),dict(seconds=time.monotonic()-t,sha=digest(exe),code=digest(dest),args=args,template=digest(COLD/'input.json')))
    print(time.monotonic()-t,guard(False))
if __name__=='__main__':build(sys.argv[1])
