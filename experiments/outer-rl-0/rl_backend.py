"""Build only the opt-in outside callback on the sealed natural O96 collector."""
from pathlib import Path
import os
import shutil
import sys
from datetime import datetime, timezone
from hashlib import sha256

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("throughput-8")))
from tp8_build import ASSET, ROOT as TP8, open_pin, pin, read, save, once, compile_native

JOB = ASSET / "experiment-logs/outer-rl-0/20261211-2328"
POLICY = HERE.parents[1] / "configs/rep-battle-official.json"


def main():
    source = TP8 / "native-q8-final"
    index = read(HERE.with_name("throughput-8") / "external-index.json.gz")
    upstream = read(source / "artifact.json")
    assert pin(source / "artifact.json") in index
    for ref in (upstream["binary"], *upstream["source"]):
        open_pin(ref)
    for ref in (lambda p: [p["engine"], p["jb"], p["b40"], *p["outside"].values()])(read(POLICY)):
        open_pin(ref)
    assert shutil.disk_usage(ASSET).free >= 150_000_000_000 + 1_000_000_000
    JOB.mkdir(parents=True, exist_ok=False)
    save(JOB / "start.json", dict(start="2026-12-11T23:28:00+08:00", deadline="2026-12-12T07:28:00+08:00",
        id=JOB.name, base="3bbe465755ffcfb42fc76bbdba971826c3905ad1", pid=os.getpid(),
        reward="uniform no-Z", free_bytes=shutil.disk_usage(ASSET).free, policy=sha256(POLICY.read_bytes()).hexdigest()))
    tree = JOB / "source"
    shutil.copytree(source / "source", tree)
    path = tree / "src/bin/collect.rs"
    code = once(path.read_text("utf8"), "(!through_act2 || v.run.act==1) && ov_decision",
                '(job["outer_rl"]==true || !through_act2 || v.run.act==1) && ov_decision')
    code = once(code, '"decision":ov_decision,"step":steps}}).to_string()).await;',
        '"decision":ov_decision,"step":steps,"legal":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),"mask":v.masked}}).to_string()).await;')
    path.write_bytes(code.encode())
    binary = compile_native(tree / "Cargo.toml", "rep_tp8_pool", 4, JOB / "target")
    stock = read(ASSET / "experiment-logs/rep22-act2-0/native-v3/artifact.json")
    save(JOB / "backend.json", dict(collector=pin(binary), legacy=upstream["binary"],
        proof=stock["act2_proof"]["binary"], boundary=stock["binary"], parent=pin(source / "artifact.json"),
        wire=pin(path), built=datetime.now(timezone.utc).isoformat()))


if __name__ == "__main__":
    main()
