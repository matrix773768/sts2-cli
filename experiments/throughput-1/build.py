"""Derive one isolated verifier from the pin used by THROUGHPUT-0."""
import shutil
import sys

from tp1_entry import ASSET, HERE, PREVIOUS, ROOT, open_pin, output, pin, read, save
from build21 import change, compile_native


def patch(root, path, *changes):
    target = root / path
    source = target.read_text(encoding="utf-8")
    for before, after in changes:
        source = change(source, before, after)
    target.write_bytes(source.encode("utf-8"))
    return pin(target)


def main():
    prior = ASSET / "experiment-logs/rep22-act2-1/hive-progress-v1/artifact.json"
    artifact = read(prior)
    panel = read(PREVIOUS / "panel/panel.json")
    assert panel["proof"] == artifact["binary"]
    for ref in (artifact["binary"], artifact["parent"], *artifact["source"]):
        open_pin(ref)
    root = output() / "source"
    shutil.copytree(prior.parent / "source", root)
    pins = []
    for file in ("wire.rs", "ancestor.rs"):
        destination = root / "src/bin" / file
        shutil.copyfile(HERE / file, destination)
        pins.append(pin(destination))

    earlier = ROOT / "verifier/artifact.json"
    reuse = sys.argv[1:] == ["bound"]
    name = "rep_tp1_full_bound" if reuse else "rep_tp1_full"
    pins.append(patch(root, "Cargo.toml", ('name="rep22_act2_hive_progress"', f'name="{name}"')))
    pins.append(patch(root, "src/bin/rep4a1.rs", ("mod collect;", "mod collect;\nmod wire;\nmod ancestor;"), (
        '    if args[1] == "worker" {',
        '''    if matches!(args[1].as_str(), "tp1-file" | "tp1-pipe") {
        if let Err(error) = wire::serve(&args[1], &a, &f, &r, work) {
            eprintln!("FULL transport: {error}");
            std::process::exit(2);
        }
        return;
    }
    if args[1] == "worker" {''')))

    pins.append(patch(root, "src/outer_build.rs", (
        '''    let source = q["prefix"].as_array().ok_or("source_prefix")?;
    let (driver,frame) = {''',
        '''    let source = q["prefix"].as_array().ok_or("source_prefix")?;
    let (driver, frame) = tp1_replay_source(driver, source)?;
    tp1_prepare_rest(driver, frame, q, prefix)
}

pub fn tp1_replay_source(driver: Driver, source: &[Value]) -> Result<(Driver, Frame), &'static str> {
    {'''), (
        '''        recovered
    };
    let initialize = crate::perf21_clock::span("entrance_initialize_ns");''',
        '''        Ok(recovered)
    }
}

pub fn tp1_rng(driver: &Driver) -> &RunRngSet {
    &driver.environment().rm.run_state.rng
}

pub fn tp1_prepare_rest(driver: Driver, frame: Frame, q: &Value, prefix: &[Value])
    -> Result<(Driver, Frame, Value), &'static str> {
    let requested_act = if q["act2_standard"] == true { 2 } else { 1 };
    let initialize = crate::perf21_clock::span("entrance_initialize_ns");''')))

    pins.append(patch(root, "src/bin/perf21_proof.rs", (
        '''    let query = &job["outer_query"];
    let profile''',
        '''    prepare_inner(Some(driver), seed, job, prefix, unforked, 0)
}

pub fn lazy(seed: u32, job: &Value, prefix: &[Value], window: usize) -> Result<Root, &'static str> {
    crate::ancestor::bounded(window);
    prepare_inner(None, seed, job, prefix, true, window)
}

fn prepare_inner(driver: Option<Driver>, seed: u32, job: &Value, prefix: &[Value],
                 unforked: bool, window: usize) -> Result<Root, &'static str> {
    let query = &job["outer_query"];
    let profile'''), (
        'return outer_build::prepare(driver, query, prefix);',
        'return outer_build::prepare(driver.expect("eager unsupported request"), query, prefix);'), (
        '''    let make_entrance = |driver| {
        if profile { record("entrance_rebuilds", 1); }
        outer_build::prepare(driver, query, &[])
    };''',
        '''    let make_entrance = |driver: Option<Driver>| {
        if profile { record("entrance_rebuilds", 1); }
        if window >= 8 {
            let (origin, frame) = crate::ancestor::recover(seed, query, window)?;
            outer_build::tp1_prepare_rest(origin, frame, query, &[])
        } else {
            let fresh = driver.unwrap_or_else(|| {
                let _span = spire_engine::perf21_clock::span("new_driver_ns");
                Driver::new(seed)
            });
            outer_build::prepare(fresh, query, &[])
        }
    };'''), (
        '        outer_build::prepare(driver, query, prefix)',
        '        outer_build::prepare(driver.expect("eager fallback"), query, prefix)')))

    pins.append(patch(root, "src/bin/collect.rs", (
        '#[path="perf21_proof.rs"] mod perf21_proof;',
        '#[path="perf21_proof.rs"] pub(super) mod perf21_proof;'), (
        '    let mut report = vec![];\n    let profiled =',
        '''    let (report, mut meters) = produce(a, f, r, net, work, jobs, true);
    let start = std::time::Instant::now();
    fs::write(work.join("episodes.json"),serde_json::to_vec(&report).unwrap()).unwrap();
    if meters.is_object() {
        meters["native"]["serialize_write_proofs_ns"] = json!(start.elapsed().as_nanos() as u64);
        fs::write(work.join("perf21.json"),serde_json::to_vec(&meters).unwrap()).unwrap();
    }
}

pub(super) fn produce(a: &Assets, f: &Features, r: &Rules, net: &Policy, work: &Path,
                       jobs: &Value, touch_rollout: bool) -> (Vec<Value>, Value) {
    let mut report = vec![];
    let profiled ='''), (
        '    let mut file = BufWriter::new(fs::File::create(work.join("rollout.bin")).unwrap());',
        '    let mut file = touch_rollout.then(|| BufWriter::new(fs::File::create(work.join("rollout.bin")).unwrap()));'), (
        '        let mut d = if let Some((_,_,saved))=reuse { saved.clone() }\n            else { fork.as_ref().map_or_else(||Driver::new(seed),|x|x.0.clone()) };\n        let mut frame = d.observe();',
        '''        let window = job["tp1_window"].as_u64().unwrap_or(0) as usize;
        let entered = if window > 0 && perf21_proof::eligible(job, fork.is_none()) {
            let prefix = job["outer_battle_prefix"].as_array().map_or(&[][..], |a| a.as_slice());
            match perf21_proof::lazy(seed, job, prefix, window) {
                Ok(root) => Some(root),
                Err(reason) => {
                    report.push(json!({"status":"UnsupportedEntry","reason":reason,"search_log":[]}));
                    continue;
                }
            }
        } else { None };
        let already_entered = entered.is_some();
        let (mut d, mut frame, mut outer_root) = entered.unwrap_or_else(|| {
            let mut d = {
                let _span = perf21_clock::span("new_driver_ns");
                if let Some((_,_,saved))=reuse { saved.clone() }
                else { fork.as_ref().map_or_else(||Driver::new(seed),|x|x.0.clone()) }
            };
            let _span = perf21_clock::span("initial_observe_ns");
            let frame = d.observe();
            (d, frame, Value::Null)
        });'''), (
        '        let mut outer_root=Value::Null;\n', ''), (
        '''        if job["outer_query"].is_object() {
            let prefix=job["outer_battle_prefix"]''',
        '''        if !already_entered && job["outer_query"].is_object() {
            let prefix=job["outer_battle_prefix"]'''), (
        '''    file.flush().unwrap();
    let _output = perf21_clock::span("serialize_write_proofs_ns");
    fs::write(work.join("episodes.json"),serde_json::to_vec(&report).unwrap()).unwrap();
    drop(_output);
    perf21_clock::set_active(false);
    if profiled {
        let counts = json!({"cache":perf21_proof::take_counts(),"native":perf21_clock::take()});
        fs::write(work.join("perf21.json"),serde_json::to_vec(&counts).unwrap()).unwrap();
    }''',
        '''    if let Some(file) = &mut file { file.flush().unwrap(); }
    perf21_clock::set_active(false);
    let meters = if profiled {
        json!({"cache":perf21_proof::take_counts(),"native":perf21_clock::take()})
    } else { Value::Null };
    (report, meters)''')))

    pins.append(patch(root, "src/bin/paired.rs", (
        '    let root = frame.view();',
        '    use spire_engine::perf21_clock::span;\n    let root = frame.view();'), (
        '''        if frame.view().combat.is_none()''',
        '''        let check = span("paired_binding_check_ns");
        if frame.view().combat.is_none()'''), (
        '        actions.push(format!("{action:?}"));',
        '        drop(check);\n        let evidence = span("paired_action_evidence_ns");\n        actions.push(format!("{action:?}"));\n        drop(evidence);'), (
        '        let attempt = std::panic::catch_unwind',
        '        let step_clock = span("paired_step_ns");\n        let attempt = std::panic::catch_unwind'), (
        '        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap| tap.set(None));',
        '        drop(step_clock);\n        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap| tap.set(None));'), (
        '        let result = match attempt {',
        '        let _result = span("paired_result_evidence_ns");\n        let result = match attempt {'), (
        '    let view = frame.view();\n    let dead',
        '    let _terminal = span("paired_terminal_evidence_ns");\n    let view = frame.view();\n    let dead')))

    target = output() / "target"
    if reuse:
        assert all(read(receipt)["active_after"] == 0 for receipt in (earlier.parent/"jobs").glob("*.json"))
        old = read(earlier)["binary"]
        target = open_pin(old).parents[1]
    exe = compile_native(root / "Cargo.toml", name, 4, target)
    if reuse:
        open_pin(old)
    save(output() / "artifact.json", dict(binary=pin(exe), parent=pin(prior), source=pins,
                                         reused_target=pin(earlier) if reuse else None))


if __name__ == "__main__":
    main()
