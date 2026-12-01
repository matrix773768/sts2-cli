"""Build a separate worker from the frozen REP-6A source tree."""
from pathlib import Path
import os,shutil,subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2];WORK=ROOT/"rep6b-work";ENGINE=WORK/"engine"
BASE=ROOT/"rep6-work/engine"
def once(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
def main():
    if not ENGINE.exists():shutil.copytree(BASE,ENGINE)
    c=(BASE/"src/bin/collect.rs").read_text(encoding="utf8")
    c='#[path="battle_local.rs"] mod battle_local;\n'+c
    c=once(c,'let mut report = vec![];', '''let mut report = vec![];
        let outside_net=if jobs.as_array().unwrap().iter().any(|j|j["task"]=="A" && j["local"]==true){
            Some(Net::load(Path::new(&std::env::var("REP6B_OUTSIDE").expect("frozen outside policy")),f,r))
        }else{None};
        let outside_policy=outside_net.as_ref().map(Policy::new);''')
    c=once(c,'let mut detailed=vec![];', 'let mut mech=vec![];let mut forecast=[0usize;2];let mut build_id=String::new(); let mut detailed=vec![];')
    c=once(c,'if harvest && (v.run.act >= 2 || room == "Elite" || b > 0)', 'if harvest')
    c=once(c,'let mut p = prepare(s,a,f);','''let localized;
            let compact=combat && job["local"]==true;
            let s=if compact {localized=battle_local::local(s,v,job["upgrade"]==true);&localized}else{s};
            let mut p = prepare(s,a,f);
            if compact && job["upgrade"]==true{let counts=battle_local::forecast(s,&mut p,v);for j in 0..2{forecast[j]+=counts[j];}}
            if steps==0 && practice{
                let mut parts:Vec<_>=v.run.deck.iter().map(|c|format!("{c:?}")).collect();
                parts.sort();let text=format!("{parts:?}{:?}",v.run.relics);
                build_id=format!("{:016x}",text.bytes().fold(14695981039346656037u64,|z,b|(z^b as u64).wrapping_mul(1099511628211)));
            }''')
    c=once(c,'let g = net.graph(s, &p, r);','''if combat && job["labels"]==true{mech.push(battle_local::labels(&p,v));}
            let other=outside_policy.as_ref().filter(|_|!combat);
            let g = if let Some(pol)=other{pol.graph(s,&p,r)}else{net.graph(s,&p,r)};''')
    call='net.1.borrow_mut().run_phase(&p,&g,!combat,temp,job["audit_menu"]==true || job["detail"]==true)'
    c=once(c,call,'if let Some(pol)=other{'+call.replace('net.1','pol.1')+'}else{'+call+'}')
    c=once(c,'row["task"] = json!(task);','row["task"] = json!(task);row["labels"]=json!(mech);row["forecast"]=json!(forecast);row["build_id"]=json!(build_id);')
    c=once(c,'let mut p=prepare(s,a,f);','''let local;
                let s=if job["local"]==true{local=battle_local::local(s,v,job["upgrade"]==true);&local}else{s};
                let mut p=prepare(s,a,f);
                if job["upgrade"]==true{battle_local::forecast(s,&mut p,v);}''')
    c=once(c,'(false,false),(true,false),(false,true)','(false,false),(true,false),(false,true)')
    c=once(c,'let local;\n                let s=if job["local"]','''let mut noise=s.clone();let mut inside=vec![false;s.entities.len()];
                for (i,e) in s.entities.iter().enumerate(){
                    inside[i]=e.kind==spire_engine::entity_input::Kind::Player as i32 || usize::try_from(e.parent).is_ok_and(|j|inside[j]);
                    if !inside[i]{for x in &mut noise.values[e.value_offset as usize..(e.value_offset+e.value_count)as usize]{*x=137;}}
                }
                let s=if rng{&noise}else{s};
                let local;
                let s=if job["local"]''')
    (ENGINE/"src/bin/collect.rs").write_text(c,encoding="utf8")
    shutil.copyfile(HERE/"local.rs",ENGINE/"src/bin/battle_local.rs")
    preview="src/bin/preview.rs"
    pr=(BASE/preview).read_text(encoding="utf8")
    # Extra certified non-interacting relics apply only to local battle jobs.
    pr=once(pr,'let n=p.groups.len();','let local=p.ids.first()==Some(&(7000+spire_engine::entity_input::Kind::Player as u16));let n=p.groups.len();')
    pr=once(pr,'b.relics.iter().all(|(s,_)|matches!', 'b.relics.iter().all(|(s,_)|(local && matches!(s.as_str(),"LastingCandy"|"SwordOfStone")) || matches!')
    (ENGINE/preview).write_text(pr,encoding="utf8")
    s=(BASE/"src/capacity/model.rs").read_text(encoding="utf8")
    s=once(s,'    mask_strategy: bool,','    mask_strategy: bool,\n    rho:f32,')
    s=once(s,'    rho:f32,','    rho:f32,\n    battle:bool,')
    s=once(s,'            mask_strategy: w.doc','            battle:w.doc["battle"]==true,\n            mask_strategy: w.doc')
    s=once(s,'selected[i]=(3..=5)','selected[i]=self.battle || (3..=5)')
    s=once(s,'if zone==7041 {','if zone==7041 && !self.battle {')
    s=once(s,'            memory: Memory::load(&w),','            rho:w.doc["rho"].as_f64().unwrap_or(1.) as f32,\n            memory: Memory::load(&w),')
    s=once(s,'let mut z = self.action.run(&cats[n + i]);','let mut ah=[0.;H];\n            if outside || self.memory.is_none() || self.rho>0. {\n            let mut z = self.action.run(&cats[n + i]);')
    s=once(s,'let mut ah=(if outside {&self.outside_actor} else {&self.actor}).run(&z.map(f32::tanh));','ah=(if outside {&self.outside_actor} else {&self.actor}).run(&z.map(f32::tanh));\n            if !outside && self.memory.is_some(){for x in &mut ah{*x*=self.rho;}}}')
    s=once(s,'    battle:bool,','    battle:bool,\n    mechanism_aux:Option<Linear<64,6>>,')
    s=once(s,'            battle:w.doc','            mechanism_aux:if w.doc["tensors"]["mechanism_aux.weight"].is_array(){Some(l!("mechanism_aux",true))}else{None},\n            battle:w.doc')
    s=once(s,'let mut aux=vec![];', 'let mut aux=vec![];let mut aux_mech=vec![];')
    s=once(s,'if let (Some(m),Some(cache))=(&self.memory,&local){add(&mut ah,&m.action(cache,&cats[n+i],s,d),1.);}', '''let mut query=None;
            if let (Some(m),Some(cache))=(&self.memory,&local){let (o,q)=m.action(cache,&cats[n+i],s,d);add(&mut ah,&o,1.);query=Some(q);}''')
    s=once(s,'let a=ah.map(f32::tanh);','let a=ah.map(f32::tanh);if audit{if let Some(layer)=&self.mechanism_aux{aux_mech.extend(layer.run(query.as_ref().unwrap_or(&a)).map(|z|[z,0.]));}}')
    s=once(s,'aux.extend(self.outcome.run(&state).map(|x|[x,0.]));','aux.extend(self.outcome.run(&state).map(|x|[x,0.]));aux.extend(aux_mech);')
    s=once(s,'let ac = self.global.run(', 'let ac = if !outside && self.memory.is_some() && self.rho==0.{[0.;96]}else{self.global.run(')
    s=once(s,'        );\n        let vc = self','        )};\n        let vc = self')
    mem_path="src/capacity/action_memory.rs"
    mem=(BASE/mem_path).read_text(encoding="utf8")
    mem=once(mem,'tgt:i32)->Row','tgt:i32)->(Row,Row)')
    mem=once(mem,'measured(6,start);output','measured(6,start);(output,q)')
    (ENGINE/mem_path).write_text(mem,encoding="utf8")
    (ENGINE/"src/capacity/model.rs").write_text(s,encoding="utf8")
    t=ROOT/"infra3a-tools";bindir=next((t/"build-rustup/toolchains").glob("*/bin"))
    linker=next((t/"build-rustup/toolchains").rglob("*gcc.exe"))
    env=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(t/"build-cargo"),
             CARGO_TARGET_DIR=str(WORK/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    subprocess.run([bindir/"cargo.exe","--config",str(t/"local.toml"),"build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",str(ENGINE/"Cargo.toml")],env=env,check=True)
if __name__=="__main__":main()
