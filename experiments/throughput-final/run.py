"""Launch a single disposable diagnostic lane inside the existing kill-on-close Job."""
import argparse
from datetime import datetime, timedelta, timezone
import os
import sys

from common import EXTERNAL, HERE, check_disk, write

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("mode", choices=("smoke", "panel", "proof-floor", "dense", "analysis","build","joint-oracle","correction"))
    args = cli.parse_args()
    assert __debug__ and args.job.isascii() and args.job.replace("-", "").isalnum()
    free = check_disk()
    home = EXTERNAL / args.job
    (home / "tmp").mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(HERE.with_name("throughput-1")))
    import tp1_entry
    import guard
    started = datetime.now(timezone(timedelta(hours=8)))
    os.environ.update(TP_FINAL_HOME=str(home), TMP=str(home / "tmp"), TEMP=str(home / "tmp"),
                      PYTHONDONTWRITEBYTECODE="1", FAST1_DEADLINE=(started+timedelta(minutes=18)).isoformat())
    write(home/"launch.json", dict(job=args.job, mode=args.mode, free=free, start=started.isoformat()))
    guard.HERE, guard.OUT, guard.RAW = HERE, home, home
    if args.mode=="build":
        from common import EXTERNAL
        previous=guard.win.resources
        def watch(path,gpu=False):
            sample=previous(path,gpu)
            size=sum(p.stat().st_size for p in EXTERNAL.rglob("*") if p.is_file())
            if size>900_000_000 or check_disk()<150_000_000_000:
                raise RuntimeError("stop isolated build at storage reserve")
            return dict(sample,review_bytes=size)
        guard.win.resources=watch
    module = {"proof-floor":"proof_floor","dense":"dense","analysis":"analyze","build":"build_oracle",
              "joint-oracle":"joint_oracle","correction":"correction"}.get(args.mode,"probe")
    raise SystemExit(guard.supervise(module, [args.mode] if module=="probe" else []))
