"""Run one immutable THROUGHPUT-1 job with Windows process-tree accounting."""
from argparse import ArgumentParser
import ctypes
from datetime import datetime
import os
from pathlib import Path
import shutil
import sys


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), *[str(REPO / "experiments" / name) for name in
                            ("baseline-audit-0", "m1-rep-23-rank-0", "throughput-0")]]
from audit_entry import ASSET, POLICY, RANK1, open_pin, pin, read, save, sha

BASE = "ae9af7ef13af4b68d0c59721ebad80111f3ccbcd"
ROOT = ASSET / "experiment-logs/throughput-1"
PREVIOUS = ROOT.with_name("throughput-0")
START = "2026-12-10T18:13:29+08:00"
DEADLINE = "2026-12-10T19:43:29+08:00"
FLOOR = 150_000_000_000
WARNING = 180_000_000_000


def output():
    return Path(os.environ["THROUGHPUT_OUTPUT"])


def size():
    total = 0
    for path, _, files in os.walk(ROOT, followlinks=False):
        for name in files:
            try:
                total += (Path(path) / name).stat().st_size
            except FileNotFoundError:
                continue
    return total


def main():
    assert __debug__, "FULL integrity assertions are required"
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("id")
    cli.add_argument("module", choices=("build", "bench", "faults", "organize", "o96_build"))
    cli.add_argument("--deadline", default=DEADLINE)
    cut = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    args = cli.parse_args(sys.argv[1:cut])
    assert args.id.isascii() and args.id.replace("-", "").isalnum()
    deadline = datetime.fromisoformat(args.deadline)
    assert deadline.tzinfo and datetime.now(deadline.tzinfo) < deadline
    free = shutil.disk_usage(ASSET).free
    assert free >= FLOOR + 5_000_000_000, free
    if free < WARNING:
        print("Disk warning; keeping the existing workload ceiling", flush=True)
    folder = ROOT / args.id
    tmp = folder / "tmp"
    tmp.mkdir(parents=True, exist_ok=False)
    os.environ.update(THROUGHPUT_OUTPUT=str(folder), FAST1_DEADLINE=args.deadline,
                      TMP=str(tmp), TEMP=str(tmp), PYTHONDONTWRITEBYTECODE="1")
    import guard
    save(folder / "launch.json", dict(id=args.id, args=sys.argv[1:], supervisor_pid=os.getpid(),
                                     supervisor=guard.win.process_identity(os.getpid()),
                                     start=datetime.now(deadline.tzinfo).isoformat(), free=free))
    guard.HERE, guard.OUT, guard.RAW = HERE, folder, folder

    class BasicAndIO(ctypes.Structure):
        _fields_ = [("basic", guard.win.JobAccounting), ("io", ctypes.c_uint64 * 6)]

    account = guard.account
    last_io = {}

    def accounted(job=None):
        current = account(job)
        if job:
            stats = BasicAndIO()
            guard.win.checked(guard.win.query_job(job, 8, ctypes.byref(stats), ctypes.sizeof(stats), None))
            last_io.update(zip(("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes"),
                               stats.io, strict=True))
        return current

    measure = guard.win.resources

    def resources(path, gpu=False):
        values = measure(path, gpu)
        values["throughput_tree_bytes"] = size()
        count = os.cpu_count()
        if count:
            processor = (ctypes.c_uint32 * (6 * count))()
            query = ctypes.WinDLL("powrprof").CallNtPowerInformation
            if query(11, None, 0, ctypes.byref(processor), ctypes.sizeof(processor)) == 0:
                values["cpu_current_mhz"] = list(processor[2::6])
                values["cpu_limit_mhz"] = list(processor[3::6])
        return values

    guard.account, guard.win.resources = accounted, resources
    exit_code = guard.supervise(args.module, sys.argv[cut + 1:])
    save(folder / "job-io.json", last_io)
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
