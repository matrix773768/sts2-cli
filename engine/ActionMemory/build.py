"""Build only the REP-6 worker, in an independent copy of the REP-5 simulator."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=ROOT/"rep6-work"
ENGINE=WORK/"engine"

def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError("unexpected frozen source: "+old[:80])
    return source.replace(old,new)

def build():
    if not ENGINE.exists():
        shutil.copytree(ROOT/"rep5-work/engine",ENGINE)
    collector=(ROOT/"rep5-work/engine/src/bin/collect.rs").read_text(encoding="utf8")
    collector=once(collector,'assert_eq!(frame.view().run.floor as i64, job["floor"].as_i64().unwrap());',
        'if let Some(floor)=job["floor"].as_i64(){assert_eq!(frame.view().run.floor as i64,floor);}')
    collector=once(collector,'let mut reward_sum = 0.;','let mut detailed=vec![]; let mut potions_used=0; let mut reward_sum = 0.;')
    collector=once(collector,'let task = job["task"]','spire_engine::capacity::model::timing_start(job["timing"]==true);\n        let task = job["task"]')
    collector=once(collector,'report.push(row);','if let Some(t)=spire_engine::capacity::model::timing_read(){row["native_ns"]=json!(t);}\n        report.push(row);')
    collector=once(collector,'        if job["hidden_test"]==true {','''        if job["fixture"]==true {
            let mut env=d.environment().clone();
            spire_engine::rep3_witness::rep6_five(&mut env);
            d=Driver::from_environment(env);
            frame=d.observe();
        }
        if job["hidden_test"]==true {''')
    collector=once(collector,'let native=p.actions[idx][2] as usize;', '''let idx=if let Some(force)=job["force"].get(steps).and_then(|x|x.as_i64()){
            p.actions.iter().position(|a|a[2] as i64==force).expect("specified physical alternative is unavailable")
        }else{idx};
        let native=p.actions[idx][2] as usize;''')
    collector=once(collector,'let native=p.actions[idx][2] as usize;', '''let native=p.actions[idx][2] as usize;
            if matches!(v.menu[native],DrinkPotion{..}) {potions_used+=1;}
            if job["detail"]==true {
                let menus:Vec<_>=p.actions.iter().map(|a|format!("{:?}",v.menu[a[2] as usize])).collect();
                detailed.push(json!({"board":v.combat,"floor":v.run.floor,"menu":menus,"physical":p.actions,
                    "logits":pred.logits,"prob":pred.prob,"value":pred.values,"future":pred.aux.iter().take(5*p.actions.len()).collect::<Vec<_>>(),
                    "chosen":idx,"native":native}));
            }''')
    collector=once(collector,'temp,job["audit_menu"]==true','temp,job["audit_menu"]==true || job["detail"]==true')
    collector=once(collector,'frame = next;', '''frame = next;
            if job["one_step"]==true {break "SingleDecision".into();}''')
    collector=once(collector,'row["task"] = json!(task);','''row["task"] = json!(task);
            row["potions_used"]=json!(potions_used); row["entry_hp"]=json!(start_hp);
            if !detailed.is_empty(){row["detail"]=json!(detailed);}
            if task=="C" && status=="Death"{row["final_hp"]=json!(0);}''')
    (ENGINE/"src/bin/collect.rs").write_text(collector,encoding="utf8")
    witness=Path("src/rep3_witness.rs")
    (ENGINE/witness).write_text((ROOT/"rep5-work/engine"/witness).read_text(encoding="utf8")+
        "\n"+(HERE/"five.rs").read_text(encoding="utf8"),encoding="utf8")
    model=(ROOT/"rep5-work/engine/src/capacity/model.rs").read_text(encoding="utf8")
    if (HERE/"memory.rs").exists():
        from native import integrate
        model=integrate(model)
        shutil.copyfile(HERE/"memory.rs",ENGINE/"src/capacity/action_memory.rs")
    (ENGINE/"src/capacity/model.rs").write_text(model,encoding="utf8")
    tools=ROOT/"infra3a-tools"
    bindir=next((tools/"build-rustup/toolchains").glob("*/bin"))
    linker=next((tools/"build-rustup/toolchains").rglob("*gcc.exe"))
    env=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(tools/"build-cargo"),
             CARGO_TARGET_DIR=str(WORK/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    subprocess.run([bindir/"cargo.exe","--config",str(tools/"local.toml"),"build","--offline","--release","--features","rep3-probe","--bin","rep4a1","--manifest-path",str(ENGINE/"Cargo.toml")],env=env,check=True)
if __name__=="__main__":build()
