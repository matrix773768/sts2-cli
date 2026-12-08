"""Build an isolated extension of the fail-closed CHANCE-2.1 collector."""
import shutil
import sys

from paths22 import BUILD, CHANCE21, HERE, ROUTE, open_pin, pin, read, save, sha
from build21 import change, compile_native


def patch(code):
    code = change(code, '            if choices.is_empty() && practice && sampled.is_none() &&', '''            let ordinary=encounter.is_some_and(|e|matches!(e.1,"Normal"|"Weak"|"Ordinary"));
            let route_first=job["first_ordinary"]==true && task=="A" && ordinary && v.run.act==1;
            if choices.is_empty() && (practice || route_first) && sampled.is_none() &&''')
    code = change(code, '(job["first_live"]==true || job["first_at"].as_u64()==Some(steps as u64))',
                  '(job["first_live"]==true || route_first || job["first_at"].as_u64()==Some(steps as u64))')
    code = change(code, 'baseline,&ranked,&decisions,&log,probe);',
                  'baseline,&ranked,&decisions,&log,probe,entry_step,encounter.map(|e|e.1),&tape);')
    code = change(code, '    log: &Value, probe: bool,\n) -> usize {',
                  '    log: &Value, probe: bool, entry_step: usize, room: Option<&str>, run_tape: &[usize],\n) -> usize {')
    code = change(code, '"stats": log["stats"], "turn": log["turn"]', '''"stats": log["stats"], "turn": log["turn"],
        "entry_step": entry_step, "step": log["step"], "room": room, "floor": public.run.floor,
        "run_tape": if job["first_inline_proof"]==true {json!(run_tape)} else {Value::Null}''')
    code = change(code, 'let enabled=job["chance_online"]==true || (job["chance_hard"]==true && hard);',
                  '''let enabled=job["chance_online"]==true || (job["chance_hard"]==true && hard) ||
                    (job["chance_ordinary"]==true && ordinary);
                let reference_sample=practice && job["bootstrap_reference"]==true && !stop_c;''')
    code = change(code, '                    sampled.is_none() && !reference && matches!',
                  '                    (sampled.is_none() || reference_sample) && !reference && matches!')
    code = change(code, 'assert!(sampled.is_none() && limit>=1);',
                  'assert!((sampled.is_none() || reference_sample) && limit>=1);')
    return code


def run():
    prior = read(CHANCE21 / "build-r3.json")
    source = open_pin(prior["source"])
    previous = open_pin(prior["binary"])
    root = BUILD / "source"
    shutil.copytree(source.parents[2], root)
    collector = root / "src/bin/collect.rs"
    collector.write_bytes(patch(collector.read_text("utf8")).encode("utf8"))
    cargo = root / "Cargo.toml"
    name = "rep18_chance22"
    cargo.write_bytes(change(cargo.read_text("utf8"), f'name="{previous.stem}"', f'name="{name}"').encode("utf8"))
    binary = compile_native(cargo, name, 5, BUILD / "target")
    save(ROUTE / "build.json", dict(binary=pin(binary), source=pin(collector), previous=prior,
                                    recipe=sha(HERE / "build22.py")))


def layered():
    from paths22 import BOOT
    old = read(CHANCE21 / "build-r3.json")["previous"]["parent"]["proof"]
    root = BUILD / "layered-proof-r2"
    shutil.copytree(open_pin(old).parents[2] / "proof", root)
    collector = root / "src/bin/collect.rs"
    code = change(collector.read_text("utf8"), '        if let Some(tape)=audit_tape {\n            report.push(paired::verify',
                  '''        if let Some(key) = job["paired_layer_key"].as_u64() {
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
        if let Some(tape) = audit_tape {
            report.push(paired::verify''')
    collector.write_bytes(code.encode("utf8"))
    cargo = root / "Cargo.toml"
    binary = "rep19_bootstrap_layered"
    cargo.write_bytes(change(cargo.read_text("utf8"), 'name="rep12g"', f'name="{binary}"').encode("utf8"))
    exe = compile_native(cargo, binary, 3, BUILD / "proof-target")
    save(BOOT / "layered-build.json", dict(binary=pin(exe), source=pin(collector), previous=old,
                                           recipe=sha(HERE / "build22.py")))


def cached():
    prior=read(CHANCE21/"build-r3.json")["previous"]["parent"]["proof"]
    root=BUILD/"cached-proof"
    shutil.copytree(open_pin(prior).parents[2]/"proof",root)
    collector=root/"src/bin/collect.rs"
    code=collector.read_text("utf8")
    code=change(code,'    for job in jobs.as_array().unwrap() {',
        '''    let mut actual_root: Option<(u32, Vec<Value>, Driver)> = None;
    let mut conditional = std::collections::HashMap::<u64, Driver>::new();
    for job in jobs.as_array().unwrap() {''')
    code=change(code,'        let mut d = fork.as_ref().map_or_else(||Driver::new(seed),|x|x.0.clone());',
        '''        let root_tape = job["prefix"].as_array().filter(|_| job["paired_audit"].is_array() &&
            job["chance_first_c"]==true && job["task"]=="C" && job["eval"]==true && job["search"]!=true &&
            job["sample"]!=true && job["assist"]!=true && job["pct"].as_i64().unwrap_or(0)==0 &&
            job["paired_scramble_first"].is_null() && fork.is_none());
        let reuse = actual_root.as_ref().filter(|(s,p,_)| *s==seed && root_tape.is_some_and(|t|t.starts_with(p)));
        let prefix_offset = reuse.map_or(0, |(_,p,_)|p.len());
        let same_root = reuse.is_some() && root_tape.is_some_and(|t|t.len()==prefix_offset);
        let mut d = if let Some((_,_,saved))=reuse { saved.clone() }
            else { fork.as_ref().map_or_else(||Driver::new(seed),|x|x.0.clone()) };''')
    code=change(code,'            for (pos,physical) in prefix.iter().enumerate() {',
                 '            for (pos,physical) in prefix.iter().enumerate().skip(prefix_offset) {')
    code=change(code,'        let sampled_root = job["paired_sample"].as_u64();',
        '''        if !same_root {
            conditional.clear();
            actual_root = root_tape.map(|p|(seed,p.clone(),d.clone()));
        }
        let sampled_root = job["paired_sample"].as_u64();''')
    code=change(code,'                d=Driver::from_environment(private.paired_world(key));frame=d.observe();',
        '''                d = if root_tape.is_some() {
                    conditional.entry(key).or_insert_with(||Driver::from_environment(private.paired_world(key))).clone()
                } else { Driver::from_environment(private.paired_world(key)) };
                frame=d.observe();''')
    collector.write_bytes(code.encode("utf8"))
    cargo=root/"Cargo.toml"
    name="rep18_chance22_cached_proof"
    cargo.write_bytes(change(cargo.read_text("utf8"),'name="rep12g"',f'name="{name}"').encode("utf8"))
    exe=compile_native(cargo,name,3,BUILD/"cached-target")
    save(ROUTE/"cached-proof-build.json",dict(binary=pin(exe),source=pin(collector),prior=prior,
                                             recipe=sha(HERE/"build22.py")))


if __name__ == "__main__":
    mode=sys.argv[1] if len(sys.argv)>1 else "route"
    {"route":run,"layered":layered,"cached":cached}[mode]()
