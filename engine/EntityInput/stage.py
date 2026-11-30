"""Build an isolated library from the pinned FW5 inputs. Never edit the rule tree."""
import gzip
import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
WORLD = REPO.parent
FW = WORLD / "fw5-build"
OUT = WORLD / "rep2-build"
LIB = OUT / "engine"
DST = LIB / "src/entity_input"
EXP = REPO / "experiments"
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes())

def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

sources = load(EXP/"m1-rep-0/sources.json.gz")
for path, expected in sources["files"].items():
    assert digest(FW/path) == expected, path
for path, expected in load(EXP/"m1-core-fw5/runtime.json").items():
    if path.startswith("src/"):
        assert digest(FW/"spire-engine"/path) == expected, path
DST.mkdir(parents=True, exist_ok=True)
shutil.copytree(FW/"spire-engine/src", LIB/"src", dirs_exist_ok=True)
for name in ("mod.rs","frame.rs","encode.rs","actions.rs"):
    shutil.copyfile(HERE/name, DST/name)
for source in (EXP/"m1-rep-1/common.json", EXP/"m1-rep-0/static.json", HERE/"schema.json"):
    (DST/source.name).write_bytes(source.read_bytes().replace(b"\r\n",b"\n"))
assert digest(DST/"common.json")==load(EXP/"m1-rep-1/verification.json")["common_sha256"]
# Fixed vocab from enum variants in the frozen core and the catalog, with exact UTF-8 escape.
words = {"None","Some","Hand","Discard","Draw","Play","Exhaust"}
for p in (FW/"crates/sts2-core/src").rglob("*.rs"):
    for block in re.findall(r'(?m)^pub enum \w+[^\n]*\{\n(.*?)^\}',p.read_text(encoding="utf8"),re.S):
        words.update(re.findall(r'(?m)^    ([A-Z]\w*)\b',block))
catalog=load(EXP/"m1-rep-0/catalog.json")
forms={}
for name, item in catalog["cards"].items():
    forms[name]=item["forms"]
    words.add(name)
    for f in item["forms"]:
        if f:
            words.update(v for v in f.values() if isinstance(v,str))
species = set().union(*load(EXP/"m1-core-d11/evidence/rule-audit.json")["species"].values())
monster_names = re.findall(r'MonsterKind::(\w+) => "(\w+)"', (FW/"crates/sts2-core/src/monsters.rs").read_text(encoding="utf8"))
debug_name = lambda public: f'MonsterId("{public}")'
words.update(debug_name(public) for _, public in monster_names)
words.update("Some("+k+")" for k in list(words))
atoms = {s:i for i,s in enumerate(sorted(words))}
(DST/"symbols.json").write_text(json.dumps(list(atoms),separators=(",",":")),encoding="utf8")
enemy_refs = {atoms[debug_name(public)]:atoms[name] for name,public in monster_names if name in species}
assert len(enemy_refs)==len(species)
(DST/"enemies.json").write_text(json.dumps(enemy_refs),encoding="utf8")
fields=load(HERE/"schema.json")["form_columns"].split()
def packed(form):
    if not form:
        return None
    return [atoms[form[k[:-1]]] if k.endswith("@") else int(form[k]) for k in fields]
card_names=sorted(load(DST/"static.json")["cards"])
(DST/"forms.json").write_text(json.dumps([[packed(f) for f in forms.get(k,[])] for k in card_names],separators=(",",":")),encoding="utf8")
# Use the original three audited preview implementations from the shared module.
online=(REPO/"engine/MechanismIR/common/online.rs").read_text(encoding="utf8")
online=online.replace("spire_engine::public","crate::public")
(DST/"online.rs").write_text(online,encoding="utf8")
pub=LIB/"src/public.rs"
s=pub.read_text(encoding="utf8")
head="pub(crate) fn from_run(r: &RunManager) -> Self {"
s=replace(s,head,head+" Self::project_run(r, true) }\n    pub(crate) fn project_run(r: &RunManager, include_map: bool) -> Self {")
s=replace(s,"map: s\n","map: if !include_map { vec![] } else { s\n")
s=replace(s,".collect(),\n            route:",".collect() },\n            route:")
pub.write_text(s,encoding="utf8")
env=LIB/"src/environment.rs"
s=env.read_text(encoding="utf8")
start=s.index("        if self.rm.phase() == Phase::Event")
s=s[:start]+"""        self.apply_public_action(action, obs.combat.as_ref())
    }
    pub(crate) fn apply_public_action(&mut self, action: RunAction, board: Option<&Board>) -> Result<(),Outcome> {
"""+s[start:]
s=replace(s,"obs.combat\n                                .as_ref()", "board")
env.write_text(s,encoding="utf8")
nav=(FW/"spire-engine/src/bin/fw4_rest.inc").read_text(encoding="utf8")
nav=nav.replace("#[derive(Default)]","#[derive(Clone,Default)]")
nav=nav.replace("use spire_engine::environment::Observation;","use super::frame::{Frame as Observation, Map};\nuse std::sync::Arc;").replace("spire_engine::public","crate::public")
nav=nav.replace("RunFacts, Vec<String>","RunFacts, Vec<RunAction>, Arc<Map>").replace("o.menu.clone())","o.menu.clone(), o.map.clone())").replace("self.1 == o.menu","self.1 == o.menu && self.2 == o.map")
(DST/"navigation.rs").write_text(nav,encoding="utf8")
with (LIB/"src/lib.rs").open("a",encoding="utf8") as f:
    f.write("\npub mod entity_input;\n")
shutil.copyfile(HERE/"example.rs",LIB/"src/bin/rep2_read.rs")
(LIB/"Cargo.toml").write_text(f'''[package]
name="spire-engine"
version="0.1.0"
edition="2021"
autobins=false
[[bin]]
name="rep2_read"
path="src/bin/rep2_read.rs"
[dependencies]
sts2-core={{path="{(FW/'crates/sts2-core').as_posix()}"}}
sts2-content={{path="{(FW/'crates/sts2-content').as_posix()}"}}
serde={{version="1",features=["derive"]}}
serde_json="1"
rand="0.8"
[profile.release]
opt-level=2
codegen-units=16
''',encoding="utf8")
