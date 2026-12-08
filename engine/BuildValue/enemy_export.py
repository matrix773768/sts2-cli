"""Export the static Act-I A10 population without using study outcomes or seeds."""
import shutil
import subprocess

from bv_paths import ASSET, HERE, OUT, RAW, REPO, open_pin, pin, read, save, sha
from build21 import change, compile_native


def run():
    out=ASSET/"engine-builds/rep20-outer-1/enemy"
    anchor=read(REPO/"experiments/m1-rep-20-outer-0/native-collector.json")
    source=open_pin(anchor["source"]).parents[2]
    root=out/"source"
    slot=1
    while root.exists():
        slot+=1
        root=out/f"source-{slot}"
    shutil.copytree(source,root)
    native=REPO/"engine/EnemyMechanics/export.rs"
    code=native.read_text(encoding="utf8")
    code=change(code,'fn main() {','fn one(encounter: &str, variant: &str, n:usize) -> Value {')
    code=change(code,'''    let args: Vec<_>=std::env::args().collect();
    let encounter=&args[1]; let variant=&args[2]; let n:usize=args[3].parse().unwrap();
''','')
    code=change(code,'D11SPAWN','BV64A10POPULATION')
    code=change(code,'match variant.as_str()','match variant')
    code=change(code,'        rs.total_floor=16*(rs.act_index as i32-1)+8;',
                     '        rs.total_floor=8; rs.ascension_level=10;')
    code=change(code,'"hp":c.current_hp,"block"','"hp":c.current_hp,"max_hp":c.max_hp,"block"')
    code=change(code,'''    println!("{}",json!({"graphs":tables,"worlds":worlds}));
}''','''    json!({"graphs":tables,"worlds":worlds,"tier":format!("{:?}",enc.tier),"region":variant})
}
fn main() {
    let mut entries=BTreeMap::new();
    for (variant,tag) in [(ActVariant::Overgrowth,"OVERGROWTH"),(ActVariant::Underdocks,"UNDERDOCKS")] {
        for def in sts2_content::encounters::act1_encounters(variant) {
            entries.insert(def.id,one(def.id,tag,96));
        }
    }
    println!("{}",json!({"version":"0.113.0","ascension":10,"act":1,"entries":entries,
                         "source":"separate spawn-only registry; no study run state or labels"}));
}''')
    src=root/"src/bin/bv_enemy_export.rs"
    src.write_bytes(code.encode("utf8"))
    cargo=root/"Cargo.toml"
    with cargo.open("ab") as f:
        f.write(b'\n[[bin]]\nname="bv_enemy_export"\npath="src/bin/bv_enemy_export.rs"\nrequired-features=["rep3-probe"]\n')
    exe=compile_native(cargo,"bv_enemy_export",3,out/"target")
    result=subprocess.run([exe],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    import json
    data=json.loads(result.stdout)
    assert data["ascension"]==10 and len(data["entries"])==42,(data["ascension"],len(data["entries"]))
    catalogue=RAW/"query-mechanisms-native.json.gz"
    save(catalogue,data)
    save(OUT/"enemy-native.json",dict(catalogue=pin(catalogue),binary=pin(exe),source=pin(src),
         call_source=sha(native),entries=len(data["entries"]),samples=96))
    print("A10 enemy registry",len(data["entries"]),flush=True)


if __name__=="__main__":
    run()
