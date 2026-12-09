"""Compile the native Hive population export and independently inspect Act II map contexts."""
import shutil
import subprocess
import sys

from act2_adapt_job import ASSET, HISTORY, REPO, ROOT, open_pin, output, pin, read, save, sha
from act2_play import Lab  # Configures the inherited engine module paths.
from build21 import change, compile_native


def build_export(root, cargo, target):
    raw = REPO / "engine/EnemyMechanics/export.rs"
    src = raw.read_text("utf8")
    src = change(src, "fn main() {", "fn one(encounter: &str, n: usize) -> Value {")
    src = change(src, """    let args: Vec<_>=std::env::args().collect();
    let encounter=&args[1]; let variant=&args[2]; let n:usize=args[3].parse().unwrap();
""", "")
    src = change(src, "D11SPAWN", "REP22ACT21HIVESPAWN")
    src = change(src, 'rs.act_index=match variant.as_str() {"HIVE"=>2,"GLORY"=>3,_=>1};',
                 'rs.act_index=2; rs.ascension_level=10;')
    src = change(src, 'rs.act1=if variant=="UNDERDOCKS"{ActVariant::Underdocks}else{ActVariant::Overgrowth};', '')
    src = change(src, '"hp":c.current_hp,"block"', '"hp":c.current_hp,"max_hp":c.max_hp,"block"')
    src = change(src, '''    println!("{}",json!({"graphs":tables,"worlds":worlds}));
}''', '''    json!({"graphs":tables,"worlds":worlds,"tier":format!("{:?}",enc.tier),
           "region":"HIVE","random_lineup":enc.randomize.is_some()})
}
fn main() {
    let entries: BTreeMap<_,_> = sts2_content::encounters::act2_hive::ACT2_ENCOUNTERS.iter()
        .map(|def|(def.id,one(def.id,96))).collect();
    println!("{}",json!({"version":"0.113.0","ascension":10,"act":2,"region":"HIVE","entries":entries,
                         "weak_limit":sts2_core::acts::act_2().num_weak_encounters,
                         "source":"A10 spawn-only native catalogue with public move graphs"}));
}''')
    source = root / "src/bin/hive_population.rs"
    source.write_bytes(src.encode())
    with cargo.open("ab") as stream:
        stream.write(b'\n[[bin]]\nname="hive_population"\npath="src/bin/hive_population.rs"\nrequired-features=["rep3-probe"]\n')
    exe = compile_native(cargo, "hive_population", 4, target)
    import orjson
    result = subprocess.run([exe], capture_output=True, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    data = orjson.loads(result.stdout)
    assert data["weak_limit"] == 2 and len(data["entries"]) == 21
    path = output()/"catalogue.json.gz"
    save(path, data)
    return dict(binary=pin(exe), source=pin(source), catalogue=pin(path), exporter_parent=sha(raw))


def build_inspector(root, cargo, target):
    outer = root / "src/outer_build.rs"
    text = change(outer.read_text("utf8"),
                  'if frame.view().combat.is_some() || env.outcome().is_some() || rs.act_index!=1 {',
                  'if frame.view().combat.is_some() || env.outcome().is_some() || !matches!(rs.act_index,1|2) {')
    text = change(text, '''    for enc in act1_encounters(rs.act1) {''', '''    let entries = if rs.act_index==2 {
        sts2_content::encounters::act2_hive::ACT2_ENCOUNTERS
    } else {act1_encounters(rs.act1)};
    for enc in entries {''')
    text = change(text, '''    Ok(json!({"source":inventory(env,&frame),"public":public_frame(&frame),
        "pool":{"weak":weak,"normal":normal,"elite":elite,"boss":env.visible_boss()}}))''',
                  '''    let mut source=inventory(env,&frame);
    let mut boss=env.visible_boss();
    if rs.act_index==2 {
        if rs.current_act_map.as_ref().and_then(|m|m.boss.as_ref()).is_none() {
            return Err("act2_map_boss_not_visible");
        }
        boss=Some(rs.generated_rooms.get(1).ok_or("act2_rooms_missing")?.boss_id);
        source["region"]=json!("HIVE");
        source["boss"]=json!(boss);
        source["weak_limit"]=json!(sts2_core::acts::act_2().num_weak_encounters);
    }
    Ok(json!({"source":source,"public":public_frame(&frame),
        "pool":{"weak":weak,"normal":normal,"elite":elite,"boss":boss}}))''')
    outer.write_bytes(text.encode())
    exe = compile_native(cargo, "rep22_act2_hive_inspect", 4, target)
    return dict(binary=pin(exe), source=pin(outer))


def build_progress(parent):
    artifact = read(parent/"artifact.json")
    for ref in (*artifact["source"], artifact["inspect"]["binary"], artifact["inspect"]["source"]):
        open_pin(ref)
    root = output()/"source"
    shutil.copytree(parent/"source", root)
    collector = root/"src/bin/collect.rs"
    anchor = 'if job["outer_query"]["terminal"]==true && replay["win"]==false {'
    hook = '''if (job["outer_query"]["terminal"]==true ||
                        (job["outer_query"]["act2_standard"]==true && job["outer_query"]["rep22_progress"]==true))
                        && replay["win"]==false {'''
    collector.write_bytes(change(collector.read_text("utf8"), anchor, hook).encode())
    cargo = root/"Cargo.toml"
    binary = "rep22_act2_hive_progress"
    cargo.write_bytes(change(cargo.read_text("utf8"), 'name="rep22_act2_hive_inspect"', f'name="{binary}"').encode())
    # The prior target's dependency objects can be reused after its Job has drained.
    exe = compile_native(cargo, binary, 4, parent/"target")
    save(output()/"artifact.json", dict(parent=pin(parent/"artifact.json"), binary=pin(exe),
         source=[pin(collector), pin(cargo), pin(root/"Cargo.lock")]))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "progress":
        build_progress(ROOT/sys.argv[2])
        return
    assert len(sys.argv) == 1
    parent = HISTORY/"native-query-v4"
    artifact = read(parent/"artifact.json")["act2_proof"]
    for ref in (artifact["binary"], *artifact["source"]):
        open_pin(ref)
    root = output()/"source"
    shutil.copytree(parent/"proof-source", root)
    cargo = root/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"), 'name="rep22_act2_proof"',
                             'name="rep22_act2_hive_inspect"').encode())
    target = output()/"target"
    export = build_export(root, cargo, target)
    inspect = build_inspector(root, cargo, target)
    content = ASSET/"engine-builds/rep12a1-v1/simulation/crates/sts2-content/src"
    save(output()/"artifact.json", dict(parent=pin(parent/"artifact.json"), export=export, inspect=inspect,
         source=[pin(cargo), pin(root/"Cargo.lock")], definitions=[pin(content/p) for p in (
             "encounters/act2_hive.rs", "monsters/act2_hive.rs")]))


if __name__ == "__main__":
    main()
