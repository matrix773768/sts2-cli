"""Assemble a rules-only build from the pinned checkout; never copy an upstream model."""
import gzip
import hashlib
import json
import argparse
import pathlib
import re
import shutil

parser = argparse.ArgumentParser()
parser.add_argument("source", type=pathlib.Path, help="spire-mentor root")
parser.add_argument("build", type=pathlib.Path, help="separate disposable Cargo workspace")
args = parser.parse_args()
upstream = args.source / "sts2-rs"
build = args.build
if upstream.resolve().is_relative_to(build.resolve()) or build.resolve().is_relative_to(upstream.resolve()):
    raise ValueError("Choose a separate build directory")
with gzip.open(pathlib.Path(__file__).with_name("source-blobs.json.gz"), "rt") as source_manifest:
    for path, expected in json.load(source_manifest).items():
        data = (args.source / path).read_bytes()
        identity = hashlib.sha1(b"blob " + str(len(data)).encode() + bytes([0]) + data).hexdigest()
        if identity != expected:
            raise ValueError(f"Frozen input mismatch: {path}")
build.mkdir(parents=True, exist_ok=True)
crates = ["sts2-core", "sts2-content", "sts2-srchash"]
manifest = (upstream / "Cargo.toml").read_text(encoding="utf8")
members = [f'"crates/{crate}"' for crate in crates] + ['"probe"']
manifest = re.sub(r"members = \[.*?\]", "members = [" + ", ".join(members) + "]", manifest, count=1, flags=re.S)
(build / "Cargo.toml").write_text(manifest, encoding="utf8")
for crate in crates:
    src = upstream / "crates" / crate
    dst = build / "crates" / crate
    shutil.copytree(src / "src", dst / "src", dirs_exist_ok=True)
    if (src / "build.rs").exists():
        shutil.copy2(src / "build.rs", dst)
    text = (src / "Cargo.toml").read_text(encoding="utf8")
    (dst / "Cargo.toml").write_text(re.sub(r"(?ms)^\[dev-dependencies\].*?(?=^\[|\Z)", "", text), encoding="utf8")
here = pathlib.Path(__file__).resolve().parent
shutil.copytree(here / "src", build / "probe/src", dirs_exist_ok=True)
shutil.copytree(here / "examples", build / "probe/examples", dirs_exist_ok=True)
shutil.copy2(here / "Cargo.toml", build / "probe")
shutil.copy2(upstream / "Cargo.lock", build)

# One opt-in observer at the pinned draw instruction. No suspension or mutation of engine state.
kernel = build / "crates/sts2-core/src/combat_loop.rs"
text = kernel.read_text(encoding="utf8")
anchor = "    let _moved = state.draw_into_hand(draw_count);"
assert text.count(anchor) == 1
text = text.replace(anchor, """    if state.round > 1 {
        INFRA_PRE_DRAW.with(|hook| {
            if let Some(observe) = hook.get() { observe(state, draw_count); }
        });
    }
""" + anchor)
text += """
thread_local! {
    pub static INFRA_PRE_DRAW: std::cell::Cell<Option<fn(&CombatState, i32)>> = const { std::cell::Cell::new(None) };
}
"""
kernel.write_text(text, encoding="utf8")
