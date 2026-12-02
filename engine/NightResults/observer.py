"""Build a ledger-only collector outside the frozen engine and training directories."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "TacticalLearning"))
from contract import BUILD, ROOT, assets

DEST = assets.resolve("engine-builds/rep7b1-final-ledger-v1")
EXE = DEST / "target/release/rep4a1.exe"

def build():
    engine = DEST / "engine"
    shutil.copytree(BUILD / "engine", engine, dirs_exist_ok=True)
    path = engine / "src/bin/collect.rs"
    code = path.read_text(encoding="utf8")
    def insert(anchor, addition):
        nonlocal code
        assert code.count(anchor) == 1
        code = code.replace(anchor, addition + "\n" + anchor)
    insert("        let start_hp=hp(frame.view());", """
        if let Some(walk)=job["fixture_walk"].as_array() {
            for item in walk {
                let native=item.as_u64().unwrap() as usize;
                let slot=(0..frame.view().menu.len()).find(|&i|frame.native_index(i)==Some(native)).unwrap();
                frame=d.step(&frame,slot).expect("historical public prefix");
            }
        }
        let mut settled=vec![];
        let mut entry_hp=0;
        let mut entry_potions=0;""")
    insert("                stage = b;", """
                entry_hp=hp(v);
                entry_potions=potions_used;""")
    insert("            let fight_end=practice && ended;", """
            if ended {
                let (enc,room,b)=encounter.unwrap();
                settled.push(json!({"floor":fight.unwrap().0,"enc":enc,"room":room,"boss":b,
                    "entry":entry_hp,"hp":if death{0}else{hp(v)},"win":!death,
                    "potions":potions_used-entry_potions}));
            }""")
    insert('            row["potions_used"]=json!(potions_used);','            row["settled"]=json!(settled);')
    code = code.replace("if harvest && valid && !entries.is_empty()", "if harvest && !entries.is_empty()")
    path.write_text(code, encoding="utf8")
    infra = ROOT / "infra3a-tools"
    binary = next((infra/"build-rustup/toolchains").glob("*/bin"))
    env = dict(os.environ, PATH=str(binary)+os.pathsep+os.environ["PATH"],
               CARGO_HOME=str(infra/"build-cargo"), CARGO_TARGET_DIR=str(DEST/"target"),
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(binary.parent.rglob("*gcc.exe"))))
    subprocess.run([binary/"cargo.exe","--config",infra/"local.toml","build","--offline","--release",
                    "--features","rep3-probe","--bin","rep4a1","--manifest-path",engine/"Cargo.toml"],env=env,check=True)

if __name__=="__main__":
    build()
