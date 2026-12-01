"""Build a separate native collector from the frozen REP-6B source."""
import os
import shutil
import subprocess
from contract import BUILD,HERE,ROOT,EXE,FIELDS

def replace(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)

def build():
    engine=BUILD/"engine"
    shutil.copytree(ROOT/"rep6b-work/engine",engine,dirs_exist_ok=True)
    p=engine/"src/capacity/model.rs"
    s=p.read_text(encoding="utf8")
    s=replace(s,"    mechanism_aux:Option", "    tactical:Option<(Linear<72,64>,Linear<64,14>,Linear<14,1>)>,\n    mechanism_aux:Option")
    s=replace(s,"            mechanism_aux:if","            tactical:if w.doc[\"rep7b\"]==true{Some((l!(\"direct_num\",false),l!(\"tactical\",true),l!(\"tactical_read\",false)))}else{None},\n            mechanism_aux:if")
    s=replace(s,"let (o,q)=m.action(cache,&cats[n+i],s,d);add(&mut ah,&o,1.);query=Some(q);", """
                let (o,mut q)=m.action(cache,&cats[n+i],s,d);
                if let Some((direct,_,_))=&self.tactical {
                    let mut numbers=[0.;72];
                    let fields:FIELDS_TYPE=FIELDS_LIST;
                    for (role,(node,kind)) in [(s,7002u16),(d,7006),(0,7001)].into_iter().enumerate(){
                        if let Ok(j)=usize::try_from(node){
                            let first=if j==0{0}else{p.ends[j-1] as usize};
                            if p.ids[first]==kind{
                                for (k,&f) in fields[role].iter().enumerate(){
                                    let dest=role*24+3*k;
                                    numbers[dest..dest+3].copy_from_slice(&input.num[j][3*f..3*f+3]);
                                }
                            }
                        }
                    }
                    add(&mut q,&direct.run(&numbers),1.);
                    add(&mut ah,&m.output.run(&q),1.);
                }else{add(&mut ah,&o,1.);}
                query=Some(q);""".replace("FIELDS_TYPE","[[usize;8];3]").replace("FIELDS_LIST",str([list(x) for x in FIELDS])))
    s=replace(s,"if audit{if let Some(layer)=&self.mechanism_aux","if audit && self.tactical.is_none(){if let Some(layer)=&self.mechanism_aux")
    s=replace(s,"let future=self.future.run(&a);","let mut future=self.future.run(&a);\n            let mut adjustment=0.;\n            if let Some((_,head,score))=&self.tactical{if let Some(q)=query {let y=head.run(&q);adjustment=score.run(&y)[0];if audit{aux_mech.extend(y.map(|v|[v,0.]));} future[0]=0.;future[2]=0.;}}")
    s=replace(s,"self.logit.run(&a)[0]+self.readout.run(&future)[0]","self.logit.run(&a)[0]+self.readout.run(&future)[0]+adjustment")
    p.write_text(s,encoding="utf8")
    p=engine/"src/environment.rs"
    s=p.read_text(encoding="utf8")
    s=replace(s,"    pub fn encounter(&self)", """    pub fn roster_identity(&self)->Option<Vec<u32>> {
        self.rm.combat.as_ref().map(|s|s.enemy_uids.iter().map(|id|id.0.get()).collect())
    }
    pub fn encounter(&self)""")
    p.write_text(s,encoding="utf8")
    p=engine/"src/rep3_witness.rs"
    with p.open("a",encoding="utf8") as f:f.write((HERE/"practice.rs").read_text())
    p=engine/"src/bin/collect.rs";s=p.read_text(encoding="utf8")
    s=replace(s,'        if job["fixture"]==true {', """
        if let Some(variant)=job["practice_build"].as_u64(){
            assert!(job["aux_only"]==true && task=="C");
            let mut env=d.environment().clone();
            spire_engine::rep3_witness::practice_build(&mut env,variant,job["rng"].as_u64().unwrap());
            d=Driver::from_environment(env);frame=d.observe();
        }
        if job["fixture"]==true {""")
    legacy=(HERE.parent/"TacticalLabels/search.rs").read_text()
    ordinary=legacy[legacy.index("fn species("):legacy.index("fn threat(")]
    s+=ordinary+(HERE/"observed.rs").read_text()
    s=replace(s,"let mut mech=vec![];","let mut observation_tags=vec![];let mut observations=vec![]; let mut mech=vec![];")
    s=replace(s,"            let next = match d.step",'''            let enemy_ids=if job["observed"]==true {d.environment().roster_identity()}else{None};
            let next = match d.step''')
    s=replace(s,'            if job["audit_menu"]==true {\n                let start=', '''            if job["observed"]==true{
                let before=v.combat.unwrap(); let after=next.view();
                let stable=enemy_ids.is_some() && enemy_ids==d.environment().roster_identity();
                let target=match v.menu[native]{PlayCard{target,..}|DrinkPotion{target,..}=>target.map(|t|t as usize),_=>None};
                let hp_after=if matches!(d.environment().outcome(),Some(Outcome::Death)){0}else{hp(after)};
                if job["aux_only"]==true{
                    let kind=match v.menu[native]{PlayCard{hand_idx,..}=>before.hand[hand_idx].kind.as_str(),_=>"Other"};
                    observation_tags.push(json!([kind,before.block,target.and_then(|i|before.enemies.get(i)).map(|e|e.hp),native]));
                }
                observations.push(observed(before,after.combat,hp_after,stable,target));
            }
            if job["audit_menu"]==true {
                let start=''')
    s=replace(s,"if valid && train {",'if (valid || (job["aux_pack"]==true && status=="SingleDecision")) && train {')
    s=replace(s,'row["task"] = json!(task);','row["observed"]=json!(observations);row["task"] = json!(task);')
    # Auxiliary-only public behavior. The selected action is executed once in a real episode.
    # These records are loaded exclusively by the supervised corpus builder.
    s=replace(s,"        let native=p.actions[idx][2] as usize;", """
        let idx=if job["mechanism_policy"]==true{
            assert!(job["aux_only"]==true);
            let b=v.combat.unwrap();
            let hand=|i:usize|match v.menu[p.actions[i][2] as usize]{PlayCard{hand_idx,..}=>Some(&b.hand[hand_idx]),_=>None};
            let dynamic:Vec<_>=(0..p.actions.len()).filter(|&i|hand(i).is_some_and(|c|matches!(c.kind.as_str(),"BodySlam"|"Stack"|"PerfectedStrike"))).collect();
            let shields:Vec<_>=(0..p.actions.len()).filter(|&i|hand(i).is_some_and(|c|c.block>0 && c.cost<b.energy)).collect();
            if !dynamic.is_empty() && !shields.is_empty() && b.block<20 && rng.gen::<bool>(){shields[rng.gen_range(0..shields.len())]}
            else if !dynamic.is_empty(){dynamic[rng.gen_range(0..dynamic.len())]}else{idx}
        }else{idx};
        let native=p.actions[idx][2] as usize;""")
    s=replace(s,'row["observed"]=json!(observations);','row["observed"]=json!(observations);row["observation_tags"]=json!(observation_tags);')
    s=replace(s,"        let native=p.actions[idx][2] as usize;", """
        let mut measured=false;
        let idx=if let Some(variant)=job["practice_build"].as_u64(){
            let b=v.combat.unwrap();
            let desired=if steps<(variant%3) as usize {
                if steps==0 && variant%2==0 {"Impervious"} else {"DefendIronclad"}
            }else{"BodySlam"};
            let plays=|kind:&str|->Vec<usize>{p.actions.iter().enumerate().filter_map(|(i,a)|
                match v.menu[a[2] as usize]{PlayCard{hand_idx,..} if b.hand[hand_idx].kind==kind=>Some(i),_=>None}).collect()};
            let mut options=plays(desired);
            if options.is_empty(){options=plays("BodySlam");}
            if options.is_empty(){idx}else{
                let chosen=options[rng.gen_range(0..options.len())];
                measured=matches!(v.menu[p.actions[chosen][2] as usize],PlayCard{hand_idx,..} if b.hand[hand_idx].kind=="BodySlam");chosen
            }
        }else{idx};
        let native=p.actions[idx][2] as usize;""")
    s=replace(s,'            frame = next;', '            frame = next; if measured || (job["practice_build"].is_u64() && steps>=4){break "MechanismObserved".into();}')
    s=replace(s,'if (valid || (job["aux_pack"]', 'if (valid || (job["aux_only"]==true && status=="MechanismObserved") || (job["aux_pack"]')
    p.write_text(s,encoding="utf8")
    infra=ROOT/"infra3a-tools"
    bindir=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),CARGO_TARGET_DIR=str(BUILD/"target"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bindir.parent.rglob("*gcc.exe"))))
    subprocess.run([bindir/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",engine/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":build()
