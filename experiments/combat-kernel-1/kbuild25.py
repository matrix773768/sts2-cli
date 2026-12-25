"""Create a private n12 overlay. Never build in or edit an input tree."""
import hashlib,os,sys,shutil,subprocess,json
from pathlib import Path
H=Path(__file__).resolve().parent
W=next(x for x in H.parents if (x/'sts2-rep').is_dir())
A=W/'sts2-assets'
L=A/'experiment-logs'
N=L/'combat-night-20261224/run01/build/n12'
D=L/'combat-deep-1/run01/build/d1'
OUT=L/'combat-kernel-1/run01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def edit(x,a,b,n=1):
    assert x.count(a)==n,(a,x.count(a),n)
    return x.replace(a,b)
def overlay(src,profile):
    f=src/'src/entity_input/frame.rs'
    x=edit(f.read_text('utf8'),'pub struct Frame {','#[derive(Clone)]\npub struct Frame {')
    x=edit(x,'pub(super) run: RunFacts,','pub(super) run: Arc<RunFacts>,')
    x=edit(x,'pub fn observe(&mut self) -> Frame {','''pub fn observe(&mut self) -> Frame { self.project(None) }
    fn project(&mut self, parent: Option<&Frame>) -> Frame {''')
    x=edit(x,'run: RunFacts::project_run(r, false),','''run: match parent {
                Some(prior) if r.phase()==Phase::Combat && prior.combat.is_some()=>Arc::clone(&prior.run),
                _=>Arc::new(RunFacts::project_run(r, false)),
            },''')
    x=edit(x,'let mut after = self.observe();','''let reuse = SHARE.with(|v|v.get()) && matches!(a,RunAction::PlayCard{..}|RunAction::DrinkPotion{..}|RunAction::EndTurn);
        let mut after = self.project(reuse.then_some(before));''')
    x+='\nthread_local!{pub static SHARE:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}\n'
    f.write_text(x,'utf8')
    f=f.with_name('navigation.rs')
    f.write_text(edit(f.read_text('utf8'),'struct Screen(RunFacts,','struct Screen(Arc<RunFacts>,'),'utf8')
    f=f.with_name('mod.rs')
    if not f.exists():f=src/'src/entity_input.rs'
    f.write_text(f.read_text('utf8')+'\npub use frame::SHARE;\n','utf8')
    b=src/'src/bin'
    f=b/'front.rs'
    x=edit(f.read_text('utf8'),'pub mode:usize,pub comparison','pub kernel:u64,pub micro:usize,pub mode:usize,pub comparison')
    x=edit(x,'Self{comparison:c','Self{kernel:c["kernel"].as_u64().unwrap_or(0),micro:c["micro"].as_u64().unwrap_or(0) as usize,comparison:c')
    x=edit(x,'self.groups.entry(signature(key))','self.groups.entry(if COLLIDE.with(|x|x.get()){0}else{signature(key)})')
    x=edit(x,'self.by.entry(u)','self.by.entry(if COLLIDE.with(|x|x.get()){0}else{u})')
    f.write_text(x+'\nthread_local!{pub(super) static COLLIDE:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}\n','utf8')
    f=b/'collect.rs'
    x=f.read_text('utf8')
    x=edit(x,'#[path="front.rs"] mod front;','#[path="front.rs"] mod front;\n#[path="kernel.rs"] mod kernel;')
    x=edit(x,'let mut repeats=front::Repeated::default();','''let mut repeats=front::Repeated::default();
    let k=if nq.mode==28 || nq.mode==0 {nq.kernel}else{0};
    let mut bench=kernel::Tape::new(nq.micro,k);
    let early=nq.mode>=29 || (nq.mode==28 && k&2!=0);
    front::COLLIDE.with(|x|x.set(k&8!=0));
    spire_engine::entity_input::SHARE.with(|x|x.set(k&1!=0));''')
    x=edit(x,'take().unwrap());if nq.mode>=29{','take().unwrap());if early{')
    x=edit(x,'if repeated.is_none() || nq.mode==30{','if repeated.is_none() || nq.mode==30 || k&16!=0{')
    x=edit(x,'if nq.mode==30{\n                assert_eq!','if nq.mode==30 || k&16!=0{\n                assert_eq!')
    x=edit(x,'if nq.mode>=29{assert_eq!(repeated','if early{assert_eq!(repeated')
    x=edit(x,'routes.visit(before.view(),&branch,&actions,next); let step_clock','''routes.visit(before.view(),&branch,&actions,next);
            if nq.micro!=0 {bench.capture(&branch,before,local,&actions);}
            let step_clock''')
    x=edit(x,'out.known_draws+=drawn;\n            if drawn>0','''out.known_draws+=drawn;
            if nq.micro!=0 {bench.witness(&branch,&moved,drawn as usize);}
            if drawn>0''')
    x=edit(x,'routes.done();out.frontier_pending','''front::COLLIDE.with(|x|x.set(false));
    spire_engine::entity_input::SHARE.with(|x|x.set(false));
    if nq.micro!=0 {extra["micro"]=bench.finish(&out);}
    routes.done();out.frontier_pending''')
    x=edit(x,'let (equivalent,ambiguous)=if nq.mode>=5 {','let lookup=Instant::now();let (equivalent,ambiguous)=if nq.mode>=5 {')
    x=edit(x,'if early{assert_eq!(repeated','por::cost(4,lookup);if early{assert_eq!(repeated')
    x=edit(x,'let t=Instant::now();let parent=Rc::new((branch.clone(),after));por::cost(1,t);','let t=Instant::now();let parent=Rc::new((branch.clone(),after));por::cost(1,t);let sched=Instant::now();')
    x=edit(x,'                        BranchFrame::Shared(parent)','                        por::cost(7,sched);BranchFrame::Shared(parent)')
    f.write_text(x,'utf8')
    (b/'kernel.rs').write_bytes((H/'kernel.rs').read_bytes())
    if profile:
        f=b/'rep4a1.rs'
        x=edit(f.read_text('utf8'),'#[global_allocator]\nstatic ALLOCATOR: System = System;', (H/'alloc.rs').read_text('utf8'))
        f.write_text(x,'utf8')
    else:
        f=b/'rep4a1.rs'
        f.write_bytes(f.read_bytes()+b'\nfn allocs()->[u64;2]{[0,0]}\n')
