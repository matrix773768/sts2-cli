from base2 import *
def build(version):
 p=B/'native/both-acts/live2';src=p/'source';meta=read(p/'build.json')
 out=U/'observer'/version;t=out/'source';target=U/'observer/target'
 spec={}
 for k,h in meta['code'].items():
  a=src/k;assert fh(a)==h
  spec[k]=put(t/k,(HERE/'trace2.rs'if k=='src/bin/rep4a1.rs'else a).read_bytes())
 args=read(V/'build.json')['command'];args[-1]=str(t/'Cargo.toml');args[args.index('-j')+1]='2'
 tool=Path(args[0]).parent
 env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),CARGO_HOME=str(W/'infra3a-tools/build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
 log=out/f'{time.time_ns()}.log'
 with log.open('xb')as f:
  x=subprocess.run(args,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
 if x.returncode:
  print(log.read_text('utf8',errors='replace')[-1800:]);raise RuntimeError('observer build failed')
 path=out/'read-tape.exe';put(path,(target/'release/rep22_act2_1.exe').read_bytes())
 tag('observer',dict(parent=fh(p/'build.json'),spec=spec,binary=bind(path),build=bind(log),args=args,source=fh(HERE/'trace2.rs')))
 print(fh(path),now())
if __name__=='__main__':
 with job():build(sys.argv[1])
