"""Standalone research binary on the pinned H2 rules. Does not compile an old decision bin."""
from lab3 import *
def build(tag):
    assert tag.isidentifier()
    guard(True)
    b=ref.build
    old=b.old.get('native/input.json')
    assert digest(b.old.OUT/'native/input.json')==b.old.get('native/dune1/build.json')['base']
    assert all(digest(b.SIM/k)==h for k,h in old['rules'].items())
    base=HOST/'build';src=base/'src';out=base/tag;out.mkdir(parents=True)
    entries={}
    def write(k,v):
        p=src/k
        assert src in p.resolve().parents
        p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists()or p.read_bytes()!=v:p.write_bytes(v)
        entries[k]=digest(p)
    for k,h in old['base'].items():
        v=(b.H2/'source'/k).read_bytes();assert hashlib.sha256(v).hexdigest()==h
        if k=='Cargo.toml':v+=b'\n[[bin]]\nname="planner"\npath="src/bin/planner.rs"\n'
        if not k.startswith('src/bin/'):write(k,v)
    for f in X.glob('*.rs'):
        write('src/bin/'+f.name,f.read_bytes())
        (out/f.name).write_bytes(f.read_bytes())
    args=b.nine.get('start.json')['args']
    args[-1]=str(src/'Cargo.toml');args[-3]='planner';args[args.index('-j')+1]='3'
    tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(base/'target'),
        CARGO_HOME=str(base/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    record(out/'input.json',dict(inputs=entries,reference=digest(b.old.OUT/'native/input.json'),args=args,build=digest(X/'build3.py')))
    start=time.monotonic()
    with (out/'build.log').open('xb')as fp:
        result=subprocess.run(args,cwd=out,stdout=fp,stderr=-2,env=env)
    if result.returncode:
        print((out/'build.log').read_text('utf8',errors='replace')[-2700:]);result.check_returncode()
    exe=out/'planner.exe';shutil.copyfile(base/'target/release'/exe.name,exe)
    record(out/'pin.json',dict(sha=digest(exe),input=digest(out/'input.json'),elapsed=time.monotonic()-start,at=now()))
    print(get(out/'pin.json'),guard())
if __name__=='__main__':build(sys.argv[1])
