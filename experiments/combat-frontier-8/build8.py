from lab8 import *
def build(tag):
    assert tag.isidentifier()
    out=W/'bin'/(tag+'.exe');out.parent.mkdir(exist_ok=True,parents=True);assert not out.exists()
    env=dict(os.environ,PATH=str(BIN)+os.pathsep+os.environ['PATH'])
    flags=[str(BIN/'rustc.exe'),'--edition=2021','-O','-C','overflow-checks=on','-C','linker='+str(next(BIN.parent.rglob('*gcc.exe'))),'core.rs','-o',str(out)]
    t=tick('build',True)
    data={f.name:digest(f)for f in E.glob('*.rs')}
    for k in data:put(W/'src'/tag/k,(E/k).read_bytes())
    result=subprocess.run(flags,cwd=E,env=env,stdout=subprocess.PIPE,stderr=-2)
    secs=time.monotonic()-t['clock']
    log(W/'bin'/(tag+'.json'),dict(src=data,flags=flags,seconds=secs,code=result.returncode,log=result.stdout.decode('utf8','replace'),
        sha=digest(out)if out.exists()else None))
    if result.returncode:print(result.stdout.decode('utf8','replace'));result.check_returncode()
    print(tag,round(secs,2),digest(out))
if __name__=='__main__':build(sys.argv[1])
