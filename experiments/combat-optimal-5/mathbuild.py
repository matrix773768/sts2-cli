"""Standalone new modules. Borrow only the checked unsigned arithmetic and key mixer."""
from opt import *
MODULES=['mech5.rs','vital5.rs','harbor5.rs','hatch5.rs','arsenal5.rs','razor5.rs','pact5.rs','chain5.rs','rock5.rs','forge5.rs','cascade5.rs','guard5.rs','white5.rs','gear5.rs','roster5.rs','chance5.rs','fork5.rs','elite5.rs','stamp5.rs','bonus5.rs','joint5.rs','mist5.rs','ink5.rs','late5.rs','echo5.rs','sculpt5.rs','value5.rs','certificate5.rs','bound5.rs','machine5.rs']
def generate(limbs,modules=MODULES):
    path=FOUR/'kernel.rs'
    q=path.read_text('utf8')
    return q[q.index('use std::{'):q.index('struct V{')].rsplit('#[derive',1)[0].replace('const N:usize=8;',f'const N:usize={limbs};')+'\n'.join((HOME/f).read_text('utf8')for f in modules)
def build(tag,limbs,modules=MODULES):
    safe()
    dest=J/'build'/tag;dest.mkdir(exist_ok=False)
    path=dest/'math.rs';store(path,generate(limbs,modules).encode())
    tool=Path(read(K/'open.json')['k2']['args'][0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'])
    args=[str(tool/'rustc.exe'),'--edition=2021','-O','-C','overflow-checks=on','-C','linker='+str(next(tool.parent.rglob('*gcc.exe'))),str(path),'-o',str(dest/'math.exe')]
    subprocess.run(args,env=env,check=True)
    store(dest/'meta.json',dict(binary=hashfile(dest/'math.exe'),src=hashfile(path),modules={k:hashfile(HOME/k)for k in modules},args=args,at=now(),limbs=limbs,state_bytes=int(path.read_text('utf8').split('const KEYS:usize=')[1].split(';')[0]),wide='deal_unit:u128'in path.read_text('utf8')))
    print(tag,hashfile(path),now())
if __name__=='__main__':build(sys.argv[1],int(sys.argv[2]))
