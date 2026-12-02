"""Build outside all historical work trees. The draw tap receives an immutable live state."""
import os
import shutil
import subprocess
from common import BUILD, HERE, REPO, assets

def edit(path,anchor,new):
    text=path.read_text(encoding="utf8")
    assert text.count(anchor)==1,(path,anchor)
    path.write_text(text.replace(anchor,new),encoding="utf8")

def main():
    fw=REPO.parent/"fw5-build"
    mirror=BUILD/"simulation"
    shutil.copytree(fw/"crates",mirror/"crates",dirs_exist_ok=True)
    (mirror/"Cargo.toml").write_text((fw/"Cargo.toml").read_text(encoding="utf8").replace(', "spire-engine"',''),encoding="utf8")
    engine=BUILD/"engine"
    shutil.copytree(assets.resolve("engine-builds/rep9a-phases/engine"),engine,dirs_exist_ok=True)
    manifest=engine/"Cargo.toml"
    manifest.write_text(manifest.read_text(encoding="utf8").replace(fw.as_posix(),mirror.as_posix()),encoding="utf8")
    core=mirror/"crates/sts2-core/src/combat_loop.rs"
    edit(core,"pub fn engine_resume_draw(",'''thread_local! {
    pub static REP9B_PRE_DRAW: std::cell::Cell<Option<fn(&CombatState,i32,bool)>> = const { std::cell::Cell::new(None) };
}
pub fn engine_resume_draw(''')
    edit(core,"    let _moved = state.draw_into_hand(draw_count);",'''    REP9B_PRE_DRAW.with(|tap|{
        if let Some(observe)=tap.get(){observe(state,draw_count,side_fired);}
    });
    let _moved = state.draw_into_hand(draw_count);''')
    manager=mirror/"crates/sts2-core/src/run_manager.rs"
    anchor="    fn exit_combat_and_transition(&mut self) -> ActionResult {"
    edit(manager,anchor,anchor+"""
        crate::combat_loop::REP9B_PRE_DRAW.with(|tap|{
            if let (Some(observe),Some(state))=(tap.get(),self.combat.as_ref()){observe(state,-1,false);}
        });
""")
    src=engine/"src"
    shutil.copyfile(HERE/"reward.rs",src/"boss_reward.rs")
    lib=src/"lib.rs"
    lib.write_text(lib.read_text(encoding="utf8")+"\npub mod boss_reward;\n",encoding="utf8")
    public=src/"public.rs"
    edit(public,"pub(crate) fn board(","pub fn board(")
    setup=src/"setup.rs"
    edit(setup,"    if pct > 0 {",'''    if pct == -1 && matches!(room, RoomType::Elite|RoomType::Boss) {
        ASSISTS.with(|log|log.borrow_mut().push((act,format!("{room:?}"),rs.current_hp,rs.max_hp)));
        rs.current_hp=rs.max_hp;
    } else if pct > 0 {''')
    edit(setup,"fn diagnostic_builder(","""thread_local! {pub static ASSISTS: std::cell::RefCell<Vec<(u8,String,i32,i32)>> = const { std::cell::RefCell::new(Vec::new()) };}
fn diagnostic_builder(""")
    edit(src/"environment.rs","    pub fn diagnostic_hp_floor",'''    pub fn take_assists()->Vec<(u8,String,i32,i32)> {crate::setup::ASSISTS.with(|log|std::mem::take(&mut *log.borrow_mut()))}
    pub fn diagnostic_hp_floor''')
    p=src/"bin/collect.rs"
    edit(p,"pub fn run(a:",'''thread_local! {static BOUNDARIES: std::cell::RefCell<Vec<Value>> = const { std::cell::RefCell::new(Vec::new()) };}
thread_local! {static EXPECT_C: std::cell::RefCell<Option<(usize,Value)>> = const { std::cell::RefCell::new(None) };}
fn boundary(s:&sts2_core::CombatState,draw:i32,side_fired:bool) {
    let ids:Vec<_>=s.enemy_uids.iter().map(|i|i.0.get()).collect();
    let projected=json!({"board":spire_engine::public::board(s),"ids":ids,"draw":draw,"side_fired":side_fired});
    if draw>=0 {EXPECT_C.with(|slot|{
        let mut pending=slot.borrow_mut();
        if let Some((skip,expected))=pending.as_mut(){
            if *skip>0 {*skip-=1;} else {assert_eq!(&projected,expected,"C replay mismatch before draw");pending.take();}
        }
    });}
    BOUNDARIES.with(|v|v.borrow_mut().push(projected));
}
pub fn run(a:''')
    edit(p,'        let harvest = job["record_roots"] == true;', '''        use spire_engine::environment::Environment;
        let mut interventions=vec![];
        let assisted=job["assist"]==true;
        let mut boundaries=vec![];
        let witness=job["witness"]==true; let mut script_hits=0; let mut script_active=true;
        let fixed=match job["reward_version"].as_str(){
            None|Some("rep7b-v1")=>false,Some("rep9b-linear-v1")=>true,_=>panic!("unknown reward version")
        };
        let harvest = job["record_roots"] == true;''')
    edit(p,'(train && task == "A" && job.get("prefix").is_none())','(job["eval"] == true && task == "A" && job.get("prefix").is_none())')
    edit(p,'                let native = physical.as_u64()', '''                if assisted && pos+1<prefix.len(){Environment::diagnostic_hp_floor(-1);}
                let native = physical.as_u64()''')
    edit(p,'frame = d.step(&frame, local).expect("natural prefix replay");','''frame = d.step(&frame, local).expect("natural prefix replay");
                if assisted {
                    for e in Environment::take_assists(){interventions.push(json!([pos,e]));}
                    if pos+1<prefix.len(){Environment::diagnostic_hp_floor(0);}
                }''')
    edit(p,'let c=v.combat.unwrap();\n        let mut deck=', 'let resources=if let Some(c)=v.combat {\n        let mut deck=')
    edit(p,'let resources=json!({"hp":c.hp', 'json!({"hp":c.hp')
    edit(p,'wrapping_mul(1099511628211)))});','wrapping_mul(1099511628211)))})}else{Value::Null};')
    edit(p,'let mut trace=vec![];', '''let initial_bar=if practice && job["enc"]=="TEST_SUBJECT_BOSS" {
            d.environment().diagnostic_enemies().iter().find(|x|x.0=="TestSubject").unwrap().2
        }else{0};
        let mut trace=vec![];''')
    edit(p,'        let native=p.actions[idx][2] as usize;', '''        let need_key=witness || job["script"].is_array();
        let key=if need_key {
            let full_menu:Vec<_>=v.menu.iter().map(|m|format!("{m:?}")).collect();
            let bytes=serde_json::to_vec(&(v.combat,&v.run.deck,&full_menu)).unwrap();
            format!("{:016x}",bytes.iter().fold(14695981039346656037u64,|h,b|(h^*b as u64).wrapping_mul(1099511628211)))
        }else{String::new()};
        let idx=if let Some(entry)=job["script"].get(steps).filter(|_|script_active) {
            let requested=entry[1].as_u64().unwrap() as usize;
            if entry[0]==key {
                if let Some(slot)=p.actions.iter().position(|a|a[2] as usize==requested){script_hits+=1; slot}
                else{script_active=false;idx}
            }else{script_active=false;idx}
        }else{idx};
        let native=p.actions[idx][2] as usize;''')
    edit(p,'let next = match d.step(&frame, local) {','''if harvest && assisted {Environment::diagnostic_hp_floor(-1);}
            if witness {
                let menu:Vec<_>=p.actions.iter().map(|a|format!("{:?}",v.menu[a[2] as usize])).collect();
                detailed.push(json!({"board":v.combat,"menu":menu,"physical":p.actions,"chosen_slot":idx,"native":native,
                    "key":key,"enemy_ids":d.environment().roster_identity(),"logits":pred.logits,"prob":pred.prob,
                    "full_menu":v.menu.iter().map(|m|format!("{m:?}")).collect::<Vec<_>>(),
                    "action":format!("{:?}",v.menu[native])}));
                sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(Some(boundary)));
            }
            if job["restore_c"]["step"].as_u64()==Some(steps as u64){
                assert!(witness && script_hits==steps+1 && script_active);
                EXPECT_C.with(|slot|*slot.borrow_mut()=Some((job["restore_c"]["ordinal"].as_u64().unwrap() as usize,job["restore_c"]["state"].clone())));
            }
            let step_result=d.step(&frame,local);
            assert!(EXPECT_C.with(|slot|slot.borrow().is_none()),"requested C boundary missing");
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(None));
            if witness {
                BOUNDARIES.with(|buf|for c in buf.borrow_mut().drain(..){boundaries.push(json!([steps,c]));});
            }
            if harvest && assisted {
                Environment::diagnostic_hp_floor(0);
                for e in Environment::take_assists(){interventions.push(json!([steps,e]));}
            }
            let next = match step_result {''')
    edit(p,'                    (if fight_won {1.}', '''                    let progress=if fixed && stage>0 && death {
                        spire_engine::boss_reward::progress(d.environment(),encounter.unwrap().0,initial_bar,progress)
                    }else{progress};
                    (if fight_won {1.}''')
    edit(p,'row["resources"]=resources;', '''row["interventions"]=json!(interventions);
            row["boundaries"]=json!(boundaries);row["script_hits"]=json!(script_hits);
            row["reward_version"]=json!(if fixed{"rep9b-linear-v1"}else{"rep7b-v1"});
            row["resources"]=resources;''')
    infra=REPO.parent/"infra3a-tools"
    binpath=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(binpath)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),
             CARGO_TARGET_DIR=str(BUILD/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(binpath.parent.rglob("*gcc.exe"))))
    subprocess.run([binpath/"cargo.exe","--config",infra/"local.toml","build","--offline","--release",
                    "--features","rep3-probe","--bin","rep4a1","--manifest-path",manifest],env=env,check=True)
if __name__=="__main__":main()
