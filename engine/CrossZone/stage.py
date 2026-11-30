import hashlib
import json
import shutil
from pathlib import Path
from compile import compile_relations

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
WORLD=REPO.parent
BUILD=WORLD/"rep3b-build"
SRC=BUILD/"engine/src"
A=HERE.parent/"EntityNetwork"
def digest(data):return hashlib.sha256(data).hexdigest()
def stage():
    relations=compile_relations()
    old=HERE.parent/"EntityInput/stage.py"
    body=old.read_text(encoding="utf8").replace('OUT = WORLD / "rep2-build"','OUT = WORLD / "rep3b-build"')
    exec(compile(body,str(old),"exec"),{"__file__":str(old)})
    for name,expected in json.loads((REPO/"experiments/m1-rep-2/identity.json").read_bytes())["asset_sha256"].items():
        assert digest((SRC/"entity_input"/name).read_bytes())==expected
    for module,source,files in [("entity_network",A,["prepare.rs","model.rs","mod.rs"]),("cross_zone",HERE,["graph.rs","model.rs"])]:
        dst=SRC/module
        dst.mkdir(exist_ok=True)
        for file in files:shutil.copyfile(source/file,dst/file)
    for dst,asset,key in [(SRC/"entity_network",REPO/"experiments/m1-rep-3a/mechanisms.json","mechanism"),(SRC/"cross_zone",relations,"relations")]:
        data=asset.read_bytes().replace(b"\r\n",b"\n")
        (dst/asset.name).write_bytes(data)
        (dst/(key+".sha256")).write_bytes(digest(data).encode())
    (SRC/"cross_zone/mod.rs").write_text("pub mod graph; pub mod model;")
    with (SRC/"lib.rs").open("a") as f:f.write("\npub mod entity_network; pub mod cross_zone; #[cfg(feature=\"rep3-probe\")] pub mod rep3_witness;\n")
    snippets=[REPO/"engine/MechanismIR/common/fixture_engine.inc",REPO/"engine/EntityInput/fixtures.inc",A/"fixture.inc",HERE/"cards.inc"]
    (SRC/"rep3_witness.rs").write_text("use crate::{environment,public};\n"+"\n".join(p.read_text(encoding="utf8") for p in snippets),encoding="utf8")
    shutil.copyfile(A/"fixtures.rs",SRC/"bin/fixtures.rs")
    for f in ["probe.rs","collect.rs","witness.rs"]:shutil.copyfile(HERE/f,SRC/"bin"/f)
    with (BUILD/"engine/Cargo.toml").open("a") as f:f.write('\n[features]\nrep3-probe=[]\n[[bin]]\nname="rep3b"\npath="src/bin/probe.rs"\nrequired-features=["rep3-probe"]\n')
if __name__=="__main__":stage()
