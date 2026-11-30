import gzip
import importlib.util
import json
import shutil
import subprocess
import sys
from inputs import HERE,REPO,WORK,EXP,INPUT_KEY,semantics

def stage():
    old=HERE.parent/"CrossZone"
    sys.path.insert(0,str(old))
    spec=importlib.util.spec_from_file_location("rep3b_stage",old/"stage.py")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    retained=REPO/"experiments/m1-rep-3b"
    mod.stage(WORK,retained/"relations.json")
    src=WORK/"engine/src";dst=src/"capacity";dst.mkdir(exist_ok=True)
    for f in ("input.rs","model.rs","graph_cache.rs"):shutil.copyfile(HERE/f,dst/f)
    (dst/"mod.rs").write_text("pub mod input; pub mod model; pub mod graph_cache;")
    (dst/"operands.json").write_text(json.dumps(semantics()))
    (dst/"input.sha256").write_text(INPUT_KEY)
    with (src/"lib.rs").open("a") as f:f.write("\npub mod capacity;\n")
    for f in ("probe.rs","audit.inc","replay.inc"):shutil.copyfile(HERE/f,src/"bin"/("rep3c.rs" if f=="probe.rs" else f))
    with (WORK/"engine/Cargo.toml").open("a") as f:f.write('\n[[bin]]\nname="rep3c"\npath="src/bin/rep3c.rs"\nrequired-features=["rep3-probe"]\n')
    EXP.mkdir(exist_ok=True)
    exe=WORK/"rep3b.exe";exe.write_bytes(gzip.decompress((retained/"collector.exe.gz").read_bytes()))
    subprocess.run([exe,"export",retained.parent,WORK],check=True)
if __name__=="__main__":stage()
