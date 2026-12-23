"""Rebuild an offline replay observer from the pinned BV8 producer source."""
from foundation import *
def build(version):
 meta=read(V/'build.json');src=V/'build'/meta['source']
 out=U/'observer'/version;t=out/'source';target=U/'observer/target'
 spec={}
 for k,h in meta['code'].items():
  a=src/k;assert fh(a)==h
  spec[k]=put(t/k,(HERE/'tape.rs'if k=='src/bin/rep4a1.rs'else a).read_bytes())
 args=meta['command'];args[-1]=str(t/'Cargo.toml');args[args.index('-j')+1]='3'
 tool=Path(args[0]).parent
 env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),CARGO_HOME=str(W/'infra3a-tools/build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
 log=out/f'{time.time_ns()}.log'
 with log.open('xb')as f:x=subprocess.run(args,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
 if x.returncode:
  print(log.read_text('utf8',errors='replace')[-1850:]);raise RuntimeError('observer build failed')
 path=out/'read-tape.exe';put(path,(target/'release/rep22_act2_1.exe').read_bytes())
 put(U/'observer.json',dict(parent=fh(V/'build.json'),spec=spec,binary=bind(path),build=bind(log),args=args,source=fh(HERE/'tape.rs')))
 print(fh(path),now())
if __name__=='__main__':
 with writer():verify_pins();build(sys.argv[1])
