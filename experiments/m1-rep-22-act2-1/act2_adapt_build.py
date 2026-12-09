"""Add the native public act to the score message, preserving the ACT2-0 runner."""
import shutil
import sys

from act2_adapt_job import HISTORY, open_pin, output, pin, read, save
from act2_play import Lab  # Configures the inherited engine module paths.
from build21 import change, compile_native


def layered():
    old = HISTORY / "native-query-v4"
    previous = read(old / "artifact.json")["act2_proof"]
    for ref in (previous["binary"], *previous["source"]):
        open_pin(ref)
    dest = output() / "source"
    shutil.copytree(old / "proof-source", dest)
    cargo = dest / "Cargo.toml"
    collector = dest / "src/bin/collect.rs"
    binary = "rep22_act2_1_layer"
    cargo.write_bytes(change(cargo.read_text("utf8"), 'name="rep22_act2_proof"', f'name="{binary}"').encode())
    # BOOTSTRAP-0's second public condition, transplanted onto the Act II/Crystal Sphere proof.
    hook = '''        if let Some(key) = job["paired_layer_key"].as_u64() {
            assert!(sampled_root.is_some() && audit_tape.is_some() && job["chance_first_c"]==true);
            for action in job["paired_layer_prefix"].as_array().expect("second public root tape") {
                let native=action.as_u64().expect("native index") as usize;
                let local=(0..frame.view().menu.len()).find(|&i|frame.native_index(i)==Some(native)).expect("layer prefix binding");
                frame=d.step(&frame,local).expect("layer prefix physics");
            }
            let v=frame.view();
            assert!(v.combat.is_some());
            let board=v.combat.cloned();
            let legal=v.menu.to_vec();
            let mask=v.masked;
            let deck=v.run.deck.clone();
            d=Driver::from_environment(d.environment().paired_world(key));
            frame=d.observe();
            let sampled=frame.view();
            assert_eq!(board.as_ref(),sampled.combat,"second public board");
            assert_eq!(legal.as_slice(),sampled.menu,"second legal bindings");
            assert_eq!(mask,sampled.masked,"second legal mask");
            assert_eq!(deck,sampled.run.deck,"second public permanent deck");
        }
'''
    anchor = "        if let Some(tape)=audit_tape {\n            let mut replay={"
    code = change(collector.read_text("utf8"), anchor, hook + anchor)
    collector.write_bytes(code.encode())
    exe = compile_native(cargo, binary, 4, output() / "target")
    save(output() / "artifact.json", dict(binary=pin(exe), proof_parent=previous["binary"],
         source=[pin(p) for p in (cargo, dest / "Cargo.lock", collector)], parent=pin(old / "artifact.json")))


def main():
    if sys.argv[1:] == ["layered"]:
        layered()
        return
    assert len(sys.argv) == 1
    old = HISTORY / "native-query-v4"
    original = read(old / "artifact.json")
    for ref in (original["binary"], *original["source"]):
        open_pin(ref)
    dest = output() / "source"
    shutil.copytree(old / "source", dest)
    cargo = dest / "Cargo.toml"
    collector = dest / "src/bin/collect.rs"
    binary = "rep22_act2_1"
    cargo.write_bytes(change(cargo.read_text("utf8"), 'name="rep22_act2_0"', f'name="{binary}"').encode())
    code = change(collector.read_text("utf8"), "                    room:&'a str,",
                  "                    room:&'a str, act:usize,")
    code = change(code, 'room:encounter.map(|e|e.1).unwrap_or("Unknown")};',
                  'room:encounter.map(|e|e.1).unwrap_or("Unknown"),act:v.run.act as usize};')
    collector.write_bytes(code.encode())
    exe = compile_native(cargo, binary, 4, output() / "target")
    proof = original.get("act2_proof") or read(HISTORY / "native-v3/artifact.json")["act2_proof"]
    open_pin(proof["binary"])
    save(output() / "artifact.json", dict(binary=pin(exe), proof=proof["binary"],
         source=[pin(p) for p in (cargo, dest / "Cargo.lock", collector)], parent=pin(old / "artifact.json")))


if __name__ == "__main__":
    main()
