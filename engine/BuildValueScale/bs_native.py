"""Add an enemy-identity evidence hook to both certified standard battle programs."""
import shutil
import sys

from bs_paths import BUILD, HERE, OUT, OV, open_pin, pin, read, save, sha
from build21 import change, compile_native


def patch_collect(text, role):
    if role == "collector":
        anchor = '            episode["outer_root"]=outer_root;'
        return change(text, anchor, '''            if job["outer_query"]["bs_progress"]==true && episode["status"]=="Death" {
                episode["bs_remaining"]=spire_engine::bs_progress::remaining(d.environment(), &outer_root["bs_roster"]);
            }
''' + anchor)
    anchor = '                    replay["outer_after"]=spire_engine::outer_build::inventory(d.environment(),&end);'
    return change(text, anchor, anchor + '''
                    if job["outer_query"]["bs_progress"]==true && replay["win"]==false {
                        replay["bs_remaining"]=spire_engine::bs_progress::remaining(d.environment(), &replay["outer_root"]["bs_roster"]);
                    }
''')


def patch_entry(text):
    anchor = '''    let root=json!({"entry_hp":start_hp,"source":inventory(original,&frame),"entered":inventory(driver.environment(),&start),
        "initial":public_frame(&start),"encounter":enc.id,"room":driver.environment().encounter().unwrap().1});'''
    return change(text, anchor, anchor.replace("let root=", "let mut root=")+'''
    if q["bs_progress"]==true {
        if root["room"]!="Boss" {return Err("progress_requires_boss");}
        root["bs_roster"]=crate::bs_progress::opening(driver.environment());
    }''')


def build(role):
    upstream = read(OV / f"native-{role}.json")
    source = open_pin(upstream["source"]).parents[2]
    attempt = 1
    while (root := BUILD / f"{role}-{attempt}").exists():
        attempt += 1
    shutil.copytree(source, root)
    name = f"rep20_bs_{role}"
    cargo = root / "Cargo.toml"
    cargo.write_text(change(cargo.read_text("utf8"), f'name="rep20_ov_{role}"', f'name="{name}"'), "utf8")
    collector = root / "src/bin/collect.rs"
    collector.write_text(patch_collect(collector.read_text("utf8"), role), "utf8")
    entry = root / "src/outer_build.rs"
    entry.write_text(patch_entry(entry.read_text("utf8")), "utf8")
    with (root / "src/lib.rs").open("ab") as stream:
        stream.write(b"\npub mod bs_progress;\n")
    module = root / "src/bs_progress.rs"
    shutil.copyfile(HERE / "bs_progress.rs", module)
    binary = compile_native(cargo, name, 4, BUILD / f"target-{role}-{attempt}")
    save(OUT / f"native-{role}.json", dict(binary=pin(binary), source=pin(collector), entry=pin(entry),
        progress=pin(module), cargo=pin(cargo), prior=upstream["binary"], recipe=sha(HERE / "bs_native.py")))


if __name__ == "__main__":
    build(sys.argv[1])
