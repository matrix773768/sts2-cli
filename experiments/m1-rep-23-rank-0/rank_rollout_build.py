"""Build an opt-in card-only readout on a copy of the certified collector."""
import shutil

from rank_job import HISTORY, open_pin, output, pin, read, save
from act2_query import Standard  # Configure the inherited native paths.
from build21 import change, compile_native


def main():
    parent = HISTORY/"native-query-v4"
    artifact = read(parent/"artifact.json")
    for reference in [artifact["binary"], *artifact["source"]]:
        open_pin(reference)
    tree = output()/"source"
    shutil.copytree(parent/"source", tree)
    collector = tree/"src/bin/collect.rs"
    original = collector.read_text("utf8")
    code = change(original, '''if job["ov_control"]==true && (!through_act2 || v.run.act==1) && ov_decision["kind"]!="fixed" {''',
        '''if (job["ov_control"]==true && (!through_act2 || v.run.act==1) && ov_decision["kind"]!="fixed")
                || (job["rank_card"]==true && ov_decision["kind"]=="card") {''')
    code = change(code, '''                println!("{}",json!({"ov_menu":{"public":public,"nodes":v.map,
                    "decision":ov_decision,"step":steps}}));''', '''                let mut request = json!({"public":public,"nodes":v.map,"decision":ov_decision,"step":steps});
                if job["rank_card"]==true {
                    let legal: Vec<_> = v.menu.iter().map(|a| format!("{a:?}")).collect();
                    request["rank_card"]=json!({"legal":legal,"mask":v.masked,"event":v.run.event,
                        "bundles":v.run.card_reward_bundles,"faces":v.run.card_reward,
                        "pure":spire_engine::outer_value::rank_pure_card(&d,&frame,&ov_decision)});
                }
                println!("{}",json!({"ov_menu":request}));''')
    collector.write_bytes(code.encode())
    native = tree/"src/outer_value.rs"
    with native.open("ab") as dest:
        dest.write(b'''
pub fn rank_pure_card(driver: &Driver, frame: &Frame, decision: &Value) -> bool {
    let start = snapshot(driver, frame);
    let Some(candidates) = decision["candidates"].as_array() else {return false;};
    if candidates.len() != 4 || frame.view().menu.len() != 4 || frame.view().masked.is_some() {
        return false;
    }
    for option in candidates {
        let Some(i) = option["id"].as_u64() else {return false;};
        let mut isolated = driver.clone();
        let Ok(next) = step(&mut isolated, frame, i as usize) else {return false;};
        if next.view().combat.is_some() || isolated.environment().outcome().is_some() {
            return false;
        }
        let result = snapshot(&isolated, &next);
        if public_projection(&result) != option["projection"] {
            return false;
        }
        for field in ["native_counters", "relics", "potions", "potion_slots", "belt", "hp", "max",
                     "gold", "act", "floor", "monster_visits", "elite_visits", "ascension", "region"] {
            if start[field] != result[field] {
                return false;
            }
        }
        let Some(old) = start["instances"].as_array() else {return false;};
        let Some(new) = result["instances"].as_array() else {return false;};
        if new.len() != old.len() + usize::from(i != 3) || !new.starts_with(old) {
            return false;
        }
    }
    true
}
''')
    cargo = tree/"Cargo.toml"
    name = "rep23_rank_card"
    cargo.write_bytes(change(cargo.read_text("utf8"), 'name="rep22_act2_0"', f'name="{name}"').encode())
    exe = compile_native(cargo, name, 2, parent/"target")
    save(output()/"artifact.json", dict(parent=pin(parent/"artifact.json"), binary=pin(exe),
         source=[pin(src) for src in (collector, native, cargo, tree/"Cargo.lock")],
         proof=artifact["act2_proof"]["binary"], scope="opt-in pure card rewards on both acts"))


if __name__ == "__main__":
    main()
