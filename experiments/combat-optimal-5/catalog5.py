"""Extract a static solo generation catalogue from the guarded build."""
from opt import *
def catalog(tag):
    safe()
    dest=J/'build'/tag;dest.mkdir()
    src=HOME/'catalog5.rs'
    tool=Path(read(K/'open.json')['k2']['args'][0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'])
    deps=list((J/'build/target/release/build').rglob('*.rlib'))
    exe=dest/'catalog.exe'
    args=[str(tool/'rustc.exe'),'--edition=2021','-C','linker='+str(next(tool.parent.rglob('*gcc.exe'))),str(src),'-o',str(exe)]
    for path in sorted(set(q.parent for q in deps+list((J/'build/target/release/build').rglob('*.dll')))):args.extend(['-L','dependency='+str(path)])
    for name in ['sts2_core','sts2_content']:
        [rlib]=[q for q in deps if q.name.startswith('lib'+name+'-')]
        args.extend(['--extern',name+'='+str(rlib)])
    subprocess.run(args,cwd=dest,env=env,check=True)
    out=subprocess.check_output([exe],cwd=dest,env=env).decode()
    rows=[v.split()for v in out.splitlines()]
    print(Counter((x[0],x[1])for x in rows))
    print([x[2]for x in rows if x[:2]==['red','Attack']])
    store(dest/'meta.json',dict(at=now(),src=hashfile(src),args=args,rows=rows,binary=hashfile(exe),libs={q.name:hashfile(q)for q in deps}))
if __name__=='__main__':catalog(sys.argv[1])
