"""Own isolated read-only monitoring and full-proof benchmark Jobs."""
from argparse import ArgumentParser
import ctypes
from datetime import datetime
import os
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "experiments/throughput-1"))
from tp1_entry import ASSET, POLICY, PREVIOUS as TP0, RANK1, ROOT as TP1, open_pin, pin, read, save, sha

ROOT = ASSET / "experiment-logs/throughput-1.1"
BASE = "2d53f4fda17efdd079d7d66a96adeb3d59888111"
START = "2026-12-10T19:12:09+08:00"
DEADLINE = "2026-12-10T20:42:09+08:00"
FLOOR = 150_000_000_000
WARNING = 180_000_000_000
CAP = 5_000_000_000


def output():
    return Path(os.environ["THROUGHPUT_OUTPUT"])


def tree_size():
    total = 0
    for folder, _, files in os.walk(ROOT, followlinks=False):
        for file in files:
            try:
                total += (Path(folder) / file).stat().st_size
            except FileNotFoundError:
                continue
    return total


def disk_admits():
    return not (output() / "stop.json").exists() and shutil.disk_usage(ROOT).free >= FLOOR


def main():
    assert __debug__, "FULL integrity assertions must be enabled"
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("module", choices=("freeze_inventory", "campaign", "probes", "summarize", "historical_proofs"))
    cli.add_argument("--deadline", default=DEADLINE)
    sep = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    args = cli.parse_args(sys.argv[1:sep])
    assert args.job.isascii() and args.job.replace("-", "").isalnum()
    deadline = datetime.fromisoformat(args.deadline)
    assert deadline.tzinfo and deadline > datetime.now(deadline.tzinfo)
    free = shutil.disk_usage(ASSET).free
    assert free >= FLOOR + CAP
    if free < WARNING:
        print("C volume below warning threshold; keep frozen scale", flush=True)
    run = ROOT / args.job
    scratch = run / "tmp"
    scratch.mkdir(parents=True, exist_ok=False)
    os.environ.update(THROUGHPUT_OUTPUT=str(run), FAST1_DEADLINE=args.deadline,
                      TMP=str(scratch), TEMP=str(scratch), PYTHONDONTWRITEBYTECODE="1")
    import guard
    from monitoring import SystemMonitor
    guard.HERE, guard.OUT, guard.RAW = HERE, run, run
    monitor = SystemMonitor()
    save(run / "environment.json",monitor.inventory())
    save(run / "launch.json",dict(job=args.job, args=sys.argv[1:], start=datetime.now(deadline.tzinfo).isoformat(),
                                  supervisor=guard.win.process_identity(os.getpid()), free=free))

    class BasicAndIO(ctypes.Structure):
        _fields_ = [("basic", guard.win.JobAccounting), ("io", ctypes.c_uint64 * 6)]

    account = guard.account
    last_io = {}

    def accounted(job=None):
        result = account(job)
        if job:
            value = BasicAndIO()
            guard.win.checked(guard.win.query_job(job, 8, ctypes.byref(value), ctypes.sizeof(value), None))
            last_io.update(zip(("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes"),
                               value.io, strict=True))
        return result

    size_checked = 0.0
    measured_size = 0

    def resources(path, gpu=False):
        nonlocal size_checked, measured_size
        now = time.monotonic()
        scan_ns=0
        if now-size_checked >= 60:
            scan_start=time.perf_counter_ns()
            measured_size = tree_size()
            scan_ns=time.perf_counter_ns()-scan_start
            size_checked = now
        values = monitor.sample()
        values["tree_bytes"] = measured_size
        values["tree_scan_ns"] = scan_ns
        if (values["free_bytes"] < FLOOR or measured_size >= CAP-100_000_000) and not (run/"stop.json").exists():
            save(run/"stop.json",dict(free=values["free_bytes"], tree_bytes=measured_size))
        return values

    guard.account, guard.win.resources = accounted, resources
    try:
        result = guard.supervise(args.module, sys.argv[sep+1:])
    finally:
        monitor.close()
    save(run/"job-io.json",last_io)
    raise SystemExit(result)


if __name__ == "__main__":
    main()
