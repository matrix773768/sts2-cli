"""Build two isolated native paths from the attested SEARCH-0 and REP-12G sources."""
import os
import shutil
import subprocess

from chance_paths import ASSET, BUILD, HERE, OUT, REPO, SEARCH, open_pin, pin, read, save, sha


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Non-unique frozen anchor: {old}")
    return text.replace(old, new)


def replace(path, fn):
    path.write_bytes(fn(path.read_text("utf8")).encode("utf8"))


def research(text):
    text = change(text, '        let sampled = job["paired_sample"].as_u64();', '''        let sampled = job["paired_sample"].as_u64();
        let stop_c = job["chance_first_c"] == true;
        let chance_events = job["chance_events"] == true;
        let track = stop_c || job["chance_track"] == true;
        assert!(!stop_c || (sampled.is_some() && job["task"] == "C" && job["eval"] == true));
        let mut endpoint = Value::Null;
        let mut action_events = Vec::new();''')
    text = change(text, '            let mut physical = d.environment().clone();', '''            let mut physical = d.environment().clone();
            if let Some(mode) = job["chance_perturb"].as_str() {
                let order = mode == "order" && public.as_ref().is_some_and(|b|b.bag.len() >= 2);
                spire_engine::rep3_witness::hidden(&mut physical, order, mode == "rng");
            }''')
    text = change(text, '            if combat {\n                decisions.push', '''            if chance_events && combat {
                let stop = classify_chance(&d,native);
                action_events.push(json!([steps,stop,audit_binding(v,native)]));
            }
            if combat {
                decisions.push''')
    text = change(text, '            let step_result=d.step(&frame,local);', '''            let step_result = if stop_c && combat {
                sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(Some(chance_endpoint)));
                let physical = std::panic::catch_unwind(std::panic::AssertUnwindSafe(||d.step(&frame,local)));
                sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(None));
                match physical {
                    Ok(result) => result,
                    Err(payload) => match payload.downcast::<ChanceBoundary>() {
                        Ok(first) => {
                            steps += 1;
                            endpoint = json!({"step":steps-1,"board":first.0});
                            break if queued.is_empty() && steps >= force_len &&
                                (expected.is_null() || expected == first.0) {
                                "FirstC"
                            } else {
                                "ConditionalPlanCMismatch"
                            }.into();
                        }
                        Err(payload) => std::panic::resume_unwind(payload),
                    },
                }
            } else {
                d.step(&frame,local)
            };''')
    text = change(text, 'let episode=report.last_mut().unwrap(); episode["search_log"]=Value::Array(menu_log); episode["settled"]=Value::Array(settled);', '''let episode=report.last_mut().unwrap();
        episode["search_log"]=Value::Array(menu_log); episode["settled"]=Value::Array(settled);
        if track {
            episode["chance_endpoint"]=endpoint;
            episode["chance_actions"]=json!(decisions);
        }
        if chance_events { episode["chance_events"]=json!(action_events); }''')
    return text + "\n" + (HERE / "native_hooks.rs").read_text("utf8")


def proof(text):
    text = change(text, "pub(super) fn verify(driver: &mut Driver, mut frame: Frame, tape: &[Value]) -> Value {",
                  """struct FirstBoundary(Value);

fn at_boundary(state: &sts2_core::CombatState, marker: i32, _: bool) {
    if marker == -12 {
        std::panic::resume_unwind(Box::new(FirstBoundary(
            json!(spire_engine::public::boundary_board(state))
        )));
    }
}

pub(super) fn verify(driver: &mut Driver, mut frame: Frame, tape: &[Value], first_c: bool) -> Value {""")
    return change(text, '''        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap| tap.set(Some(observe_c)));
        let result = driver.step(&frame,local);
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap| tap.set(None));''', '''        let observer = if first_c { at_boundary } else { observe_c };
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap| tap.set(Some(observer)));
        let attempt = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| driver.step(&frame,local)));
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap| tap.set(None));
        let result = match attempt {
            Ok(result) => result,
            Err(payload) => match payload.downcast::<FirstBoundary>() {
                Ok(boundary) => return json!({
                    "status":if step + 1 == tape.len() {"verified_first_c"} else {"crossed_first_c"},
                    "step":step,"board":boundary.0,"actions":actions,
                }),
                Err(payload) => std::panic::resume_unwind(payload),
            }
        };''')


def build():
    frozen = read(SEARCH / "build.json")
    independent = read(REPO / "experiments/m1-rep-12g/build.json")
    for binding in [frozen["binary"], *frozen["patched"].values(), independent["executable"],
                    independent["collector"], independent["environment"]]:
        open_pin(binding)
    base = ASSET / "engine-builds/rep13-search-0/source"
    check = ASSET / "engine-builds/rep12g-v1/engine"
    assert sha(check / "src/bin/paired.rs") == independent["audit_source"]
    tools = REPO.parent / "infra3a-tools"
    bins = next((tools / "build-rustup/toolchains").glob("*/bin"))
    target = BUILD / "target"
    env = dict(os.environ, PATH=str(bins) + os.pathsep + os.environ["PATH"],
               CARGO_TARGET_DIR=str(target), CARGO_HOME=str(tools / "build-cargo"),
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    output = {}
    for role, source, name in (("research", base, "rep12f"), ("proof", check, "rep12g")):
        dest = BUILD / role
        if dest.exists():
            raise FileExistsError(dest)
        shutil.copytree(source, dest)
        collector = dest / "src/bin/collect.rs"
        if role == "research":
            replace(collector, research)
            touched = [collector]
        else:
            replace(collector, lambda text: change(text, "paired::verify(&mut d,frame,tape)",
                                                   'paired::verify(&mut d,frame,tape,job["chance_first_c"]==true)'))
            verification = dest / "src/bin/paired.rs"
            replace(verification, proof)
            touched = [collector, verification]
        subprocess.run([bins / "cargo.exe", "--config", tools / "local.toml", "build", "--offline",
                        "--locked", "--release", "-j", "14", "--features", "rep3-probe",
                        "--bin", name, "--manifest-path", dest / "Cargo.toml"], env=env, check=True)
        output[role] = {"binary": pin(target / f"release/{name}.exe"), "sources": [pin(x) for x in touched]}
        save(OUT / "build.json", {**output, "base": frozen["binary"], "base_proof": independent["executable"],
                                 "recipe": sha(HERE / "chance_build.py"), "hooks": sha(HERE / "native_hooks.rs")})


if __name__ == "__main__":
    build()
