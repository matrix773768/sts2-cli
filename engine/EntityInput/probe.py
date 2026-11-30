"""Build and run native witnesses, frozen policy, and paired release measurements."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REP=HERE.parents[1]
W=REP.parent
EXP=REP/"experiments"
BUILD=W/"rep2-build"
LIB=BUILD/"engine"
BIN=LIB/"src/bin"
IR=REP/"engine/MechanismIR"
OUT=EXP/"m1-rep-2"
OUT.mkdir(exist_ok=True)
def read(p): return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):p.write_bytes((json.dumps(obj,indent=2,ensure_ascii=False)+"\n").encode())
def run(args,**kwargs):return subprocess.run(args,check=True,**kwargs)
assets=LIB/"src/entity_input"
# Test-only capability: the public build does not compile this module.
lib=LIB/"src/lib.rs"
flag='#[cfg(feature="rep2-witness")]'
if flag not in lib.read_text():
    with lib.open("a") as f:f.write(flag+' pub mod rep2_witness;\n'+flag+' pub use rep2_witness::rep1_preview_panel;\n')
    with (LIB/"Cargo.toml").open("a") as f:f.write('\n[features]\nrep2-witness=[]\n[dependencies.smallvec]\nversion="1"\n')
    with (LIB/"Cargo.toml").open("a") as f:
        for name in ("rep2_rules","rep2_probe"):
            f.write(f'\n[[bin]]\nname="{name}"\npath="src/bin/{name}.rs"\nrequired-features=["rep2-witness"]\n')
(LIB/"src/rep2_witness.rs").write_text("use crate::{environment,public};\n"+(IR/"common/fixture_engine.inc").read_text()+(HERE/"fixtures.inc").read_text())
with lib.open("a") as f:
    if 'pub use rep2_witness::rep1_fixture_board;' not in lib.read_text():f.write(flag+' pub use rep2_witness::rep1_fixture_board;\n')
meter=(IR/"bench.rs").read_text().replace("struct Meter;","struct Meter;\nstatic FREED: AtomicU64 = AtomicU64::new(0);")
meter=meter.replace("System.dealloc(p, l)","if COUNT.load(Relaxed) { FREED.fetch_add(l.size() as u64, Relaxed); }\n        System.dealloc(p, l)")
(BIN/"bench.rs").write_text(meter)
shutil.copyfile(IR/"common/online.rs",BIN/"online.rs")
run([sys.executable,str(IR/"split_baseline.py"),str(BIN/"fw4_features.inc")])
run([sys.executable,str(IR/"fixtures.py"),str(W/"fw5-build"),str(BIN/"rep2_rules.rs"),str(IR/"common/witnesses.inc")])
old=(IR/"common/rep1_bench.rs").read_text()
(BIN/"rep1_action.inc").write_text(old[old.index("    fn common_action("):old.index("    fn sample(")])
policy=(BIN/"fw5.rs").read_text()
(BIN/"net.inc").write_text(policy[policy.index("const H:"):policy.index("#[derive(Deserialize)]")])
for name in ("checks.inc","perf.inc","collector.inc"):
    shutil.copyfile(HERE/name,BIN/name)
shutil.copyfile(HERE/"probe.rs",BIN/"rep2_probe.rs")
run(["cargo","--config",str(W/"infra3a-tools/local.toml"),"build","--release","--offline","--manifest-path",str(LIB/"Cargo.toml"),"--features","rep2-witness","--bin","rep2_rules","--bin","rep2_probe"])
release=Path(os.environ["CARGO_TARGET_DIR"])/"release"
scratch=BUILD/"inherited"
tmp=scratch/"experiments/m1-rep-1";tmp.mkdir(parents=True,exist_ok=True)
(tmp.parent/"m1-rep-0").mkdir(exist_ok=True)
shutil.copyfile(EXP/"m1-rep-0/static.json",tmp.parent/"m1-rep-0/static.json")
shutil.copyfile(EXP/"m1-rep-1/common.json",tmp/"common.json")
run([str(release/"rep2_rules.exe"),str(W/"fw5-build"),str(tmp)])
assert read(tmp/"verification.json")==read(EXP/"m1-rep-1/verification.json")["passed"]
audit=scratch/"engine/MechanismIR/common/check.py"
audit.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile(IR/"common/check.py",audit)
for name in ("coverage.json","evidence.json.gz","performance.json"):
    shutil.copyfile(EXP/"m1-rep-1"/name,tmp/name)
shutil.copyfile(EXP/"m1-rep-0/verification.json",tmp.parent/"m1-rep-0/verification.json")
run([sys.executable,"-B",str(audit)])
inherited=read(tmp/"verification.json")
assert inherited==read(EXP/"m1-rep-1/verification.json")
exe=W/"fw5-build/target/release/fw5.exe"
weights=W/"fw5-work/A/deploy.f32"
assert sha(exe)==read(EXP/"m1-core-fw5/runtime.json")["fw5.exe"]
assert sha(weights)=="6f27cb0cd8755593ae66207d9c63ef0fbd9937730f91d46962a6cf1264d174f3"
jobs=[dict(seed=seed,rng=seed,task="A",mode="greedy",prefix=[],contract="repair") for seed in (84400461,84400462,84400463)]
write(BUILD/"jobs.json",jobs)
p=run([str(exe),str(weights),str(BUILD/"jobs.json"),str(BUILD/"policy-unused.bin")],stdout=subprocess.PIPE)
policy=[json.loads(s) for s in p.stdout.splitlines()]
assert len(policy)==3 and all(d["status"]=="Death" for d in policy)
write(BUILD/"policy.json",policy)
run([str(release/"rep2_probe.exe"),str(EXP),str(BUILD/"policy.json"),str(weights)])
for name in ("forms.json","symbols.json","enemies.json"):
    shutil.copyfile(assets/name,OUT/name)
write(OUT/"identity.json",dict(schema="rep/entities-2.0",source=read(EXP/"m1-rep-0/panel.json")["source"],
    fw5_executable=sha(exe),fw5_a_weights=sha(weights),asset_sha256={p:sha(assets/p) for p in ("symbols.json","forms.json","enemies.json","common.json","static.json","schema.json")},
    inherited_rules=inherited["passed"],inherited_assertions=inherited["typed_assertions"],
    policy=[{k:d[k] for k in ("seed","status","actions","counts","floor","masked","cycles","worker_s")} for d in policy]))
