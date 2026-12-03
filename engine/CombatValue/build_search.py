"""Build the search validator from the instrumented collector in a separate directory."""

from build import *


def main(strict=False):
    dest = ASSETS / (
        "engine-builds/rep12a-search2-v1" if strict else "engine-builds/rep12a-search-v1"
    )
    for folder in ("engine", "simulation"):
        shutil.copytree(BUILD / folder, dest / folder, dirs_exist_ok=True)
    engine = dest / "engine"
    core = dest / "simulation/crates/sts2-core/src"
    path = engine / "Cargo.toml"
    path.write_text(
        path.read_text()
        .replace((BUILD / "simulation").as_posix(), (dest / "simulation").as_posix())
        .replace('name="rep12a"', 'name="rep12a_search"')
    )
    path = core / "lib.rs"
    guard = """
thread_local! {pub static REP12_SPECULATIVE:std::cell::Cell<bool>=const {std::cell::Cell::new(false)};}
pub fn rep12_random_barrier(){
    if REP12_SPECULATIVE.with(|s|s.get()){std::panic::resume_unwind(Box::new("rep12-chance"));}
}
"""
    s = path.read_text() + guard
    sig = "fn draw_into_hand_with_flag(&mut self, n: i32, from_hand_draw: bool) -> usize {"
    path.write_text(replace(s, sig, sig + " if n>0 { rep12_random_barrier(); }"))
    path = core / "dotnet_rng.rs"
    s = path.read_text()
    for sig in (
        "pub fn next_u64(&mut self) -> u64 {",
        "pub fn internal_sample(&mut self) -> i32 {",
    ):
        s = replace(s, sig, sig + " crate::rep12_random_barrier();")
    path.write_text(s)
    if strict:
        path = core / "cards.rs"
        s = path.read_text()
        sig = "pub(crate) fn pop_next_card(player: &mut PlayerCombatState, rng: &mut CombatRng) -> CardUid {"
        path.write_text(replace(s, sig, sig + " crate::rep12_random_barrier();"))
    path = engine / "src/environment.rs"
    s = path.read_text()
    path.write_text(
        s.replace(
            "impl Environment {",
            """impl Environment {
    pub fn search_copy(&self,seed:u64)->Self{
        let mut copy=self.clone();
        let s=copy.rm.combat.as_mut().unwrap();
        s.run_rng=sts2_core::run_rng_set::RunRngSet::new_for(s.game_version,0);
        sts2_core::blindfold::blindfold_root(s,seed);
        copy
    }
""",
            1,
        )
    )
    if strict:
        path.write_text(
            replace(
                path.read_text(),
                "blindfold_root(s,seed);",
                "blindfold_root(s,seed); s.player.deferred_draw_order=true;",
            )
        )
    path = engine / "src/bin/collect.rs"
    s = path.read_text()
    s = replace(
        s,
        "let mut tape = vec![];",
        "let mut queued=std::collections::VecDeque::new();let mut menu_log=vec![];let mut expected=Value::Null;let mut tape = vec![];",
    )
    s = replace(
        s,
        "let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap();",
        """if job["search"]==true && combat && queued.is_empty() {
                let root=v.combat.unwrap();
                if root.potions.is_empty() && root.choice.is_none() && root.hand.len()>0 {
                    let ranked=ranked_actions(&p,&pred.logits);
                    let t=Instant::now();
                    let choices=plan(&d,a,f,r,net,&ranked,job["salt"].as_u64().unwrap_or(129));
                    let mut log=json!({"step":steps,"count":choices.len(),"counters":SEARCH_COST.with(|c|*c.borrow()),"generation_ns":t.elapsed().as_nanos() as u64});
                    if choices.len()>=2 {
                        let payload=json!({"c_menu":choices,"deck":v.run.deck});
                        println!("{}",payload);std::io::stdout().flush().unwrap();
                        let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();
                        let chosen:usize=line.trim().parse().unwrap();
                        queued=choices[chosen]["actions"].as_array().unwrap().iter().map(|x|x.as_u64().unwrap() as usize).collect();
                        expected=choices[chosen]["end"].clone();
                        log["chosen"]=json!(chosen); log["options"]=json!(choices);
                    }
                    menu_log.push(log);
                }
            }
            if let Some(next)=queued.pop_front(){native=next;}
            let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap();""",
    )
    s = replace(
        s,
        "let fight_end=practice && ended;",
        """if !expected.is_null() && queued.is_empty(){
                if expected["terminal"]==true {
                    assert!(ended);assert_eq!(expected,json!({"hp":if death{0}else{hp(v)},"terminal":true}));
                }else{
                    let last=if ended {settled.last().and_then(|f|f["cs"].as_array()).and_then(|cs|cs.last())}else{c_rows.last()};
                    assert_eq!(&expected,&last.filter(|v|v[0]==steps-1).expect("planned C missing")[1]);
                }
                expected=Value::Null;
            }
            let fight_end=practice && ended;""".replace(
            '&c_rows.last().expect("planned C missing")[1]',
            '&c_rows.last().filter(|v|v[0]==steps-1).expect("planned C missing")[1]',
        ),
    )
    s = replace(s, '"rows":detailed,', '"rows":detailed,"search_log":menu_log,')
    path.write_text(
        s
        + "\nconst STRICT_BELIEF:bool="
        + str(strict).lower()
        + ";\n"
        + (HERE / "search.rs").read_text()
    )
    compile_engine(dest)


def compile_engine(dest, binary="rep12a_search"):
    engine = dest / "engine"
    infra = REPO.parent / "infra3a-tools"
    bins = next((infra / "build-rustup/toolchains").glob("*/bin"))
    env = dict(
        os.environ,
        PATH=str(bins) + os.pathsep + os.environ["PATH"],
        CARGO_HOME=str(infra / "build-cargo"),
        CARGO_TARGET_DIR=str(dest / "target"),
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
            binary,
            "--manifest-path",
            engine / "Cargo.toml",
        ],
        env=env,
        check=True,
    )


if __name__ == "__main__":
    import sys

    if "--relink" in sys.argv:
        dest = ASSETS / "engine-builds/rep12a-search-v1"
        path = dest / "engine/src/bin/collect.rs"
        head = path.read_text().split("fn ranked_actions(")[0]
        if '"counters":SEARCH_COST' not in head:
            head = head.replace(
                '"generation_ns":t.elapsed()',
                '"counters":SEARCH_COST.with(|c|*c.borrow()),"generation_ns":t.elapsed()',
            )
        path.write_text(head + (HERE / "search.rs").read_text())
        compile_engine(dest)
    else:
        main("--strict" in sys.argv)
