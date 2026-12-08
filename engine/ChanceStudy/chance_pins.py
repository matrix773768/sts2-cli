"""Exercise both public pinned positions with the exact frozen conditional sampler."""
import os
import shutil
import subprocess

from chance_paths import BUILD, HERE, REPO, OUT, pin, save, sha


def main():
    work=BUILD/"pins"
    shutil.copytree(BUILD/"research",work)
    manifest=work/"Cargo.toml"
    with manifest.open("a",encoding="utf8") as handle:
        handle.write('\n[[bin]]\nname="rep18_pins"\npath="src/bin/check_pins.rs"\n')
    shutil.copyfile(HERE/"check_pins.rs",work/"src/bin/check_pins.rs")
    tools=REPO.parent/"infra3a-tools"
    bins=next((tools/"build-rustup/toolchains").glob("*/bin"))
    target=BUILD/"target"
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],
             CARGO_TARGET_DIR=str(target),CARGO_HOME=str(tools/"build-cargo"),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--locked","--release","-j","2",
                    "--bin","rep18_pins","--manifest-path",manifest],env=env,check=True)
    executable=target/"release/rep18_pins.exe"
    out=subprocess.check_output([executable],text=True)
    save(OUT/"pinned-regression.json",dict(binary=pin(executable),source=sha(HERE/"check_pins.rs"),output=out.strip()))
    print(out,flush=True)


if __name__ == "__main__":
    main()
