"""Install isolated overlay on a new copy of the measured production tree, offline."""
from pobase import *
import pohost
def run(label,*args):
 check(5e9)
 assert label.isalnum()
 meta=read(V/'build.json');meta['code']=read(src.parent/'meta.json')['spec']
 out=Q/'build'/label;t=out/'source';target=Q/'build/target'
 assert not out.exists() and 91<=len(meta['code'])
 spec={};patch={}
 start=clock()
 if label!='plain':
  import tgpatch
  patch=tgpatch.overlay(src,label)
  for p in [HERE/'tgpatch.py',*(HERE/k for k in ('observe.rs','measure.rs','restrict.rs','bindpatch.py') if (HERE/k).is_file())]:put(out/'overlay'/p.name,p.read_bytes())
 for k,h in meta['code'].items():
  a=src/k;assert fh(a)==h
  v=a.read_bytes()
  spec[k]=put(t/k,patch.pop(k,v))
 for k,v in patch.items():spec[k]=put(t/k,v)
 cmd=meta['command'];cmd[-1]=str(t/'Cargo.toml');cmd[cmd.index('-j')+1]='4'
 tool=Path(cmd[0]).parent
 env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),CARGO_HOME=str(W/'infra3a-tools/build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
 log=out/'build.log';pohost.affinity(m=255)
 progress('build',label=label,host=health())
 with log.open('xb')as f:x=subprocess.run(cmd,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
 if x.returncode:
  z=log.read_text('utf8',errors='replace');print(z[z.find('error'):][:1900],z[-320:]);raise RuntimeError('offline build failed')
 path=out/'por.exe';put(path,(target/'release/rep22_act2_1.exe').read_bytes())
 put(out/'meta.json',dict(parent=fh(src.parent/'meta.json'),spec=spec,binary=bind(path,A),build=bind(log,Q),args=cmd,script=fh(HERE/'pobuild.py'),label=label,seconds=clock()-start))
 print(fh(path),now(),round(clock()-start,2))
