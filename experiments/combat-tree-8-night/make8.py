"""Compile two isolated offline tools against the exact H2/guarded rules."""
from night8 import *
BASE=OUT/'native'
SRC=BASE/'source'
HOOK=r"""
        if t8control && combat {
            assert!(job["open"]==true && !train && job["search"]!=true && !assisted && task=="A");
            let actions=v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>();
            let gate=serde_json::to_vec(&(v.combat,&v.run.deck,&actions,v.masked)).unwrap();
            let stamp=gate.iter().fold(14695981039346656037u64,|h,x|(h^(*x as u64)).wrapping_mul(1099511628211));
            println!("{}",json!({"t8":{"prefix":if steps==entry_step{Some(&tape)}else{None},"step":steps,
                "key":stamp,"enc":encounter,"floor":v.run.floor,"act":v.run.act}}));
            std::io::stdout().flush().unwrap();
            let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();
            let action=line.trim().parse::<i64>().unwrap();
            if action<0{break "ResearchGap".into();}
            native=action as usize;
            assert!(native<v.menu.len() && v.masked!=Some(native));
        }
"""
def relay(code):
    for a,b in [('let no_net=combat && pc.skip(kind);','let t8control=job["tree8"]==true;let no_net=combat && (t8control || pc.skip(kind));'),
        ('let order=if kind==1 || kind==6 || kind==7','let order=if t8control{(0..v.menu.len()).filter(|i|Some(*i)!=v.masked).collect()}else if kind==1 || kind==6 || kind==7'),
        ('        let binding_timer=Instant::now();',HOOK+'        let binding_timer=Instant::now();')]:
        assert code.count(a)==1,a
        code=code.replace(a,b)
    return code
def prepare():
    assert digest(H2/'meta.json')==get('start.json')['h2']
    src=H2/'source'
    receipts={}
    for f in sorted(src.rglob('*')):
        if not f.is_file():continue
        k=f.relative_to(src).as_posix()
        v=f.read_bytes()
        receipts[k]=sha(v)
        if k=='src/bin/collect.rs':v=relay(v.decode('utf8')).encode()
        if k=='Cargo.toml':v+=b'\n[[bin]]\nname="tree8"\npath="src/bin/tree8.rs"\nrequired-features=["rep3-probe"]\n'
        write(SRC/k,v)
    sim={f.relative_to(SIM).as_posix():digest(f)for f in SIM.rglob('*')if f.is_file()}
    save('native/input.json',dict(base=receipts,rules=sim,overlay=digest(SRC/'src/bin/collect.rs')))
N5=LOG/'combat-nnue-5/run01'
def n5pin():
    p=N5/'closed.json'
    assert digest(p)=='998fa0c7ab3f0fdfb63d7ce61419c3ee26f5af82f26f915d09c22950c688bc52'
    return read(p)
def network():
    ref=n5pin();p=N5/'weights/a51/model.bin'
    assert digest(p)==ref['private']['weights/a51/model.bin'][1]
    return p
def n5source():
    ref=n5pin()
    def src(k):
        p=HERE.parent/'combat-nnue-5'/k
        assert digest(p)==ref['code'][k][1]
        return p.read_bytes()
    code={k:src(k)for k in ('facts5.rs','definitions5.rs','online5.rs','nativefacts.rs')}
    old=src('driver5.rs')
    code['memory5.inc']=old[old.index(b'fn memory('):old.index(b'// Each run gets')]
    assert b'fn barrier('not in code['memory5.inc']and b'fn memory(s:&sts2_core::CombatState' in code['memory5.inc']
    return code
def build(tag):
    guard();assert tag.isidentifier()
    if not (BASE/'input.json').is_file():prepare()
    b=get('native/input.json')
    f=SRC/'src/bin/collect.rs'
    want=relay((H2/'source/src/bin/collect.rs').read_bytes().decode('utf8')).encode()
    if f.read_bytes()!=want:
        assert digest(f)==b['overlay']and tag=='relay2'
        save('native/relay/failed.rs',f.read_bytes())
        f.write_bytes(want)
    assert f.read_bytes()==want
    assert all(digest(SIM/f)==v for f,v in b['rules'].items())
    d=BASE/tag;d.mkdir(parents=True,exist_ok=False)
    target='rep22_act2_1'if tag.startswith('relay')else'tree8'
    overlay={}
    if not tag.startswith('relay'):
        if (HERE/'leaf8.rs').is_file():
            for k,v in n5source().items():
                assert not (H2/'source/src/bin'/k).exists()
                dest=SRC/'src/bin'/k;dest.write_bytes(v)
                overlay[k]=sha(v)
            overlay['model.a51']=digest(network())
        for f in HERE.glob('*.rs'):
            write(d/f.name,f.read_bytes())
            dest=SRC/'src/bin'/f.name
            assert not (H2/'source/src/bin'/f.name).exists()
            dest.write_bytes(f.read_bytes())
            overlay[f.name]=digest(dest)
    args=read(H2/'meta.json')['args'];args[-1]=str(SRC/'Cargo.toml');args[-3]=target
    tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(BASE/'target'),
        CARGO_HOME=str(BASE/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    with (d/'build.log').open('xb')as fp:
        result=subprocess.run(args,cwd=d,stdout=fp,stderr=-2,env=env)
    if result.returncode:
        print((d/'build.log').read_text('utf8',errors='replace')[-1650:]);result.check_returncode()
    exe=d/(target+'.exe')
    shutil.copyfile(BASE/f'target/release/{target}.exe',exe)
    receipt=dict(exe=exe.relative_to(OUT).as_posix(),sha=digest(exe),args=args,base=digest(BASE/'input.json'),files=overlay,build=digest(__file__),at=now())
    save('native/'+tag+'/build.json',receipt);info('built',tag,receipt['sha'])
def binary(tag):
    m=get(f'native/{tag}/build.json');exe=OUT/m['exe']
    assert digest(exe)==m['sha']
    return exe
if __name__=='__main__':build(sys.argv[1])
