"""Build a small Rust/CPython projector with the workspace offline GNU linker."""
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import sysconfig
from datetime import datetime

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]
ASSET=WORK/"sts2-assets"
ROOT=ASSET/"experiment-logs/throughput-3"


def pin(path, root):
    return dict(path=path.relative_to(root).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)


def main():
    assert len(sys.argv)==2 and sys.argv[1].isascii() and sys.argv[1].replace("-", "").isalnum()
    assert shutil.disk_usage(ASSET).free >= 153_000_000_000
    out=ROOT/sys.argv[1]
    out.mkdir(parents=True,exist_ok=False)
    gcc,=sorted((WORK/"infra3a-tools/build-rustup/toolchains").glob("*/lib/rustlib/*/bin/self-contained/*gcc.exe"))
    rust,=sorted((WORK/"infra3a-tools/build-rustup/toolchains").glob("*/bin/rustc.exe"))
    source=HERE/"native/project.rs"
    artifact=out/("tp3_native"+sysconfig.get_config_var("EXT_SUFFIX"))
    lib=Path(sys.base_prefix)/"libs"
    assert sys.version_info[:2]==(3,10) and sys.maxsize>2**32
    flags=["--crate-name","tp3_native","--crate-type","cdylib","--edition","2021","-C","opt-level=3",
           "-C","panic=abort","-C",f"linker={gcc}","-C",f"link-arg={lib/'python310.lib'}",str(source),"-o",str(artifact)]
    version=subprocess.run([rust,"-Vv"],text=True,capture_output=True,check=True).stdout
    started=datetime.now().astimezone().isoformat()
    with (out/"compile.log").open("w",encoding="utf-8") as log:
        subprocess.run([rust,*flags],check=True,stdout=log,stderr=subprocess.STDOUT)
    manifest=dict(binary=pin(artifact,ASSET),source=pin(source,WORK),flags=flags,compiler=version,
                  python=platform.python_version(),started=started,finished=datetime.now().astimezone().isoformat())
    (out/"artifact.json").write_text(json.dumps(manifest,ensure_ascii=False),encoding="utf-8")
    print(manifest["binary"],flush=True)


if __name__=="__main__":
    main()
