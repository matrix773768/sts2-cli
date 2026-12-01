"""Build only in the external REP-8A tree from REP-7B's generated native source."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"TacticalLearning"))
from contract import BUILD,ROOT,assets
DEST=assets.resolve("engine-builds/rep8a-v1")
EXE=DEST/"target/release/rep4a1.exe"

def replace(code,before,after):
    assert code.count(before)==1,before
    return code.replace(before,after)

def build(test=False):
    src=BUILD/"engine"
    dst=DEST/"engine"
    shutil.copytree(src,dst,dirs_exist_ok=True)
    lib=dst/"src/lib.rs"
    lib.write_text(lib.read_text(encoding="utf8")+"\npub mod rolling_position;\n",encoding="utf8")
    certified=(HERE.parent/"TacticalLabels/search.rs").read_text(encoding="utf8")
    guard=certified[:certified.index("fn signature(")]
    # InfernalBlade's conditional generated-attack pool is exposed by the upstream
    # engine_chance hook. Apply the existing card/relic/power/affliction guard.
    guard=replace(guard,'| "SwordBoomerang"','| "SwordBoomerang" | "InfernalBlade"')
    belief=dst/"src/belief.rs"
    with belief.open("a",encoding="utf8") as out:
        out.write("\npub fn rolling_sample(s:&CombatState, seed:u64)->CombatState { PublicRoot::new(s.clone(),None).sample(seed).state }\n")
    with belief.open("a",encoding="utf8") as out:
        out.write("\n#[cfg(test)] pub(crate) fn rolling_fixture(hand:&[(CardId,bool)],bag:&[(CardId,bool)],discard:&[(CardId,bool)])->CombatState { PublicRoot::laboratory(hand,bag,discard).unwrap().state }\n")
    (dst/"src/rolling_position.rs").write_text(guard+(HERE/"position.rs").read_text(encoding="utf8"),encoding="utf8")
    shutil.copyfile(HERE/"search.rs",dst/"src/bin/rolling.rs")
    path=dst/"src/bin/collect.rs"
    code=path.read_text(encoding="utf8")
    reward='(if fight_won {1.} else {-1.})+(final_hp-start_hp) as f32/start_max as f32+\n                    if stage==0 {0.}else if fight_won {0.5}else{0.5*progress}'
    code=replace(code,reward,'c_return(fight_won, final_hp, start_hp, start_max, stage, progress)')
    code+='\nfn c_return(fight_won:bool,final_hp:i32,start_hp:i32,start_max:i32,stage:u8,progress:f32)->f32 {\n'+reward+'\n}\n'
    code='#[path="rolling.rs"] mod rolling;\n'+code
    code=replace(code,'        let start_hp=hp(frame.view());','''        if let Some(walk)=job["fixture_walk"].as_array(){
            for idx in walk {
                let i=idx.as_u64().unwrap() as usize;
                assert_eq!(frame.native_index(i),Some(i));
                frame=d.step(&frame,i).expect("historical fixture replay");
            }
        }
        let mut planner=rolling::Rolling::default();
        let start_hp=hp(frame.view());''')
    code=replace(code,'        let status = loop {','''        let fight_clock=std::time::Instant::now();
        let mut decision_ns=0u64;
        let status = loop {
            let decision_clock=std::time::Instant::now();''')
    code=replace(code,'        let native=p.actions[idx][2] as usize;','''        let idx=if job["arm"].is_string(){
            assert!(practice && !train && job["eval"]==true && compact && job["prune"]==true);
            rolling::choose(&mut planner,&d,&frame,&p,&pred.logits,pred.values[1],a,f,r,net,start_hp,start_max,job)
        }else{idx};
        if job["probe_step"].as_u64()==Some(steps as u64) {break "ProbeComplete".into();}
        let native=p.actions[idx][2] as usize;''')
    code=replace(code,'            reward_sum += reward;', '''            if job["arm"].is_string(){
                planner.check_real(v,fight_end,reward);
                let ns=decision_clock.elapsed().as_nanos() as u64;
                decision_ns+=ns;
                let row=planner.turns.last_mut().unwrap();
                row["ns"]=json!(ns);
            }
            reward_sum += reward;''')
    code=replace(code,'        if job.get("task").is_some() {\n            row', '''        row["decision_ns"]=json!(decision_ns);
        row["fight_ns"]=json!(fight_clock.elapsed().as_nanos() as u64);
        row["decisions"]=json!(planner.turns);
        if job.get("task").is_some() {
            row''')
    path.write_text(code,encoding="utf8")
    infra=ROOT/"infra3a-tools"
    binary=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(binary)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),
             CARGO_TARGET_DIR=str(DEST/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(binary.parent.rglob("*gcc.exe"))))
    subprocess.run([binary/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe",
                    "--bin","rep4a1","--manifest-path",dst/"Cargo.toml"],env=env,check=True)

    if test:
        for target in (["--lib"],["--bin","rep4a1"]):
            subprocess.run([binary/"cargo.exe","--config",infra/"local.toml","test","--offline","--release",
                            "--features","rep3-probe",*target,"--manifest-path",dst/"Cargo.toml","rolling"],
                           env=env,check=True)

if __name__=="__main__":build("--test" in sys.argv)
