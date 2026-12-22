from brbase import *
def build(version):
 a=B/'native/both-acts/live2';src=a/'source';b=read(a/'build.json')
 out=U/'helper'/version;t=out/'source';dst=U/'helper/target'
 patches={'src/outer_build.rs':'bridge_root.rs','src/bin/collect.rs':'bridge_score.rs'}
 spec={}
 for k,h in b['code'].items():
  p=src/k;assert fh(p)==h,k
  s=p.read_bytes()
  if k in patches:s+=b'\n'+(HERE/patches[k]).read_bytes()
  if k=='src/bin/rep4a1.rs':
   needle=b'    let r = Rules::load();'
   assert s.count(needle)==1
   s=s.replace(needle,needle+b"""
    if args[1]=="stream" {
        use std::io::{BufRead,Write};
        let net=Net::load(work,&f,&r);
        let policy=Policy::new(&net);
        for line in std::io::stdin().lock().lines(){
            let q:Value=serde_json::from_str(&line.unwrap()).unwrap();
            let result=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||collect::bridge(&q,&a,&f,&r,&policy)));
            let out=match result{Ok(Ok(x))=>x,Ok(Err(e))=>json!({"failure":e}),Err(_)=>json!({"failure":"reject"})};
            println!("{}",out);std::io::stdout().flush().unwrap();
        }
        return;
    }""")
  spec[k]=put(t/k,s)
 args=read(V/'build.json')['command'];args[-1]=str(t/'Cargo.toml');args[args.index('-j')+1]='4'
 tool=Path(args[0]).parent
 env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(dst),CARGO_HOME=str(W/'infra3a-tools/build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
 log=out/f'{time.time_ns()}.log'
 with log.open('xb')as f:
  x=subprocess.run(args,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
 if x.returncode:
  print(log.read_text('utf8',errors='replace')[-1100:]);raise RuntimeError('build')
 path=out/'bridge.exe';put(path,(dst/'release/rep22_act2_1.exe').read_bytes())
 tag('helper',dict(parent=fh(a/'build.json'),spec=spec,binary=bind(path),build=bind(log),args=args))
 print(fh(path),now())
if __name__=='__main__':
 with job():build(sys.argv[1])
