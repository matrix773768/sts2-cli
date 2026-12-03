"""Build an isolated, read-only observer on top of the REP-11A live engine."""

from pathlib import Path
import os, shutil, subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ASSETS = REPO.parent / "sts2-assets"
BUILD = ASSETS / "engine-builds/rep12a-v1"
ENGINE = BUILD / "engine"
CORE = BUILD / "simulation/crates/sts2-core"
EXE = BUILD / "target/release/rep12a.exe"


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def build():
    source = ASSETS / "engine-builds/rep11a-v1/live-engine"
    simulation = ASSETS / "engine-builds/rep10a1-review-v1/simulation"
    shutil.copytree(source, ENGINE, dirs_exist_ok=True)
    shutil.copytree(simulation, BUILD / "simulation", dirs_exist_ok=True)
    config = ENGINE / "Cargo.toml"
    config.write_text(
        config.read_text()
        .replace(simulation.as_posix(), (BUILD / "simulation").as_posix())
        .replace('name="rep11a_live4"', 'name="rep12a"')
    )
    loop = CORE / "src/combat_loop.rs"
    hook = "pub fn start_player_turn(state: &mut CombatState) -> StepResult {"
    loop.write_text(
        replace(
            loop.read_text(),
            hook,
            hook
            + """
    if !state.is_over && state.round > 1 {
        REP9B_PRE_DRAW.with(|slot| if let Some(tap)=slot.get(){tap(state,-12,false)});
    }
""",
        )
    )
    collect = ENGINE / "src/bin/collect.rs"
    s = collect.read_text()
    s = replace(
        s,
        "let mut tape = vec![];",
        "let mut tape = vec![]; let mut entry_step=0; let mut deck=vec![]; let mut decisions=vec![]; let mut c_rows=vec![]; let mut inventory=Value::Null;",
    )
    s = replace(
        s,
        "entry_hp=hp(v);",
        """entry_step=steps; deck=v.run.deck.iter().map(|c|ledger.card(c)).collect();
                inventory=json!([v.run.max_hp,v.run.gold,v.run.relics,v.run.potions]);
                entry_hp=hp(v);""".replace(
            "v.run.max_hp", "maxhp(v)"
        ),
    )
    s = replace(
        s,
        "let step_result=d.step(&frame,local);",
        """if combat {
                decisions.push(json!([steps,native,format!("{:?}",v.menu[native])]));
                sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(Some(observe_c)));
            }
            let step_result=d.step(&frame,local);
            BOUNDARIES.with(|buf|for board in buf.borrow_mut().drain(..){c_rows.push(json!([steps,board]));});""",
    )
    s = replace(
        s,
        '"entry":entry_hp,',
        """"entry_step":entry_step,"deck":deck,"before":inventory,"after":[maxhp(v),v.run.gold,v.run.relics,v.run.potions],
                    "actions":std::mem::take(&mut decisions),"cs":std::mem::take(&mut c_rows),"entry":entry_hp,""",
    )
    s = replace(s, '"rows":detailed,', '"rows":detailed,"settled":settled,"tape":tape,')
    s += """
fn observe_c(s:&sts2_core::CombatState, marker:i32,_:bool) {
    if marker == -12 { BOUNDARIES.with(|buf|buf.borrow_mut().push(json!(spire_engine::public::board(s)))); }
}
"""
    collect.write_text(s)
    infra = REPO.parent / "infra3a-tools"
    bins = next((infra / "build-rustup/toolchains").glob("*/bin"))
    env = dict(
        os.environ,
        PATH=str(bins) + os.pathsep + os.environ["PATH"],
        CARGO_HOME=str(infra / "build-cargo"),
        CARGO_TARGET_DIR=str(BUILD / "target"),
        CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))),
    )
    subprocess.run(
        [
            bins / "cargo.exe",
            "--config",
            infra / "local.toml",
            "build",
            "--offline",
            "--release",
            "--features",
            "rep3-probe",
            "--bin",
            "rep12a",
            "--manifest-path",
            config,
        ],
        env=env,
        check=True,
    )


if __name__ == "__main__":
    build()
