"""Assemble the pinned rules and the local engine in a fresh Cargo workspace."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil

from patch_chance import install as patch_chance, replace_once

HERE = Path(__file__).resolve().parent
CRATES = ("sts2-core", "sts2-content", "sts2-srchash")


def prepare(source, build):
    source = source.resolve()
    build = build.resolve()
    if build.exists() or build.is_relative_to(source) or build.is_relative_to(HERE):
        raise ValueError("Use a fresh directory outside the source and engine")
    with gzip.open(HERE / "source-blobs.json.gz", "rt") as stream:
        manifest = json.load(stream)
    for path, expected in manifest.items():
        data = (source / path).read_bytes()
        header = b"blob " + str(len(data)).encode() + b"\0"
        if hashlib.sha1(header + data).hexdigest() != expected:
            raise ValueError(f"Frozen input mismatch: {path}")
    build.mkdir(parents=True)
    # Copy only the attested files, including rule catalogs used at compile time.
    for path in manifest:
        dest = build / Path(path).relative_to("sts2-rs")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / path, dest)
    workspace = build / "Cargo.toml"
    text = workspace.read_text(encoding="utf8")
    members = [f'"crates/{name}"' for name in CRATES] + ['"spire-engine"']
    workspace.write_text(re.sub(r"members = \[.*?\]", "members = [" + ", ".join(members) + "]",
                                text, count=1, flags=re.S), encoding="utf8")
    for name in CRATES:
        cargo = build / "crates" / name / "Cargo.toml"
        text = cargo.read_text(encoding="utf8")
        cargo.write_text(re.sub(r"(?ms)^\[dev-dependencies\].*?(?=^\[|\Z)", "", text), encoding="utf8")
    shutil.copytree(HERE / "src", build / "spire-engine/src")
    shutil.copy2(HERE / "Cargo.toml", build / "spire-engine")
    shutil.copy2(HERE / "Cargo.lock", build)
    notices = ["LICENSE", "NOTICE", "PROVENANCE.md"]
    if (source / "sts2-rs/LICENSE").is_file():
        notices.append("sts2-rs/LICENSE")
    for path in notices:
        target = build / "upstream-notices" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / path, target)
    kernel = build / "crates/sts2-core/src/combat_loop.rs"
    anchor = "    let _moved = state.draw_into_hand(draw_count);"
    replace_once(kernel, anchor, (HERE / "pre_draw.rs.inc").read_text(encoding="utf8") + "\n" + anchor)
    with (build / "crates/sts2-core/src/run_manager.rs").open("a", encoding="utf8") as out:
        out.write("\n" + (HERE / "shop.rs.inc").read_text(encoding="utf8"))
    patch_chance(build)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("build", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.build)
