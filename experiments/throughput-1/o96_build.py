"""Port the PERF-1 observer onto the exact dual-act collector used by the panel."""
import ast
import shutil

from tp1_entry import PREVIOUS, REPO, ROOT, open_pin, output, pin, read, save
from build21 import compile_native


def main():
    source = read(PREVIOUS / "panel/panel.json")["binary"]
    parent = open_pin(source).parents[2]
    artifact = parent / "artifact.json"
    assert read(artifact)["binary"] == source
    for ref in read(artifact)["source"]:
        open_pin(ref)
    root = output() / "source"
    shutil.copytree(parent / "source", root)
    perf = REPO / "experiments/m1-rep-21-perf-1"
    # Reuse only the pure PERF-1 transforms. Importing its experiment entry
    # would initialize an unrelated benchmark and change module search paths.
    transforms = perf / "native_build.py"
    names = {"replace", "search_collect", "search_frame"}
    selected = [item for item in ast.parse(transforms.read_text(encoding="utf-8")).body
                if isinstance(item, ast.FunctionDef) and item.name in names]
    assert {item.name for item in selected} == names
    scope = {}
    exec(compile(ast.Module(body=selected, type_ignores=[]),str(transforms),"exec"),scope)
    replace, search_collect, search_frame = (scope[name] for name in ("replace", "search_collect", "search_frame"))

    name = "rep_tp1_o96_profile"
    cargo = root / "Cargo.toml"
    code = replace(cargo.read_text(encoding="utf-8"), f'name="{open_pin(source).stem}"', f'name="{name}"')
    cargo.write_bytes(code.encode("utf-8"))
    pins = [pin(cargo)]
    lib = root / "src/lib.rs"
    with lib.open("a", encoding="utf-8") as out:
        out.write("\npub mod perf21_clock;\n")
    shutil.copyfile(perf / "native_clock.rs", root / "src/perf21_clock.rs")
    pins.extend([pin(lib), pin(root / "src/perf21_clock.rs")])

    collect = root / "src/bin/collect.rs"
    code = search_collect(collect.read_text(encoding="utf-8"), duplicates=True)
    code = replace(code, 'fn open_plan(root:', '''fn tp1_clone_driver(driver: &Driver) -> Driver {
    use std::sync::atomic::Ordering::Relaxed;
    let before = crate::LIVE.load(Relaxed);
    let copy = driver.clone();
    let additional = crate::LIVE.load(Relaxed).saturating_sub(before);
    perf21::count("driver_clone_bytes", (std::mem::size_of::<Driver>() + additional) as u64);
    perf21::count("driver_clone_passes", 1);
    copy
}

fn open_plan(root:''')
    code = replace(code, '(shared.0.clone(),BranchFrame::Shared(shared))\n                },',
                   '(tp1_clone_driver(&shared.0),BranchFrame::Shared(shared))\n                },')
    code = replace(code, 'let driver={let _copy=perf21::span("copy_ns");branch.clone()};',
                   'let driver={let _copy=perf21::span("copy_ns");tp1_clone_driver(&branch)};')
    code = replace(code, '    perf21::actor_input(&p,&g,p.weights.iter().all(|v|v.is_finite()));',
        '''    perf21::count("actor_packed_bytes", p.bytes() as u64);
    perf21::count("actor_candidates", p.actions.len() as u64);
    perf21::actor_input(&p,&g,p.weights.iter().all(|v|v.is_finite()));''')
    code = replace(code, '        PLAN_C.with(|v|*v.borrow_mut()=Some(s.clone()));',
        '''        let _barrier=perf21::span("condition_boundary_ns");
        perf21::count("condition_boundaries",1);
        PLAN_C.with(|v|*v.borrow_mut()=Some(s.clone()));''')
    code = replace(code,
        'Some(&"rep12-c")=>{let s=PLAN_C.with(|v|v.borrow_mut().take().unwrap());end=Some(out.card_table.encode(spire_engine::public::boundary_board(&s)));state=Some(s);stop="C";},',
        '''Some(&"rep12-c")=>{
                            let _project=perf21::span("condition_projection_ns");
                            let s=PLAN_C.with(|v|v.borrow_mut().take().unwrap());
                            end=Some(out.card_table.encode(spire_engine::public::boundary_board(&s)));
                            state=Some(s);stop="C";
                        },''')
    code = replace(code, '    if out.choices.len()>=2 && FUTURE_ON.with(|enabled|enabled.get()) {',
        '''    perf21::count("eligible_root_actions", out.legal as u64);
    perf21::count("result_candidates", out.choices.len() as u64);
    if out.choices.len()>=2 && FUTURE_ON.with(|enabled|enabled.get()) {''')
    frame = root / "src/entity_input/frame.rs"
    frame.write_bytes(search_frame(frame.read_text(encoding="utf-8")).encode("utf-8"))
    collect.write_bytes(code.encode("utf-8"))
    pins.extend([pin(frame), pin(collect)])
    verifier = ROOT / "verifier/artifact.json"
    old = read(verifier)["binary"]
    target = open_pin(old).parents[1]
    exe = compile_native(root / "Cargo.toml", name, 4, target)
    open_pin(old)
    save(output() / "artifact.json", dict(binary=pin(exe), parent=pin(artifact), source=pins,
                                         reused_target=pin(verifier)))


if __name__ == "__main__":
    main()
