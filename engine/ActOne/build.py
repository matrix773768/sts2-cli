"""Instrument a private source copy. The simulator and historical binaries are immutable."""
from pathlib import Path
import os, shutil, subprocess, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"RewardNight"))
from night_inputs import REPO, assets
BASE=assets.resolve("engine-builds/rep10a1-review-v1")
BUILD=assets.resolve("engine-builds/rep11a-v1")
EXE11=BUILD/"target/release/rep11a.exe"

def build():
    live="--live" in sys.argv
    screens="--screens" in sys.argv
    binary="rep11a_screens" if screens else ("rep11a_live4" if live else "rep11a")
    dst=BUILD/("screen-engine" if screens else ("live-engine" if live else "engine"))
    shutil.copytree(BASE/"engine",dst,dirs_exist_ok=True)
    envfile=dst/"src/environment.rs"
    s=envfile.read_text()
    insert=(HERE/"projection.rs").read_text()
    envfile.write_text(s.replace("impl Environment {","impl Environment {\n"+insert,1))
    src=dst/"src/bin/collect.rs"
    s=src.read_text()
    def replace(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    replace("    for job in jobs.as_array().unwrap() {",'''    for job in jobs.as_array().unwrap() {
        let mut pending:Vec<(Driver,usize,usize,Value)>=vec![];
        let mut first=true;
        while first || !pending.is_empty() {
        let fork=if first {None} else {pending.pop()};
        first=false;''')
    replace("let mut d = Driver::new(seed);","let mut d = fork.as_ref().map_or_else(||Driver::new(seed),|x|x.0.clone());")
    replace("let status = loop {","let mut ledger=Ledger::default(); let mut screen_table=vec![]; let mut screen_pairs=vec![]; let mut rooted=false; let mut picks=vec![]; let mut all_card_picks=vec![]; let mut inference_ns=0u64; let mut unsupported=0; let status = loop {")
    start=s.index("        let native=p.actions[idx][2] as usize;")
    end=s.index("            if matches!(v.menu[native]",start)
    s=s[:start]+(HERE/"menu.rs").read_text()+s[end:]
    start=s.index("            if review {sts2_core")
    end=s.index("            assert!(EXPECT_C",start)
    s=s[:start]+'''            let before=if !combat && job["screens"]==true {Some(screen_id(&mut screen_table,v))}else{None};
            let step_result=d.step(&frame,local);
            if let Ok(ref next)=step_result {
                if let Some(pre)=before {screen_pairs.push(json!([steps,native,pre,screen_id(&mut screen_table,next.view())]));}
                if record {
                    let post=ledger.state(next.view(),d.environment().visible_boss());
                    detailed.last_mut().unwrap()["post"]=post;
                }
                if let Some(ref alternatives)=projections {
                    if let Some(add)=alternatives.get(native).filter(|_|matches!(v.menu[native],PickCardReward{..})) {
                        let actual=&next.view().run.deck;
                        let mut expected=v.run.deck.clone(); expected.extend(add.0.clone());
                        assert_eq!(&expected,actual,"projected permanent deck");
                        assert_eq!(next.view().run.gold,v.run.gold+add.1,"projected gold");
                    }
                }
            }
'''+s[end:]
    replace("            if job[\"one_step\"]",'''            if won_stage==1 {break "Boss1Clear".into();}
            if job["one_step"]''')
    start=s.index("        assert!(\n            !matches!(status")
    end=s.index("    file.flush()",start)
    s=s[:start]+'''        report.push(json!({"world":seed,"status":status,"boss":d.environment().visible_boss(),
            "reached":bosses.contains(&1),"steps":steps,"hash":fingerprint,"rows":detailed,
            "cards":ledger.cards,"maps":ledger.maps,"picks":picks,"inference_ns":inference_ns,
            "screen_table":screen_table,"screen_pairs":screen_pairs,"unsupported":unsupported,"all_card_picks":all_card_picks,"end":ledger.end(frame.view()),
            "terminal_inventory":if job["extended"]==true {json!({"deck":frame.view().run.deck.iter().map(|c|(&c.kind,c.level)).collect::<Vec<_>>(),"relics":frame.view().run.relics,"potions":frame.view().run.potions})}else{Value::Null},"fork":fork.as_ref().map(|x|(&x.1,&x.2,&x.3))}));
        }
    }
'''+s[end:]
    s=s.replace('save(&work.join("episodes.json"), &json!(report))','fs::write(work.join("episodes.json"),serde_json::to_vec(&report).unwrap()).unwrap()')
    src.write_text(s+'\n'+(HERE/"ledger.rs").read_text()+'\n'+(HERE/"screen.rs").read_text())
    with (dst/"Cargo.toml").open("a") as f:f.write(f'\n[[bin]]\nname="{binary}"\npath="src/bin/rep4a1.rs"\nrequired-features=["rep3-probe"]\n')
    infra=REPO.parent/"infra3a-tools"
    bins=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),CARGO_TARGET_DIR=str(BUILD/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe","--bin",binary,"--manifest-path",dst/"Cargo.toml"],env=env,check=True)
if __name__=="__main__":build()
