"""Install the separate research binary in an independently prepared CORE-L0 build."""
import hashlib
import shutil
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
build=Path(sys.argv[1]).resolve()
src=build/"spire-engine/src"
frozen=here.parents[2]/"sts2-infra3b/engine/SpireEngine/src"
for path in ("public.rs","environment.rs","battle.rs"):
    assert (src/path).read_bytes()==(frozen/path).read_bytes()
for file in ("encode.rs","network.rs"):
    assert (src/"bin/l0"/file).read_bytes()==(here.parents[1]/"engine/CoreL0"/file).read_bytes()
# Expose precisely the existing whitelisted public projection in the isolated build.
lib=src/"lib.rs"
base=(frozen/"lib.rs").read_text()
patched=base+'\npub fn l01_board(s: &sts2_core::CombatState) -> public::Board { public::board(s) }\n'
patched += 'pub fn l01_run(r: &sts2_core::run_manager::RunManager) -> public::RunFacts { public::RunFacts::from_run(r) }\n'
assert lib.read_text() in (base,patched)
lib.write_text(patched)
shutil.copyfile(here/"synthetic.rs",src/"bin/synthetic.rs")
