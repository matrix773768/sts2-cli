"""Isolated observer and public card callback on the frozen CO1 collector."""
import sys,os,time,shutil,subprocess,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
R=D.parents[1]
A=Path(os.getenv('STS2_ASSET_ROOT',R.parent/'sts2-assets')).resolve()
Y=A/'experiment-logs'/D.name/'main'
CO=Y.parents[1]/'combat-order-1/main'
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,x):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_name(p.name+'.'+str(time.time_ns())+'.tmp')
    with tmp.open('xb') as f:
        f.write(json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True).encode())
        f.flush()
        os.fsync(f.fileno())
    assert not p.exists()
    tmp.rename(p)
def check(y=Y):
    assert __debug__ and (y/'start.json').is_file() and not (y/'closed.json').exists()
    assert shutil.disk_usage(y).free>105_000_000_000
def inventory(d):
    return {p.relative_to(d).as_posix():digest(p) for p in d.rglob('*') if p.is_file()}
def patch(txt,before,after):
    assert txt.count(before)==1,before
    return txt.replace(before,after)
def overlay(t):
    e=t/'src/environment.rs'
    e.write_text(e.read_text('utf8')+'\n'+(D/'entrance.rs').read_text('utf8'),encoding='utf8')
    p=t/'src/setup.rs'
    key='    let pct = hp_floor(0);'
    p.write_text(patch(p.read_text('utf8'),key,key+'''
    if room==RoomType::Boss {crate::environment::od_before(rs,act);}'''),encoding='utf8')
    p=t/'src/bin/collect.rs'
    s=p.read_text('utf8')
    k='let mut outer_root=Value::Null;'
    s=patch(s,k,k+'''
        if let Some(t)=job["od_restore"].as_array(){
            report.push(json!({"entry":od_restore(d,t),"search_log":[]}));continue;
        }
        let od=job["od"]==true && sampled.is_none() && live.is_none();
        let mut od_entries:Vec<Value>=vec![];''')
    k='if job["ov_control"]==true && (!through_act2 || v.run.act==1) && ov_decision["kind"]!="fixed" {'
    s=patch(s,k,'''if od && job["od_cards"]==true && ov_decision["kind"]=="card" {
                let clock=Instant::now();
                let request=json!({"public":spire_engine::outer_value::snapshot(&d,&frame),
                    "decision":ov_decision,"step":steps,"mask":v.masked,"legal":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),
                    "offers":v.run.card_reward,"bundle":v.run.card_reward_bundles,"enchant":v.run.card_reward_enchants,
                    "boss":d.environment().od_visible(),"after":passed.contains(&v.run.act)});
                println!("{}",json!({"ov_menu":request}));
                std::io::stdout().flush().unwrap();
                let mut line=String::new();
                std::io::stdin().read_line(&mut line).unwrap();
                native=line.trim().parse::<usize>().unwrap();
                assert!(v.masked!=Some(native));
                assert!(ov_decision["candidates"].as_array().unwrap().iter().any(|a|a["id"]==native));
                inference_ns+=clock.elapsed().as_nanos() as u64;
            } else '''+k)
    k='let step_result = if stop_c && combat {'
    s=patch(s,k,'''if od && !combat{spire_engine::environment::od_begin(false);}
            '''+k)
    k='BOUNDARIES.with(|buf|for board in buf.borrow_mut().drain(..)'
    s=patch(s,k,'''if od && !combat{
                if let Some(mut mark)=spire_engine::environment::od_take(){
                    mark["step"]=json!(steps);
                    mark["edge"]=json!(native);
                    mark["target"]=json!(d.environment().encounter());
                    mark["outcome"]=json!(format!("{:?}",d.environment().outcome()));
                    od_entries.push(mark);
                }
            }
            '''+k)
    k='episode["search_log"]=Value::Array(menu_log);'
    s=patch(s,k,'''if od{episode["od_entries"]=Value::Array(od_entries);}
        '''+k)
    p.write_text(s+'\n'+(D/'restore.rs').read_text('utf8'),encoding='utf8')
def build(y=Y,fn=overlay):
    check(y)
    b=json.loads((CO/'build.json').read_bytes())
    source=CO/'build'/b['source']
    assert inventory(source)==b['code']
    root=y/'build'
    t=root/('source'+str(time.time_ns()))
    shutil.copytree(source,t)
    fn(t)
    tools=R.parent/'infra3a-tools'
    tool=next((tools/'build-rustup/toolchains').glob('*/bin'))
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(root/'target'),
             CARGO_HOME=str(tools/'build-cargo'),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    args=[tool/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked','--release','-j','6',
          '--features','rep3-probe','--bin','rep22_act2_1','--manifest-path',t/'Cargo.toml']
    with (root/(t.name+'.log')).open('xb') as f:
        subprocess.run(args,check=True,env=env,stdout=f,stderr=subprocess.STDOUT)
    assert inventory(source)==b['code']
    binary=root/'target/release/rep22_act2_1.exe'
    ref=dict(path=binary.relative_to(A).as_posix(),sha256=digest(binary),bytes=binary.stat().st_size)
    put(y/'build.json',dict(source=t.name,parent=digest(CO/'build.json'),code=inventory(t),binary=ref,command=list(map(str,args))))
    print(ref)
if __name__=='__main__':build()
