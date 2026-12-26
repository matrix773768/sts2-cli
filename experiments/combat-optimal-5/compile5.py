"""Build the local expectation kernel from immutable OPTIMAL-4 rule functions."""
from opt import *
def source5():
    q=(FOUR/'kernel.rs').read_text('utf8')
    def region(a,b):return q[q.index(a):q.index(b)]
    rules=region('use std::{','const N:')+region('const H:', '#[derive(Copy,Clone,PartialEq')+region('type B=', 'struct Solver')
    return rules+(HOME/'roll.rs').read_text('utf8')
def build(tag):
    safe()
    dest=J/'build'/tag;dest.mkdir(exist_ok=False)
    path=dest/'main.rs';store(path,source5().encode())
    tool=Path(read(K/'open.json')['k2']['args'][0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'])
    args=[str(tool/'rustc.exe'),'--edition=2021','-O','-C','overflow-checks=on','-C','linker='+str(next(tool.parent.rglob('*gcc.exe'))),str(path),'-o',str(dest/'roll.exe')]
    subprocess.run(args,env=env,check=True)
    store(dest/'meta.json',dict(binary=hashfile(dest/'roll.exe'),src=hashfile(path),args=args,at=now()))
    print(tag,hashfile(path),now())
if __name__=='__main__':build(sys.argv[1])
