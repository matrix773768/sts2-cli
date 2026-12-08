"""Add a one-action quote protocol to the attested cached collector."""
import os
import shutil
import subprocess
import sys

from paths2 import BUILD, HERE, OUT, PREVIOUS, REPO, open_pin, pin, read, save, sha
from chance_build import change


def collector(text):
    text = change(text, '            if choices.len()>=2{\n', '''            if choices.is_empty() && practice && sampled.is_none() &&
                (job["first_probe"]==true || (job["first_live"]==true && legal>1)) {
                let probe=job["first_probe"]==true;
                let choice=first_action_request(a,f,r,net,job,&d,v,baseline,&ranked,&decisions,&log,probe);
                if !probe && choice != baseline {
                    native=choice;
                    log["first_override"]=json!(choice);
                }
            }
            if choices.len()>=2{
''')
    return text+"\n"+(HERE/"first_action.rs").read_text("utf8")


def main():
    revision = sys.argv[1] if len(sys.argv) > 1 else "1"
    assert revision.isdigit()
    prior = read(PREVIOUS/"build.json")
    root = open_pin(prior["source"]).parents[2]
    open_pin(prior["environment"])
    destination = BUILD/f"source-r{revision}"
    binary = f"rep18_chance2_r{revision}"
    shutil.copytree(root, destination)
    file = destination/"src/bin/collect.rs"
    file.write_bytes(collector(file.read_text("utf8")).encode("utf8"))
    manifest = destination/"Cargo.toml"
    original_name = open_pin(prior["binary"]).stem
    manifest.write_bytes(change(manifest.read_text("utf8"), f'name="{original_name}"', f'name="{binary}"').encode())
    tools = REPO.parent/"infra3a-tools"
    bins = next((tools/"build-rustup/toolchains").glob("*/bin"))
    target = BUILD/"target"
    environment = dict(os.environ, PATH=str(bins)+os.pathsep+os.environ["PATH"],
                       CARGO_TARGET_DIR=str(target), CARGO_HOME=str(tools/"build-cargo"),
                       CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe", "--config", tools/"local.toml", "build", "--offline", "--locked",
                    "--release", "-j", "4", "--features", "rep3-probe", "--bin", binary,
                    "--manifest-path", manifest], env=environment, check=True)
    save(OUT/f"build-r{revision}.json", dict(binary=pin(target/"release"/f"{binary}.exe"),
          source=pin(file), parent=prior, recipe=sha(HERE/"build2.py"), protocol=sha(HERE/"first_action.rs")))


if __name__ == "__main__":
    main()
