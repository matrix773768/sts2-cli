"""Relink the exact frozen external libraries, never run cargo in the archive."""
from labd import *
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def inputs():
    v={}
    for f in 'combo.rs definitions5.rs facts5.rs kernel9.rs math12.rs memory5.inc nativefacts.rs nn9.rs online5.rs por12.rs por9.rs tree9.rs wide12.rs'.split():
        assert digest(SRC/f)==read(H/'b7/inputs.json')['src']['src/bin/'+f]
        v[f]=(SRC/f).read_text('utf8')
    return v
def build(tag,src):
    verify();guard(True)
    d=OUT/'bin'/tag
    assert tag.isidentifier()and not d.exists()
    d.mkdir(parents=True)
    for k,b in src.items():
        assert Path(k).name==k
        write(d/k,b.encode())
    paths=set();extern=[];libs='spire_engine combat_math_engine sts2_core sts2_content rand serde serde_json'.split()
    for k,h in get('start.json')['deps'].items():
        f=H/k;assert digest(f)==h;paths.add(str(f.parent))
        for lib in libs:
            if f.name.startswith('lib'+lib+'-') and f.suffix=='.rlib':
                extern.extend(['--extern',lib+'='+str(f)])
    assert len(extern)==2*len(libs)
    args=[str(TOOL/'rustc.exe'),'--edition=2021','--cfg','full','--cfg','feature="rep3-probe"','-C','target-cpu=native',
        '-C','opt-level=3','-C','codegen-units=16','-C','overflow-checks=on','-C','debug-assertions=off','-A','warnings',
        '-C','linker='+rustenv()['CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER']]
    for path in sorted(paths):args+=['-L','dependency='+path]
    args+=extern+['tree9.rs','-o','tree9.exe']
    t=time.perf_counter()
    p=subprocess.run(args,cwd=d,env=rustenv(),capture_output=True)
    write(d/'stderr.log',p.stderr)
    if p.returncode:
        print(p.stderr.decode(errors='replace')[:2300]);raise RuntimeError(tag)
    info(tag,time.perf_counter()-t,save(f'bin/{tag}/pin.json',dict(exe=digest(d/'tree9.exe'),args=args,
        compiler=BIND['compiler'],generated={k:digest(d/k)for k in src},code=code())))
if __name__=='__main__':build('clean',inputs())
