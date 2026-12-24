"""Compile independent ACT2-0 verifier under an alternate name. Apply ONE extra public-root reset,
never use the optional cached natural prefix across different counterfactual keys."""
from pobase import *
from tgpatch import sub
p0=L/'rep22-act2-0/native-query-v4';ps=p0/'proof-source'
def overlay():
 m='src/bin/collect.rs';u=(ps/m).read_text('utf8')
 u=sub(u,'if jobs[0]["native_tape"].is_array()', '''if jobs[0]["act2_replay"].is_array(){
    let z:Vec<_>=jobs.as_array().unwrap().iter().map(|q|
      tg_end::replay(q["seed"].as_u64().unwrap()as u32,q["act2_replay"].as_array().unwrap(),q)).collect();
    fs::write(work.join("episodes.json"),serde_json::to_vec(&z).unwrap()).unwrap();
    return;
 }
 if jobs[0]["native_tape"].is_array()''')
 u=sub(u,'let reuse = actual_root.as_ref().filter(|(s,p,_)|','let reuse = actual_root.as_ref().filter(|(s,p,_)|job["tx_at"].is_null() &&')
 u=sub(u,'d = if root_tape.is_some() {','d = if root_tape.is_some() && job["tx_at"].is_null() {')
 u=sub(u,'if pos+1==prefix.len() {','''if job["tx_at"].as_u64()==Some(pos as u64) {
                    shift(&mut d,&mut frame,job);
                }
                if pos+1==prefix.len() {''')
 u=sub(u,'paired::verify(&mut d,frame,tape,job["chance_first_c"]==true)','paired::verify(&mut d,frame,tape,job["chance_first_c"]==true,job)')
 u+='''\n#[path="tg_end.rs"] mod tg_end;
fn shift(d:&mut Driver,f:&mut spire_engine::entity_input::Frame,q:&Value){
    let mut a=Driver::from_environment(d.environment().paired_world(q["tx_key"].as_u64().unwrap()));
    let b=a.observe();let x=b.view();let y=f.view();
    assert!(y.combat.is_some() && x.combat==y.combat && x.masked==y.masked &&
            x.menu==y.menu && x.run.deck==y.run.deck);
    *d=a;*f=b;
}
'''
 p='src/bin/paired.rs';r=(ps/p).read_text('utf8')
 r=sub(r,'first_c: bool) -> Value','first_c: bool, job:&Value) -> Value')
 r=sub(r,'for (step, action) in tape.iter().enumerate() {','''for (step, action) in tape.iter().enumerate() {
        if job["tx_at"].as_u64()==Some((job["prefix"].as_array().unwrap().len()+step)as u64) {
          assert!(!first_c);super::shift(driver,&mut frame,job);
        }''')
 t='src/bin/act2_tape.rs';a=(ps/t).read_text('utf8')
 a=sub(a,'let native=action.as_u64().unwrap() as usize;','''if job["tx_at"].as_u64()==Some(step as u64){shift(&mut driver,&mut frame,job);}
            let native=action.as_u64().unwrap() as usize;''')
 e=(src/'src/bin/act2_evidence.rs').read_text('utf8')
 e=sub(e,'pub fn replay(seed: u32, tape: &[Value])','pub fn replay(seed: u32, tape: &[Value], job:&Value)')
 e=sub(e,'for (index, action) in tape.iter().enumerate() {','''for (index, action) in tape.iter().enumerate() {
        if job["tx_at"].as_u64()==Some(index as u64){super::shift(&mut native,&mut frame,job);}''')
 key='src/outer_value.rs'
 old=(ps/key).read_text('utf8');stamp=(src/key).read_text('utf8');stamp=stamp[stamp.index('pub fn act2_rng_stamp'):]
 assert len(stamp)<400
 return {m:u,p:r,t:a,key:old+'\n'+stamp,'src/bin/tg_end.rs':e}
def run(label):
 import pohost
 check(3e9);out=Q/'build'/label
 parent=p0/'proof-target/release/rep22_act2_proof.exe'
 assert fh(parent)=='84b2c9ae08b801ce53ab47269bd4284204fd800fc86917c2800cb60be1b6ee2d'
 assert not out.exists();patch=overlay();s=out/'source';target=Q/'build/proof-target'
 base={};after={}
 for f in sorted(ps.rglob('*')):
  if f.is_file():
   k=f.relative_to(ps).as_posix();base[k]=fh(f);after[k]=put(s/k,patch.pop(k,f.read_bytes()))
 for k,t in patch.items():after[k]=put(s/k,t)
 cmd=read(Q/'build/f2/meta.json')['args'];cmd[-1]=str(s/'Cargo.toml');cmd[-3]='rep22_act2_proof'
 tool=Path(cmd[0]).parent
 env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),CARGO_HOME=str(W/'infra3a-tools/build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
 log=out/'build.log';pohost.affinity(m=255)
 progress('independent conditional checker build',tag=label)
 with log.open('xb')as f:x=subprocess.run(cmd,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
 if x.returncode:
  z=log.read_text('utf8',errors='replace');print(z[z.find('error'):][:1400],z[-339:]);raise RuntimeError('proof offline build')
 path=out/'verify.exe';put(path,(target/'release/rep22_act2_proof.exe').read_bytes())
 put(out/'meta.json',dict(parent=bind(parent,A),base=base,spec=after,script=fh(HERE/'tgproof.py'),binary=bind(path,A),args=cmd))
 print(now(),fh(path))
