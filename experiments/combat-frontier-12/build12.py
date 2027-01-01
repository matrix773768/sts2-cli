"""Isolated native observation and bounded search build. Rules unchanged."""
from lab12 import *
def build(lib=False):
    guard()
    base=read(COLD/'input.json')
    assert digest(COLD/'input.json')==read(COLD/'pin.json')['input']
    out=W/'build';src=out/'src'
    for k,t in base['inputs'].items():
        p=COLD/'src'/k;assert digest(p)==t
        if k!='src/bin/rep4a1.rs':put(src/k,p.read_bytes())
    origin=E.parent/'combat-tree-8-night/tree8.rs'
    dest=src/'src/bin/rep4a1.rs'
    program=origin.read_text(encoding='utf8').split('mod pilot8;')[0]
    if not lib:program+=(E/'probe.rs').read_text(encoding='utf8')
    dest.write_text(program,encoding='utf8')
    args=base['args'];args[-1]=str(src/'Cargo.toml');tool=Path(args[0]).parent
    if lib:args[args.index('--bin'):args.index('--bin')+2]=['--lib']
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(out/'target'),
        CARGO_HOME=str(out/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    t=time.monotonic()
    path=out/f'compile{time.time_ns()}.log'
    with path.open('xb')as f:r=subprocess.run(args,cwd=out,env=env,stdout=f,stderr=-2)
    if r.returncode:
        print(path.read_text(errors='replace')[-3500:]);r.check_returncode()
    if not lib:
        exe=out/'probe.exe';put(exe,(out/'target/release/rep22_act2_1.exe').read_bytes())
        save(out/'manifest.json',dict(seconds=time.monotonic()-t,sha=digest(exe),code=digest(dest),args=args,template=digest(COLD/'input.json')))
    print(time.monotonic()-t,guard(False))
if __name__=='__main__':build('lib' in sys.argv)
