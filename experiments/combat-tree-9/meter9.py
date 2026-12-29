"""Read-only post-hoc replay. Distinguish player as dealer from card context."""
from lab9 import *
SRC_METER=r'''
fn run(q:&V)->Res<V>{
 let(mut d,mut f)=replay(q)?;
 let mut events=vec![];let mut hits=vec![];let mut keys=vec![];
 for (step_id,j) in q["ledger"].as_array().unwrap().iter().enumerate(){
  keys.push(key(&f));
  tr::clear();tr::set_armed(true);
  f=step(&mut d,&f,j.as_u64().unwrap()as usize)?;
  tr::set_armed(false);assert_eq!(tr::dropped(),0);
  let rows=tr::take();
  for (i,v) in rows.iter().enumerate(){
   if v.target_id=="rep9d_hp"{
    let paid=(v.hp_before-v.hp_after).max(0);
    events.push((step_id,v.dealer.clone(),v.source.clone(),paid,v.hp_before,v.hp_after));
    if paid>0{
     let dealer=rows.get(i+1).filter(|r|r.target_id=="player"&&r.hp_before==v.hp_before&&r.hp_after==v.hp_after)
       .map(|r|r.dealer.as_str()).unwrap_or("other_write");
     hits.push((step_id,dealer.to_owned(),v.source.clone(),paid));
    }
   }
  }
 }
 if f.view().combat.is_some()&&d.environment().outcome().is_none(){return Err("incomplete".into())}
 let hp=if d.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp};
 Ok(json!({"keys":keys,"hp":hp,"events":events,"hits":hits}))
}
fn main(){
 std::thread::Builder::new().stack_size(24<<20).spawn(||{
 for line in std::io::stdin().lock().lines(){
   let input:V=serde_json::from_str(&line.unwrap()).unwrap();
   let x=run(&input).unwrap();
   assert!(Environment::take_assists().is_empty());
   println!("{x}");std::io::stdout().flush().unwrap();
 }
 }).unwrap().join().unwrap()
}
'''
def prepare(tag):
    guard(True)
    dest=OUT/'review'/tag/'meter2'
    if (dest/'bind.json').exists():
        meta=read(dest/'bind.json')
        assert meta['exe']==digest(dest/'meter.exe')and meta['script']==digest(__file__)
        return dest
    f=get(tag+'/freeze.json')
    assert digest(HERE/'tree9.rs')==f['source']['tree9.rs']
    src=(HERE/'tree9.rs').read_text('utf8').split('fn real(')[0]+SRC_METER
    dest.mkdir(parents=True,exist_ok=True)
    file=dest/'meter.rs'
    if not file.exists():write(file,src.encode())
    assert file.read_bytes()==src.encode()
    tools=Path(get('start.json')['args'][0]).parent
    env=dict(os.environ,PATH=str(tools)+os.pathsep+os.environ['PATH'])
    args=[str(tools/'rustc.exe'),'--edition=2021','-C','opt-level=2','-C','linker='+str(next(tools.parent.rglob('*gcc.exe'))),'-A','warnings','-o','meter.exe']
    release=BASE/'target/release'
    paths=sorted(set(p.parent for p in release.rglob('*') if p.suffix in ('.rlib','.dll','.rmeta')))
    for p in paths:args.extend(['-L','dependency='+str(p)])
    external={}
    for crate in ('serde_json','sts2_core','spire_engine'):
        p,=release.rglob(f'lib{crate}-*.rlib')
        args+=['--extern',crate+'='+str(p)];external[crate]=digest(p)
    args+=['meter.rs']
    r=subprocess.run(args,cwd=dest,env=env,capture_output=True)
    if r.returncode:
        write(dest/f'error-{time.time_ns()}.log',r.stderr)
        print(r.stderr.decode(errors='replace')[:1200]);r.check_returncode()
    write(dest/'bind.json',dict(exe=digest(dest/'meter.exe'),script=digest(__file__),source=digest(file),external=external,cmd=args))
    return dest
class Meter(Tree):
    def __init__(self,tag):
        folder=prepare(tag)
        self.exe=folder/'meter.exe';self.log=folder/f'run-{time.time_ns()}.log'
        with self.log.open('xb')as log:
            self.p=subprocess.Popen([self.exe],stdin=-1,stdout=-1,stderr=log)
def read_damage(meter,req,x):
    v=meter.ask(**req,ledger=x['tape'])
    assert all(x['ledger'][k]==v[k] for k in ('keys','events','hp'))
    assert v['hp']==x['settled']
    fees=[0]*len(x['tape']);pay=Counter();other=Counter()
    for i,dealer,src,n in v['hits']:
        side=dealer.split(':')[0]
        fees[i]+=n;pay[side]+=n
        if side not in ('player','enemy'):other[side+'/'+src]+=n
    assert fees==x['fees'] and sum(pay.values())==x['paid']
    return dict(self_hp=pay['player'],enemy_hp=pay['enemy'],unattributed=other,hitsha=sha(raw(v['hits'])))
if __name__=='__main__':print(prepare(sys.argv[1]))
