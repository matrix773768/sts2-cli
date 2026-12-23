"""Offline instrumented BV8 build, always outside the benchmark. No DLL or original file writes."""
from pfbase import *
def change(t,a,b):
 assert t.count(a)==1,a
 return t.replace(a,b)
def instrument(t):
 t='#[path="pfshadow.rs"] mod pfshadow;\n'+t
 for s,r in [
  ('let mut steps = 0;','pfshadow::begin(od);let mut steps = 0;'),
  ('let out=open_plan(&d,a,f,r,net,&ranked,salt,cap as usize);','pfshadow::start(settled.len(),b.round as u32,steps);let out=open_plan(&d,a,f,r,net,&ranked,salt,cap as usize);pfshadow::record();'),
  ('let actor_timer=Instant::now();','let following=!queued.is_empty();let actor_timer=Instant::now();'),
  ('profile.actor_forward_ns+=actor_timer.elapsed().as_nanos() as u64;', 'let ns=actor_timer.elapsed().as_nanos() as u64;profile.actor_forward_ns+=ns;if following{pfshadow::queue(ns,true);}'),
  ('if let Some(next)=queued.pop_front(){native=next;}','if let Some(next)=queued.pop_front(){native=next;}'),
  ('let logits=net.1.borrow_mut().open_logits(&p,&g);','let logits=pfshadow::logits(&p,&g,||net.1.borrow_mut().open_logits(&p,&g));'),
  ('let binding=audit_binding(before.view(),next);','let uid=pfshadow::visit(branch.environment(),before.view(),next,limit-out.transitions);let binding=audit_binding(before.view(),next);'),
  ('let order=open_scores(after.view(),a,f,r,net,&actions,reference);','pfshadow::after(branch.environment(),&actions,uid);let order=open_scores(after.view(),a,f,r,net,&actions,reference);'),
  ('if od{episode["od_entries"]=Value::Array(od_entries);}', 'if od{episode["od_entries"]=Value::Array(od_entries);pfshadow::flush();}')]:
  t=change(t,s,r)
 return t
def build(label):
 assert label.isalnum()
 meta=read(V/'build.json');src=V/'build'/meta['source']
 out=Q/'shadow'/label;t=out/'source';target=Q/'shadow/target'
 safe(4_000_000_000)
 assert not out.exists()
 spec={}
 for k,h in meta['code'].items():
  a=src/k;assert fh(a)==h
  v=a.read_bytes()
  if k=='src/bin/collect.rs':v=instrument(v.decode()).encode()
  if k=='src/environment.rs':v+=b'\n'+(HERE/'pfenv.rs').read_bytes()
  spec[k]=put(t/k,v)
 k='src/bin/pfshadow.rs';spec[k]=put(t/k,(HERE/'pfshadow.rs').read_bytes())
 args=meta['command'];args[-1]=str(t/'Cargo.toml');args[args.index('-j')+1]='3'
 tool=Path(args[0]).parent
 env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),CARGO_HOME=str(W/'infra3a-tools/build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
 log=out/'build.log'
 with log.open('xb')as f:x=subprocess.run(args,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
 if x.returncode:
  z=log.read_text('utf8',errors='replace');print(z[z.find('error'):][:1450],z[-320:]);raise RuntimeError('offline probe build failed')
 path=out/'perf.exe';put(path,(target/'release/rep22_act2_1.exe').read_bytes())
 put(out/'meta.json',dict(parent=fh(V/'build.json'),spec=spec,binary=bind(path,Q),build=bind(log,Q),args=args,script=fh(HERE/'pfbuild.py')))
 print(fh(path),now())
if __name__=='__main__':
 with writer():verify();build(sys.argv[1])
