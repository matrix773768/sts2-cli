"""Exact source splice over locked KERNEL-2. Only the H2 native boundary, never open_plan."""
from hub5 import *
def replace(text,start,until,value):
    a=text.index(start);b=text.index(until,a)
    return text[:a]+value+'\n'+text[b:]
def native(cc):
    step=cc[cc.index('let step_clock=',cc.index('fn open_plan(')):cc.index('light::differential(before.view()',cc.index('fn open_plan('))]
    step=replace(step,'if nq.micro!=0','if drawn>0','').replace('if use_v{branch.vstep(before,local)}else{branch.step(&before,local)}','branch.step(before,local)')
    step=replace(step,'if early{','state=Some(s);','end=Some(out.card_table.encode(spire_engine::public::boundary_board(&s)));')
    rs=(X/'engine5.rs').read_text('utf8').replace('// @H2_PAID_BOUNDARY@',step)
    cc=replace(cc,'fn open_plan(','struct ActiveNode','')
    cc=replace(cc,'let mut packets=Vec::new();let mut card_table','log["generation_ns"]',r'''
            assert!(open && no_net && !online && pc.mode==2 && pc.variant==6 && pc.cap==192
                && pc.challenge==2 && pc.dose==2 && pc.guard && pc.anchor==0 && nq.mode==0 && !nq.tie);
            let size=pc.amount(v,if co_target{job["co_budget"].as_u64().unwrap()as usize}else{job["transition_limit"].as_u64().unwrap_or(32)as usize});
            assert_eq!(size.0,192);
            FUTURE_ON.with(|x|x.set(job["future_features"]==true));
            let mut witness=Value::Null;
            let demand=job["por"]["reserve"].as_i64().unwrap_or(0)as i32;
            let out=engine5::generate(d,&ranked,salt,size.0,demand,job["por"]["frontier"]==true,&mut witness);
            if nq.counters{
                let (cpu,cycles)=front::ticks();
                log["proposer"]=json!([cpu.wrapping_sub(nclock.0),cycles.wrapping_sub(nclock.1)]);
            }
            FUTURE_ON.with(|x|x.set(false));
            log["f5"]=witness;
            log["stats"]=out.stats();log["prefixes"]=json!(out.prefixes);
            let packets=out.mechanism_packets;let card_table=out.card_table;
            let (mut choices,reference)=(out.choices,out.reference);
            ''')
    cc=replace(cc,'let mut execution=chosen;','if reference { log["chosen"]',r'''
                if reference || forced{(queued,expected)=engine5::submit(&choices,chosen,&card_table);}
                ''')
    cc=replace(cc,'if pc.dose>0 && !priced_first','if pc.observe{por::observation::record();}',r'''
            assert!(sampled.is_none());
            engine5::arbitrate(a,f,r,net,job,d,v,baseline,&ranked,steps,entry_step,
                encounter.map_or("Unknown",|e|e.1),&mut log,&choices,reference,!priced_first,
                &mut native,&mut queued,&mut expected);
            por::end(&log,!queued.is_empty(),native,baseline);
            ''')
    assert 'open_plan(' not in cc
    return '#[path="engine5.rs"] mod engine5;\n'+cc,rs
def build(tag):
    assert tag.isidentifier()
    guard(True)
    b=ref.build
    old=b.old.get('native/input.json')
    assert digest(b.old.OUT/'native/input.json')==b.old.get('native/dune1/build.json')['base']
    assert all(digest(b.SIM/k)==h for k,h in old['rules'].items())
    base=HOST/('clean' if tag.startswith('cold')else 'build')
    out=base/tag;src=out/'source';out.mkdir(parents=True)
    entries={}
    def write(k,v):
        p=src/k;assert src in p.resolve().parents
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb')as f:f.write(v)
        entries[k]=digest(p)
    for k,h in old['base'].items():
        v=(H2/'source'/k).read_bytes();assert hashlib.sha256(v).hexdigest()==h
        if k=='src/bin/collect.rs':
            cc,rs=native(v.decode().replace('\r\n','\n'))
            v=cc.encode();write('src/bin/engine5.rs',rs.encode())
        if k=='src/bin/por.rs':
            assert v.count(b'open_plan(')==1
            v=v.replace(b'open_plan(d,a,f,r,net,&prior,salt,cap,Default::default(),&mut Value::Null)',b'engine5::generate(d,&prior,salt,cap,0,false,&mut Value::Null)')
            assert b'open_plan('not in v
        write(k,v)
    assert 'src/bin/engine5.rs'in entries
    args=LOCK['args'].copy()
    args[-1]=str(src/'Cargo.toml');args[args.index('-j')+1]='3'
    tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(base/'target'),
        CARGO_HOME=str(base/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    record(out/'input.json',dict(inputs=entries,reference=digest(b.old.OUT/'native/input.json'),args=args,build=digest(X/'build5.py')))
    start=time.monotonic()
    with (out/'build.log').open('xb')as fp:
        result=subprocess.run(args,cwd=out,stdout=fp,stderr=-2,env=env)
    if result.returncode:
        print((out/'build.log').read_text('utf8',errors='replace')[-2700:]);result.check_returncode()
    exe=out/'f5.exe';shutil.copyfile(base/'target/release/rep22_act2_1.exe',exe)
    record(out/'pin.json',dict(sha=digest(exe),input=digest(out/'input.json'),elapsed=time.monotonic()-start,at=now()))
    print(get(out/'pin.json'),guard())
if __name__=='__main__':build(sys.argv[1])
