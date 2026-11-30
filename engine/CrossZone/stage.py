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
def stage(build=BUILD, relations=None):
    if relations is None:relations=compile_relations()
    src=build/"engine/src"
    old=HERE.parent/"EntityInput/stage.py"
    body=old.read_text(encoding="utf8").replace('OUT = WORLD / "rep2-build"',f'OUT = Path({str(build)!r})')
    exec(compile(body,str(old),"exec"),{"__file__":str(old)})
    for name,expected in json.loads((REPO/"experiments/m1-rep-2/identity.json").read_bytes())["asset_sha256"].items():
        assert digest((src/"entity_input"/name).read_bytes())==expected
    for module,source,files in [("entity_network",A,["prepare.rs","model.rs","mod.rs","reuse.rs"]),("cross_zone",HERE,["graph.rs","model.rs"])]:
        dst=src/module
        dst.mkdir(exist_ok=True)
        for file in files:shutil.copyfile(source/file,dst/file)
    for dst,asset,key in [(src/"entity_network",REPO/"experiments/m1-rep-3a/mechanisms.json","mechanism"),(src/"cross_zone",relations,"relations")]:
        data=asset.read_bytes().replace(b"\r\n",b"\n")
        (dst/asset.name).write_bytes(data)
        (dst/(key+".sha256")).write_bytes(digest(data).encode())
    (src/"cross_zone/mod.rs").write_text("pub mod graph; pub mod model;")
    with (src/"lib.rs").open("a") as f:f.write("\npub mod entity_network; pub mod cross_zone; #[cfg(feature=\"rep3-probe\")] pub mod rep3_witness;\n")
    snippets=[REPO/"engine/MechanismIR/common/fixture_engine.inc",REPO/"engine/EntityInput/fixtures.inc",A/"fixture.inc",HERE/"cards.inc"]
    (src/"rep3_witness.rs").write_text("use crate::{environment,public};\n"+"\n".join(p.read_text(encoding="utf8") for p in snippets),encoding="utf8")
    shutil.copyfile(A/"fixtures.rs",src/"bin/fixtures.rs")
    shutil.copyfile(HERE.parent/"Capacity/early_reward.rs",src/"bin/early_reward.rs")
    for f in ["probe.rs","collect.rs","witness.rs"]:shutil.copyfile(HERE/f,src/"bin"/f)
    with (build/"engine/Cargo.toml").open("a") as f:f.write('\n[features]\nrep3-probe=[]\n[[bin]]\nname="rep3b"\npath="src/bin/probe.rs"\nrequired-features=["rep3-probe"]\n')
if __name__=="__main__":stage()
