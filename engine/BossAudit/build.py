"""Build a diagnostic observer in its own asset directory."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
import research_assets as assets

DEST = assets.resolve("engine-builds/rep9a")

def build(phases=False):
    destination = assets.resolve("engine-builds/rep9a-phases") if phases else DEST
    engine = destination / "engine"
    def edit(file, anchor, replacement):
        path = engine / "src" / file
        code = path.read_text(encoding="utf8")
        assert code.count(anchor) == 1, anchor
        path.write_text(code.replace(anchor, replacement), encoding="utf8")
    shutil.copytree(assets.resolve("engine-builds/rep7b1-final-ledger-v1/engine"), engine, dirs_exist_ok=True)
    edit("setup.rs", "    rm\n}", """    let mut callbacks = sts2_content::run_callbacks::ironclad_content_callbacks();
    callbacks.build_combat_for_room = Some(diagnostic_builder);
    rm.with_content_callbacks(callbacks)
}

use sts2_core::runstate::{RunState, RoomType};
thread_local! { static FLOOR: std::cell::Cell<i32> = const { std::cell::Cell::new(0) }; }
pub fn hp_floor(percent: i32) -> i32 { FLOOR.with(|v|v.replace(percent)) }
fn diagnostic_builder(rs: &mut RunState, act: u8, room: RoomType) -> Option<sts2_core::CombatState> {
    let pct = hp_floor(0);
    if pct > 0 {
        assert_eq!(room, RoomType::Boss);
        rs.current_hp = rs.current_hp.max((rs.max_hp * pct + 99) / 100);
    }
    sts2_content::run_callbacks::ironclad_content_callbacks().build_combat_for_room.unwrap()(rs,act,room)
}""")
    edit("environment.rs", "    pub fn boss_progress", """
    pub fn diagnostic_hp_floor(pct:i32)->i32 {crate::setup::hp_floor(pct)}
    pub fn diagnostic_enemies(&self)->Vec<(String,i32,i32)> {
        self.rm.combat.as_ref().unwrap().creatures.iter().filter_map(|c|
            c.species.map(|k|(format!("{k:?}"),c.current_hp.max(0),c.max_hp))).collect()
    }
    pub fn boss_progress""")
    p = "bin/collect.rs"
    edit(p, "for physical in prefix {", """for (pos,physical) in prefix.iter().enumerate() {
                if pos+1==prefix.len() {
                    assert_eq!(spire_engine::environment::Environment::diagnostic_hp_floor(job["pct"].as_i64().unwrap_or(0) as i32),0);
                }""")
    edit(p, 'if let Some(floor)=job', 'assert_eq!(spire_engine::environment::Environment::diagnostic_hp_floor(0),0,"HP hook missed");\n            if let Some(floor)=job')
    edit(p, 'if job["audit_root"] == true {', '''let v=frame.view();
        let c=v.combat.unwrap();
        let mut deck=v.run.deck.clone(); deck.sort();
        let resources=json!({"hp":c.hp,"run_hp":v.run.hp,"max":c.max_hp,"deck":deck.len(),
            "up":deck.iter().filter(|k|k.level>0).count(),"relics":v.run.relics.len(),"potions":c.potions.len(),
            "card_names":deck.iter().map(|k|(&k.kind,k.level)).collect::<Vec<_>>(),
            "build":format!("{:016x}",serde_json::to_vec(&(&deck,&v.run.relics,&v.run.potions,&v.run.potion_slots)).unwrap().iter()
                .fold(14695981039346656037u64,|h,b|(h^(*b as u64)).wrapping_mul(1099511628211)))});
        if job["inventory"]==true {report.push(resources);continue;}
        let mut rounds=0; let mut mapped=(0,0,0);
        let mut trace=vec![];
        if job["audit_root"] == true {''')
    edit(p,'let combat = v.combat.is_some();','''if let Some(b)=v.combat {
                if b.round>rounds || trace.is_empty(){
                    rounds=b.round;
                    trace.push(json!([b.round,d.environment().diagnostic_enemies()]));
                }
            }
            let combat = v.combat.is_some();''')
    edit(p, 'if ended {\n                let (enc,room,b)', '''if ended && death {
                mapped=d.environment().boss_progress(encounter.unwrap().0);
                trace.push(json!([mapped.2,d.environment().diagnostic_enemies()]));
            }
            if ended {
                let (enc,room,b)''')
    edit(p,'row["settled"]=json!(settled);','''row["settled"]=json!(settled);
            row["resources"]=resources;row["round"]=json!(rounds);row["mapped"]=json!(mapped);row["trace"]=json!(trace);''')
    if phases:
        edit("environment.rs","    pub fn diagnostic_enemies",'''    pub fn diagnostic_ai(&self)->Vec<(String,i32,String)> {
        self.rm.combat.as_ref().unwrap().creatures.iter().filter_map(|c| {
            let k=c.species?;let ai=c.ai.as_ref()?;
            Some((format!("{k:?}"),ai.counter(),ai.current_move_opt().map(|m|m.id).unwrap_or("").to_string()))
        }).collect()
    }
    pub fn diagnostic_enemies''')
        edit("bin/collect.rs","let mut trace=vec![];","let mut trace=vec![];let mut turns=vec![];let mut last_turn=0;")
        edit("bin/collect.rs","if b.round>rounds",'''if b.turn>last_turn || turns.is_empty(){
                    turns.push(json!([b.turn,b.hp,b.block,b.powers,d.environment().diagnostic_ai()]));
                    last_turn=b.turn;
                }
                if b.round>rounds''')
        edit("bin/collect.rs",'row["round"]=json!(rounds);','row["round"]=json!(rounds);row["turns"]=json!(turns);')
    infra = REPO.parent / "infra3a-tools"
    binary = next((infra/"build-rustup/toolchains").glob("*/bin"))
    env = dict(os.environ, PATH=str(binary)+os.pathsep+os.environ["PATH"], CARGO_HOME=str(infra/"build-cargo"),
               CARGO_TARGET_DIR=str(destination/"target"), CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(binary.parent.rglob("*gcc.exe"))))
    subprocess.run([binary/"cargo.exe","--config",infra/"local.toml","build","--offline","--release",
                    "--features","rep3-probe","--bin","rep4a1","--manifest-path",engine/"Cargo.toml"],env=env,check=True)

if __name__=="__main__":
    build()
