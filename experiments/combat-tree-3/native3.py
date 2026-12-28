"""Derive a private instrumented Life observer from verified source. No history writes."""
from env3 import *
def changes(name,s):
    if name=='lib.rs':return s+'\n'+(HOME/'law.rs').read_text('utf8')
    if name=='cards.rs':
        return one(s,'if !pinned && player.draw.len().saturating_sub(bottom)>1 {std::panic::resume_unwind(Box::new("rep12-draw"));}', '''if !pinned && player.draw.len().saturating_sub(bottom)>1 {
                let n=player.draw.len()-bottom;
                let j=crate::ask3(crate::Request3::Draw(player.draw[..n].to_vec()));
                assert!(j<n);return player.draw.remove(j)
            }''')
    if name=='monster_ai.rs':
        return one(s,'if total <= 0.0 {\n            // Bead \u0060sts2-rs-zdjjx\u0060','''if crate::REP12_OPEN.with(|v|v.get()) {
            return rb.branches[crate::branch3(&weights,total)].state_id
        }
        if total <= 0.0 {
            // Bead \u0060sts2-rs-zdjjx\u0060''')
    if name=='dotnet_rng.rs':
        return one(s,'if low==high && crate::REP12_OPEN.with(|v|v.get()){return low}', '''if crate::REP12_OPEN.with(|v|v.get()){
            if low==high{return low}
            let width=(high as i64-low as i64+1) as usize;
            let j=crate::ask3(crate::Request3::Int(width));assert!(j<width);
            return (low as i64+j as i64)as i32
        }''')
    raise KeyError(name)
def lab():
    ref=L8/'observer/src_life/src/bin/lab.rs'
    assert digest(ref)==get(L8/'observer/life.json')['code']
    x=ref.read_text('utf8')
    mem=(V5/'driver5.rs').read_text('utf8').split('fn memory(')[1].split('// Each run')[0]
    x=one(x,'pub fn run(){','''include!("fork.rs");
fn memory('''+mem+'''
pub fn run(){
    let reader=std::env::split_paths(&std::env::var_os("MODELS_N5").unwrap()).map(|p|
        crate::online5::Reader5::open(p.to_str().unwrap())).collect::<Vec<_>>();
    let mut arena=Vec::new();''')
    x=one(x,'let mut log=vec![];', '''if let Some(ticket)=q["ticket"].as_u64(){
            if ticket>0{
                let mut h=Driver::from_environment(d.environment().paired_world(ticket));
                let ff=h.observe();assert_eq!(view(&h,&ff),view(d,f));*d=h;*f=ff;
            }
        }
        if !q["fork"].is_null(){
            println!("{}",handle3(&q,&mut arena,d,&reader));std::io::stdout().flush().unwrap();continue
        }
        let mut log=vec![];''')
    x=one(x,'let after=d.step(f,k);','''if q["observe"]==true{tap.with(|v|v.set(Some(cut3)))}
                let after=d.step(f,k);tap.with(|v|v.set(None));''')
    return one(x,'log.push(v)}','''if let Some((cut,m))=take3(){v["cut"]=json!(cut);v["mem"]=m}log.push(v)}''')
def build(tag):
    pins();guard()
    slot=OUT/'native';src=slot/'src';dst=slot/tag;dst.mkdir(parents=True)
    meta=get(G3/'meta.json')
    sim=slot/'sim'
    if not (slot/'setup.json').exists():
        files=get(B/'native/tap.json')['original']
        for k,h in files.items():
            v=(SIM/k).read_bytes();assert sha(v)==h
            save(sim/k,v)
        for k,h in meta['source'].items():
            v=(G3/'source'/k).read_bytes();assert sha(v)==h
            if k=='Cargo.toml':
                assert v.count(SIM.as_posix().encode())==2
                v=v.replace(SIM.as_posix().encode(),sim.as_posix().encode())
            save(src/k,v)
        save(slot/'setup.json',dict(g3=digest(G3/'meta.json'),rules=digest(B/'native/tap.json')))
    mods={}
    for name in ['lib.rs','cards.rs','dotnet_rng.rs','monster_ai.rs']:
        path=Path('crates/sts2-core/src')/name
        mods[sim/path]=changes(name,(SIM/path).read_text('utf8')).encode()
    for name in ['nativefacts','facts5','online5','definitions5']:
        mods[src/f'src/bin/{name}.rs']=(V5/f'{name}.rs').read_bytes()
    mods[src/'src/bin/rep4a1.rs']=b'mod facts5;mod definitions5;mod online5;\n'+(G3/'source/src/bin/rep4a1.rs').read_bytes()
    mods[src/'src/bin/lab.rs']=lab().encode()
    mods[src/'src/bin/fork.rs']=(HOME/'fork.rs').read_bytes()
    for f,v in mods.items():
        save(dst/f.name,v)
        assert f.resolve().is_relative_to(slot)
        if not f.exists()or f.read_bytes()!=v:f.write_bytes(v)
    args=meta['args'][:];args[-1]=str(src/'Cargo.toml');args[8]='2'
    tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(slot/'target'),CARGO_HOME=str(slot/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    t=time.perf_counter()
    with (dst/'build.log').open('xb')as fp:p=subprocess.run(args,env=env,cwd=dst,stdout=fp,stderr=-2)
    if p.returncode:print((dst/'build.log').read_text('utf8',errors='replace')[-2800:]);p.check_returncode()
    exe=dst/'host.exe';shutil.copyfile(slot/'target/release/rep22_act2_1.exe',exe)
    print(save(dst/'meta.json',dict(args=args,sha=digest(exe),seconds=time.perf_counter()-t,mods={f.name:sha(v)for f,v in mods.items()})))
if __name__=='__main__':build(sys.argv[1])
