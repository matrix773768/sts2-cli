"""Use a separate probe checkout and the frozen offline cargo dependencies."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
REP=HERE.parents[1]
W=REP.parent
BUILD=W/"rep3a-build"
ENGINE=BUILD/"engine"
OUT=REP/"experiments/m1-rep-3a"
def run(*cmd):
    subprocess.run(cmd,check=True)
def stage():
    run(sys.executable,"-B",HERE/"compile.py")
    # REP-2 generator, redirected to a dedicated scratch path.
    stage2=REP/"engine/EntityInput/stage.py"
    body=stage2.read_text(encoding="utf8").replace('OUT = WORLD / "rep2-build"','OUT = WORLD / "rep3a-build"')
    exec(compile(body,str(stage2),"exec"),{"__file__":str(stage2)})
    src=ENGINE/"src"
    for filename, expected in json.loads((REP/"experiments/m1-rep-2/identity.json").read_bytes())["asset_sha256"].items():
        assert hashlib.sha256((src/"entity_input"/filename).read_bytes()).hexdigest()==expected,filename
    module=src/"entity_network"
    module.mkdir(exist_ok=True)
    for fname in ["prepare.rs","model.rs","mod.rs","reuse.rs"]:
        shutil.copyfile(HERE/fname,module/fname)
    compiled=(OUT/"mechanisms.json").read_bytes()
    (module/"mechanisms.json").write_bytes(compiled)
    (module/"mechanism.sha256").write_bytes(hashlib.sha256(compiled).hexdigest().encode())
    for fname in ["probe.rs","fixtures.rs"]:
        shutil.copyfile(HERE/fname,src/"bin"/fname)
    (src/"rep3_witness.rs").write_text("use crate::{environment,public};\n"+(REP/"engine/MechanismIR/common/fixture_engine.inc").read_text(encoding="utf8")+(REP/"engine/EntityInput/fixtures.inc").read_text(encoding="utf8")+(HERE/"fixture.inc").read_text(encoding="utf8"),encoding="utf8")
    with (src/"lib.rs").open("a") as f:f.write('\npub mod entity_network;\n#[cfg(feature="rep3-probe")] pub mod rep3_witness;\n')
    with (ENGINE/"Cargo.toml").open("a") as f:f.write('\n[features]\nrep3-probe=[]\n[[bin]]\nname="rep3a"\npath="src/bin/probe.rs"\nrequired-features=["rep3-probe"]\n')
    run("cargo","--config",str(W/"infra3a-tools/local.toml"),"build","--offline","--release","--features","rep3-probe","--bin","rep3a","--manifest-path",str(ENGINE/"Cargo.toml"))
if __name__=="__main__":
    stage()
