"""Cold build with a fresh Cargo home and target. Preserve dep-info and process I/O accounting."""
from build4s import *
import ctypes as ct
from ctypes import wintypes as wt
import json
def compile_clean(name):
    base=Z4s/'scratch'/name;src=base/'src-only';target=base/'target'
    assert not base.exists()and libs()==read(Z4s/'lock.json')['library']
    base.mkdir(parents=True)
    for n,h in libs().items():
        assert n in ('Cargo.toml','Cargo.lock','.gitattributes')or n.endswith('.rs')
        p=src/n;p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes((LIB/n).read_bytes());assert hashfile(p)==h
        if p.suffix=='.rs':
            assert not re.search(r'(include|include_str|include_bytes|env|option_env)!|std::(fs|env|process|io)|extern "C"|[A-Za-z]:[\\/]|\.\./|run0[0-9]',p.read_text('utf8'))
    e=env(target)
    safe={k:v for k,v in e.items()if k.upper()in ('SYSTEMROOT','WINDIR','COMSPEC','PATHEXT','TEMP','TMP','PROCESSOR_ARCHITECTURE','RUSTC','CARGO_TARGET_DIR','CARGO_BUILD_JOBS','CARGO_INCREMENTAL','CARGO_NET_OFFLINE','CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER')}
    safe.update(PATH=str(TOOLS)+os.pathsep+os.environ['SYSTEMROOT']+'\\System32',CARGO_HOME=str(base/'home'),USERPROFILE=str(base/'account'))
    (base/'account').mkdir()
    results=[]
    def run(args,label):
        t=time.perf_counter()
        p=subprocess.Popen(list(map(str,args)),cwd=src,env=safe,stdin=-3,stdout=-1,stderr=-1)
        out,err=p.communicate()
        buf=(ct.c_ulonglong*6)()
        fn=ct.windll.kernel32.GetProcessIoCounters;fn.argtypes=[wt.HANDLE,ct.c_void_p];fn.restype=wt.BOOL
        assert fn(int(p._handle),ct.byref(buf))
        result=dict(name=label,code=p.returncode,wall=time.perf_counter()-t,read_ops=buf[0],read_bytes=buf[3],
            stdout=out.decode('utf8','replace'),stderr=err.decode('utf8','replace'),cmd=list(map(str,args)))
        results.append(result)
        put4s(f'clean/{name}/{label}.gz',result)
        print(label,p.returncode,round(result['wall'],3),buf[0],buf[3])
        if p.returncode:print(result['stderr'][-1500:],result['stdout'][-350:]);raise ValueError(label)
        return result
    def cargo(op,kind):
        return run([TOOLS/'cargo.exe',*op.split(),'--offline','--locked'],kind)
    compiler=run([TOOLS/'rustc.exe','-Vv'],'compiler')
    metadata=json.loads(cargo('metadata --format-version 1','metadata')['stdout'])
    [pkg]=metadata['packages']
    assert not pkg['dependencies'] and not any('custom-build'in t['kind']for t in pkg['targets'])
    runs=[]
    for label,op in [('tests','test --no-run'),('resume','build --example resume')]:
        result=cargo(op+' --release --message-format=json -vv -j1',label+'-build')
        art=[json.loads(l)for l in result['stdout'].splitlines()]
        [exe]=[Path(v['executable'])for v in art if v.get('executable')and v['profile']['test']==(label=='tests')]
        assert target in exe.resolve().parents
        q=run([exe]+(['--test-threads=1']if label=='tests'else []),label)
        print(q['stdout'][-210:])
        runs.append(dict(label=label,hash=hashfile(exe),read_ops=q['read_ops'],read_bytes=q['read_bytes'],output=q['stdout']))
    deps={p.relative_to(target).as_posix():p.read_text('utf8')for p in target.rglob('*.d')if p.is_file()}
    assert deps and not any(t in line for line in deps.values()for t in ('code.rs','combat-solve-3','combat-math-2','sts2-rep','experiment-logs/combat-solve-3'))
    put4s(f'clean/{name}/dep-info.gz',deps)
    info=dict(name=name,library=libs(),tool=compiler['stdout'],features=[],dependencies=pkg['dependencies'],executions=runs,
        dep_files=len(deps),logs={p.name:hashfile(p)for p in (Z4s/'clean'/name).glob('*.gz')},
        footprint=sum(p.stat().st_size for p in base.rglob('*')if p.is_file()))
    put4s('clean.json',info)
    print('footprint',info['footprint'])
if __name__=='__main__':compile_clean(sys.argv[1])
