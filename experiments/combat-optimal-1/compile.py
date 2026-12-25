from base import *
def compile_fast(v,source='fast'):
    dest=K/'build'/v;dest.mkdir()
    tool=Path(read(K/'open.json')['k2']['args'][0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'])
    path=X/(source+'.rs')
    args=[str(tool/'rustc.exe'),'--edition=2021','-O','-C','overflow-checks=on','-C','linker='+str(next(tool.parent.rglob('*gcc.exe'))),str(path),'-o',str(dest/'dp.exe')]
    subprocess.run(args,env=env,check=True)
    put(dest/'meta.json',dict(binary=hashfile(dest/'dp.exe'),src=hashfile(path),args=args))
if __name__=='__main__':compile_fast(*sys.argv[1:])
