"""Run non-campaign components with the same kill-on-close and storage protection."""
from argparse import ArgumentParser
from datetime import datetime
from time import monotonic
import os
import shutil
import sys

from state import ASSET, CAP, FLOOR, HERE, ROOT, WARNING, WORK_END, now, save
from monitoring import SystemMonitor
import guard


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("module", choices=("build", "faults", "inference_bench", "freeze_holdout", "audit", "natural"))
    parser.add_argument("--deadline", type=datetime.fromisoformat, default=WORK_END)
    end = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    args = parser.parse_args(sys.argv[1:end])
    assert args.job.isascii() and args.job.replace("-", "").isalnum()
    assert now() < args.deadline <= WORK_END
    free = shutil.disk_usage(ASSET).free
    assert free >= FLOOR
    if free < WARNING:
        print("C drive warning band, keep the existing workload scale", flush=True)
    folder = ROOT / args.job
    scratch = folder / "tmp"
    scratch.mkdir(parents=True, exist_ok=False)
    os.environ.update(THROUGHPUT_OUTPUT=str(folder), FAST1_DEADLINE=args.deadline.isoformat(),
                      TMP=str(scratch), TEMP=str(scratch), PYTHONDONTWRITEBYTECODE="1")
    guard.HERE, guard.OUT, guard.RAW = HERE, folder, folder
    save(folder/"launch.json",dict(job=args.job,module=args.module,deadline=args.deadline.isoformat(),
         start=now().isoformat(),free=free, supervisor=guard.win.process_identity(os.getpid())))
    monitor = SystemMonitor()
    save(folder/"environment.json",monitor.inventory())
    gpu_probe = args.module=="inference_bench" and "cuda" in sys.argv[end+1:]
    original_resources = guard.win.resources
    last_scan = -60.0
    size = 0

    def resources(path, gpu=False):
        nonlocal size, last_scan
        if monotonic()-last_scan >= 60:
            size = 0
            for entry in ROOT.rglob("*"):
                try:
                    if entry.is_file():
                        size += entry.stat().st_size
                except FileNotFoundError:
                    continue
            last_scan = monotonic()
        values = monitor.sample()
        values["tree_bytes"] = size
        if gpu_probe:
            gpu_stats=original_resources(path,gpu=True)
            values.update({key:gpu_stats[key] for key in ("gpus","gpu_available")})
        if values["free_bytes"] < FLOOR or size > CAP-250_000_000:
            save(folder/"stop.json",dict(free=values["free_bytes"],tree_bytes=size,time=now().isoformat()))
            raise OSError("THROUGHPUT-4 storage stop")
        return values

    guard.win.resources = resources
    try:
        return guard.supervise(args.module, sys.argv[end+1:])
    finally:
        monitor.close()


if __name__ == "__main__":
    raise SystemExit(main())
