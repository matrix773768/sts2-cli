"""Private copy of the stock probe. Offline build, versioned snapshots of every executable."""
from env5 import *
B=OUT/'native'
def build(tag):
    guard()
    d=B/tag;d.mkdir(parents=True)
    src=B/'source'
    ref=LOG/'combat-optimal-5/run01/build/g3'
    meta=get(ref/'meta.json')
    for f,h in meta['source'].items():assert digest(ref/'source'/f)==h
    if not src.exists():
        for f,h in meta['source'].items():
            save(src/f,(ref/'source'/f).read_bytes())
        with (src/'Cargo.toml').open('ab') as fp:fp.write(b'\n[[bin]]\nname="nnue5"\npath="src/bin/nnue5.rs"\nrequired-features=["rep3-probe"]\n')
    if tag not in ('probe','shadow','arrive'):
        import tap5
        tap5.overlay(B,src)
        if tag!='tap1':tap5.supplement(B)
    parts={}
    for n in ['nnue5','driver5','facts5','nativefacts','online5','definitions5']:
        f=HOME/(n+'.rs')
        if not f.exists():continue
        parts[n]=save(d/f.name,f.read_bytes())
        shutil.copyfile(f,src/'src/bin'/f.name)
    args=meta['args'][:];args[-1]=str(src/'Cargo.toml');args[-3]='nnue5';tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(B/'target'),CARGO_HOME=str(B/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    t=elapsed()
    with (d/'build.log').open('xb')as fp:res=subprocess.run(args,env=env,cwd=d,stdout=fp,stderr=subprocess.STDOUT)
    if res.returncode:print((d/'build.log').read_text('utf8',errors='replace')[-1850:]);res.check_returncode()
    exe=d/'nnue5.exe';shutil.copyfile(B/'target/release/nnue5.exe',exe)
    save(d/'meta.json',dict(upstream=digest(ref/'meta.json'),src=parts,args=args,sha=digest(exe),seconds=elapsed()-t))
    print(tag,round(elapsed()-t,3),digest(exe))
def start(tag,paths=""):
    path=B/tag/'nnue5.exe'
    assert digest(path)==get(path.parent/'meta.json')['sha']
    log=OUT/f'jobs/stderr-{time.time_ns()}.txt'
    with log.open('xb')as e:
        p=subprocess.Popen([str(path)],stdin=-1,stdout=-1,stderr=e,env=dict(os.environ,MODELS_N5=paths,RUST_MIN_STACK='16777216'))
    p.errors5=log
    return p
def ask(p,q):
    p.stdin.write(raw(q)+b'\n');p.stdin.flush()
    b=p.stdout.readline()
    if not b:raise ValueError(p.errors5.read_bytes().decode('utf8','replace')[-1500:])
    return json.loads(b)
def close(p):
    if p.poll()is None:p.stdin.close()
    return p.wait()
if __name__=='__main__':build(sys.argv[1])
