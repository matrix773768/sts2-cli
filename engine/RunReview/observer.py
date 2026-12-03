"""Build an isolated, read-only action observer against the REP-10A collector sources."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"RewardNight"))
from night_inputs import EXE, REPO, assets
sys.path.insert(0, str(HERE.parent/"DemandActor"))
from hp_observer import install

BUILD = assets.resolve("engine-builds/rep10a1-review-v1")
OBS = BUILD/"target/release/rep10a1_live.exe"


def build(terminal=False):
    engine = BUILD/"engine"
    shutil.copytree(EXE.parents[2]/"engine", engine, dirs_exist_ok=True)
    install(engine, BUILD)
    src = engine/"src/bin/collect.rs"
    code = src.read_text(encoding="utf8")
    def edit(anchor, addition):
        nonlocal code
        assert code.count(anchor)==1, anchor
        code=code.replace(anchor, addition)
    edit("        let native=p.actions[idx][2] as usize;", """        let native=p.actions[idx][2] as usize;
            let review=job["review"]=="all" || (job["review"]=="act1" && v.run.act==1);
            if review {
                let r=v.run;
                let deck:Vec<_>=r.deck.iter().map(|c|(&c.kind,c.level)).collect();
                let menu:Vec<_>=v.menu.iter().map(|m|format!("{m:?}")).collect();
                let mut item=json!({"i":steps,"act":r.act,"floor":r.floor,"phase":r.phase,
                    "hp":hp(v),"max":maxhp(v),"gold":r.gold,"deck":deck,"relics":r.relics,
                    "potions":r.potions,"slots":r.potion_slots,"route":r.route,"enc":encounter,
                    "native":native,"action":menu[native],"menu":menu});
                if !combat {
                    item["offers"]=json!({"rewards":r.rewards,"cards":r.card_reward,"bundles":r.card_reward_bundles,
                        "enchants":r.card_reward_enchants,"rest":r.rest_options,"event":r.event,"options":r.options,
                        "shop":r.shop,"boss_relics":r.boss_relics,"grant":v.offers.grant,"chest":v.offers.chest,
                        "relic":v.offers.relic,"swap":v.offers.swap,"map_moves":v.offers.map_moves,"deck_selected":r.deck_selected});
                    if !v.offers.map_moves.is_empty() {item["map"]=json!(v.map);}
                }
                if let Some(b)=v.combat {
                    item["run_inventory"]=json!({"gold":r.gold,"relics":r.relics,"potions":r.potions,"slots":r.potion_slots});
                    item["gold"]=json!(b.gold);item["relics"]=json!(b.relics);
                    item["potions"]=json!(b.potions);item["slots"]=json!(b.potion_slots);
                    item["board"]=json!({"round":b.round,"turn":b.turn,"energy":b.energy,"block":b.block,
                        "hand":b.hand.iter().map(|c|(&c.kind,c.level,c.cost)).collect::<Vec<_>>(),
                        "enemies":b.enemies,"intents":d.environment().diagnostic_ai(),"choice":b.choice,
                        "powers":b.powers,"potions":b.potions});
                }
                detailed.push(item);
            }""")
    edit("            let step_result=d.step(&frame,local);", """            if review {sts2_core::damage_trace::set_armed(true);}
            let step_result=d.step(&frame,local);
            if review {
                use sts2_core::damage_trace as tr;
                let hits=tr::take().into_iter().map(|x|json!([x.target_id,x.hp_before,x.hp_after,x.blocked,x.dealer,x.source])).collect::<Vec<_>>();
                assert_eq!(tr::dropped(),0);tr::set_armed(false);
                let item=detailed.last_mut().unwrap();item["writes"]=json!(hits);
                if let Ok(ref next)=step_result {
                    let v=next.view();
                    item["after"]=json!({"hp":hp(v),"max":maxhp(v),"gold":v.run.gold,"phase":v.run.phase,
                        "energy":v.combat.map(|b|b.energy),"block":v.combat.map(|b|b.block),
                        "round":v.combat.map(|b|b.round),"powers":v.combat.map(|b|&b.powers)});
                    if let Some(b)=v.combat {item["after"]["gold"]=json!(b.gold);}
                }
            }""")
    src.write_text(code,encoding="utf8")
    binary="rep10a1_terminal" if terminal else "rep10a1_live"
    mf=engine/"Cargo.toml"
    with mf.open("a",encoding="utf8") as f:
        f.write(f'\n[[bin]]\nname="{binary}"\npath="src/bin/rep4a1.rs"\nrequired-features=["rep3-probe"]\n')
    if terminal:
        # Keep the matched observer executable available while supplemental jobs run.
        edit('        if let Some(t)=spire_engine::capacity::model::timing_read()', '''        if job["terminal_public"]==true {row["terminal_public"]=json!(frame.view().run);}
        if let Some(t)=spire_engine::capacity::model::timing_read()''')
        src.write_text(code,encoding="utf8")
    infra=REPO.parent/"infra3a-tools"
    bins=next((infra/"build-rustup/toolchains").glob("*/bin"))
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_HOME=str(infra/"build-cargo"),
             CARGO_TARGET_DIR=str(BUILD/"target"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",infra/"local.toml","build","--offline","--release","--features","rep3-probe",
                    "--bin",binary,"--manifest-path",engine/"Cargo.toml"],env=env,check=True)


if __name__=="__main__":
    build("--terminal" in sys.argv)
