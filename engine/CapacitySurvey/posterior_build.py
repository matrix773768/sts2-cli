"""Restricted A0 diagnostic bridge to the existing PublicRoot::sample implementation."""
import subprocess,shutil
from survey import *
SUP=assets.resolve("engine-builds/"+NAME+"-posterior")
POST_EXE=SUP/"target/release/rep4a1.exe"
def main():
    engine=SUP/"engine";sim=SUP/"simulation"
    shutil.copytree(BUILD/"engine",engine,dirs_exist_ok=True)
    shutil.copytree(BUILD/"simulation",sim,dirs_exist_ok=True)
    manifest=engine/"Cargo.toml"
    s=manifest.read_text();assert BUILD.as_posix() in s
    manifest.write_text(s.replace(BUILD.as_posix(),SUP.as_posix()))
    replace(engine/"src/setup.rs","CharacterId::Ironclad, 10,",
            'CharacterId::Ironclad, if std::env::var_os("REP9D1_MAIN_PROBE").is_some(){10}else{0},')
    replace(engine/"src/setup.rs",'.with_neow_start();',
            '; if std::env::var_os("REP9D1_PLAIN_OPENING").is_none(){rm=rm.with_neow_start();}')
    replace(engine/"src/belief.rs","impl Sample {","""impl Sample {
    pub fn survey_into_state(self)->CombatState{self.state}
""")
    simsrc=sim/"crates/sts2-core/src/combat_loop.rs"
    replace(simsrc,"pub fn engine_resume_draw(state:",'''thread_local! {
    pub static SURVEY_SAMPLE:std::cell::RefCell<Option<CombatState>>=const{std::cell::RefCell::new(None)};
}
pub fn engine_resume_draw(state:''')
    replace(simsrc,'    let _moved = state.draw_into_hand(draw_count);','''    SURVEY_SAMPLE.with(|cell|if let Some(s)=cell.borrow_mut().take(){*state=s;});
    let _moved = state.draw_into_hand(draw_count);''')
    src=engine/"src/bin/collect.rs"
    replace(src,'        let mut callback_lock=None;', '        let mut callback_lock=None; let mut public_map=Value::Null;')
    replace(src,'            if witness && survey {detailed.last_mut().unwrap()["run_public"]=json!(v.run);}',
        '''            if witness && survey {
                if steps==0{public_map=json!(v.map);}
                let step=detailed.last_mut().unwrap();
                step["run_public"]=json!(v.run);step["history"]=json!(v.history);
            }''')
    replace(src,'        if survey {row["measured"]','        row["public_map"]=public_map;\n        if survey {row["measured"]')
    replace(src,"            if let Some(b)=v.combat {\n                if b.turn>last_turn",'''            if harvest && v.run.act>1 {break "Act1PanelComplete".into();}
            if let Some(b)=v.combat {
                if b.turn>last_turn''')
    token='        if job["inventory"]==true'
    replace(src,token,'''        if job["posterior_probe"]==true || job["game_sample"].is_u64(){
            use sts2_core::Action;
            let posterior=d.environment().public_root().and_then(|root|{
                let end=root.legal().iter().position(|a|*a==Action::EndTurn).ok_or("no EndTurn")?;
                let mut edge=root.expand(end);
                if edge.unresolved!=0. || edge.children.len()!=1{return Err("non-deterministic public prefix");}
                let (mass,c)=edge.children.pop().unwrap();
                if mass!=1. || c.boundary().is_none(){return Err("no single C");}
                Ok(c)
            });
            if job["posterior_probe"]==true {
                report.push(json!({"seed":seed,"rng":job["rng"],"eligible":posterior.is_ok(),"reason":posterior.err()}));
                continue;
            }
            let c=posterior.expect("uncertified public prior");
            let ctl=c.boundary().unwrap();
            let expected=&job["restore_c"]["state"];
            assert_eq!(json!(c.observe()),expected["board"]);
            assert_eq!(json!([ctl.draw_count,ctl.side_turn_start_already_fired]),json!([expected["draw"],expected["side_fired"]]));
            assert!(job["script"].as_array().unwrap().len()==1 && begin==1 && start_at_c);
            let sample=c.sample(job["game_sample"].as_u64().unwrap());
            assert_eq!(sample.observe(),c.observe());
            sts2_core::combat_loop::SURVEY_SAMPLE.with(|cell|{
                assert!(cell.borrow().is_none());*cell.borrow_mut()=Some(sample.survey_into_state());
            });
        }
'''+token)
    # Installation happens only after a successful matched callback, immediately before the draw.
    token='        if survey {row["measured"]'
    replace(src,token,'''        if job["game_sample"].is_u64(){assert!(sts2_core::combat_loop::SURVEY_SAMPLE.with(|b|b.borrow().is_none()));}
'''+token)
    infra=REPO.parent/"infra3a-tools";bins=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),CARGO_TARGET_DIR=str(SUP/"target"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",manifest],env=env,check=True)
if __name__=="__main__":main()
