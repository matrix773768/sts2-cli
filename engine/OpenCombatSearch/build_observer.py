"""Build a separate observer for hidden-state challenges and terminal legacy rejection counters."""

import shutil
from build_open import SOURCE, DEST, compile_engine, replace

AUDIT = DEST.with_name("rep12a1-observer-v1")


def main():
    engine = AUDIT / "engine"
    shutil.copytree(DEST / "engine", engine, dirs_exist_ok=False)
    p = engine / "Cargo.toml"
    p.write_text(replace(p.read_text(), 'name="rep12a1"', 'name="rep12a1_observer"'))
    p = engine / "src/bin/collect.rs"
    s = p.read_text()
    # The archived experiment predates rustfmt of the checked-in planner fragment.
    for formatted, archived in (
        ("LEGACY.with(|c| *c.borrow_mut() = [0; 4]);", "LEGACY.with(|c|*c.borrow_mut()=[0;4]);"),
        ("let reference = !choices.is_empty();", "let reference=!choices.is_empty();"),
    ):
        s = s.replace(formatted, archived)
    sig = '        if job["hidden_test"]==true {'
    s = replace(
        s,
        sig,
        """        if job["private_challenge"].is_string() {
            let mode=job["private_challenge"].as_str().unwrap();
            let has_two=frame.view().combat.unwrap().bag.len()>=2;
            let mut env=d.environment().clone();
            spire_engine::rep3_witness::hidden(&mut env,mode=="order" && has_two,mode=="rng");
            d=Driver::from_environment(env);frame=d.observe();
        }
"""
        + sig,
    )
    s = replace(
        s,
        "let v=frame.view();let Some(b)=v.combat else{break};",
        "let v=frame.view();let Some(b)=v.combat else{OTHER_EXITS.with(|c|c.borrow_mut()[0]+=1);break};",
    )
    s = replace(
        s,
        "find(|&i|frame.native_index(i)==Some(native)) else{break};",
        "find(|&i|frame.native_index(i)==Some(native)) else{OTHER_EXITS.with(|c|c.borrow_mut()[1]+=1);break};",
    )
    s = replace(
        s,
        "end=Some(json!(boundary));state=Some(s);\n                            }",
        "end=Some(json!(boundary));state=Some(s);\n                            }else{OTHER_EXITS.with(|c|c.borrow_mut()[2]+=1);}",
    )
    s = replace(
        s,
        "LEGACY.with(|c|*c.borrow_mut()=[0;4]);",
        "LEGACY.with(|c|*c.borrow_mut()=[0;4]);OTHER_EXITS.with(|c|*c.borrow_mut()=[0;3]);",
    )
    s = replace(
        s,
        "let reference=!choices.is_empty();",
        'log["legacy_exits"]=json!(OTHER_EXITS.with(|c|*c.borrow()));let reference=!choices.is_empty();',
    )
    p.write_text(
        s
        + "\nthread_local!{static OTHER_EXITS:std::cell::RefCell<[usize;3]>=const{std::cell::RefCell::new([0;3])};}\n"
    )
    compile_engine(AUDIT, "rep12a1_observer")


if __name__ == "__main__":
    main()