def build(root,label,fn=overlay,profile=False):
    assert label.isalnum()
    folder=root/'build'/label
    folder.mkdir(parents=True,exist_ok=False)
    src=folder/'source'
    spec=read(D/'meta.json')
    meta=read(N/'meta.json')
    assert sha(N/'night.exe')==meta['binary']['sha256']=='7538fc194c746a65a7c4a6bcca877c826887676b99c8aa28f414a2ae48538118'
    parent=spec['spec']|meta['modified']
    for rel,digest in parent.items():
        p=N/'source'/rel
        assert sha(p)==digest,p
        (src/rel).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(p,src/rel)
    fn(src,profile)
    args=spec['args'][:];args[-1]=str(src/'Cargo.toml')
    tool=Path(args[0]).parent
    target=root/'build/target'
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
       CARGO_HOME=str(root/'build/cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    with (folder/'build.log').open('xb') as stream:
        r=subprocess.run(args,cwd=folder,env=env,stdout=stream,stderr=subprocess.STDOUT)
    if r.returncode:
        print((folder/'build.log').read_text('utf8',errors='replace')[-3400:]);r.check_returncode()
    exe=folder/'kernel.exe';shutil.copyfile(target/'release/rep22_act2_1.exe',exe)
    hashes={p.relative_to(src).as_posix():sha(p) for p in src.rglob('*') if p.is_file()}
    rec=dict(args=args,binary=dict(path=exe.relative_to(A).as_posix(),bytes=exe.stat().st_size,sha256=sha(exe)),
       parent=meta,modified={k:v for k,v in hashes.items()if parent.get(k)!=v},compiler=subprocess.check_output([str(tool/'rustc.exe'),'-Vv'],env=env).decode(),profile=profile)
    (folder/'meta.json').write_text(json.dumps(rec,indent=2),'utf8')
    print(label,rec['binary'])
if __name__=='__main__':build(OUT,sys.argv[1],profile='--profile' in sys.argv)

