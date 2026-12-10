"""Run the existing S/FULL benchmark in a temporary topology-derived CPU layout."""
from argparse import ArgumentParser
from datetime import datetime
import ctypes
import json
import os
from pathlib import Path
import shutil
import sys
from time import perf_counter_ns, process_time_ns

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.with_name("throughput-1.1")
sys.path.insert(0, str(CAMPAIGN))
from stability_entry import ASSET, ROOT as PREVIOUS, FLOOR, WARNING, read, save
from monitoring import SystemMonitor, affinity_mask, topology

ROOT = PREVIOUS.with_name("throughput-1.2")
CAP = 1_000_000_000
RESERVE = 120_000_000
LAYOUTS = ("Default-12", "P4", "PE8", "PE12", "P8", "Default-8", "Default-4")


def cpu_layout(name, cores, allowed):
    classes = sorted({row["efficiency_class"] for row in cores})
    assert allowed and len(classes) == 2
    assert all(len(row["masks"]) == 1 and row["masks"][0][1] == 0 for row in cores)
    groups = {tier: sorted(row["masks"][0][0] & allowed for row in cores if row["efficiency_class"] == tier)
              for tier in classes}
    efficient, performance = (groups[tier] for tier in classes)
    assert all(efficient) and all(performance)
    assert all(mask.bit_count() == 1 for mask in efficient) and all(mask.bit_count() == 2 for mask in performance)
    assert len(performance) == 4 and len(efficient) == 8, (cores, allowed)
    primary = [mask & -mask for mask in performance]
    siblings = [whole ^ first for whole, first in zip(performance, primary, strict=True)]
    if name.startswith("Default-"):
        return int(name.rsplit("-", 1)[1]), []
    mapping = {"P1": primary[:1], "P4": primary, "PE8": primary + efficient[::2],
               "PE12": primary + efficient, "P8": primary + siblings}
    return len(mapping[name]), mapping[name]


class Written:
    """Read only new atomic receipt lines; the uncounted files have a separate reserve."""
    def __init__(self, folder, workers):
        self.paths = [folder / f"lane-{i:02}.jsonl" for i in range(workers)]
        self.offsets = dict.fromkeys(self.paths, 0)
        self.bytes = self.cases = 0

    def update(self):
        for path in self.paths:
            offset = self.offsets[path]
            if not path.is_file() or path.stat().st_size <= offset:
                continue
            with path.open("rb") as ledger:
                ledger.seek(offset)
                for line in ledger:
                    if not line.endswith(b"\n"):
                        break
                    receipt = json.loads(line)
                    self.bytes += receipt["file"]["bytes"] + len(line)
                    self.cases += 1
                    offset += len(line)
            self.offsets[path] = offset


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("layout", choices=LAYOUTS)
    parser.add_argument("panel", choices=("fixed", "extension"))
    parser.add_argument("--menus", type=int)
    parser.add_argument("--deadline", type=datetime.fromisoformat, required=True)
    run_campaign(parser.parse_args())


def run_campaign(args, *, root=ROOT, cap=CAP, reserved_storage=0, expected_limit=None,
                 extra_command=(), extra_environment=None, probe=True):
    assert __debug__ and args.job.isascii() and args.job.replace("-", "").isalnum()
    assert args.deadline.tzinfo and datetime.now(args.deadline.tzinfo) < args.deadline
    assert (args.panel == "extension") == bool(args.menus)
    free = shutil.disk_usage(ASSET).free
    assert free >= FLOOR + cap
    if free < WARNING:
        print("C drive is in the warning band; keep the frozen workload scale", flush=True)
    done = [read(folder / "resources.json") for folder in root.iterdir() if (folder/"resources.json").is_file()] if root.exists() else []
    prior = reserved_storage + sum(job["bytes"] for job in done)
    expected = expected_limit or (args.menus * 80 if args.menus else 144)
    assert prior + expected * 55_000 < cap - RESERVE, (prior, expected)
    cores, allowed = topology(), affinity_mask()
    workers, masks = cpu_layout(args.layout, cores, allowed)
    run = root / args.job
    scratch = run / "tmp"
    scratch.mkdir(parents=True, exist_ok=False)
    os.environ.update(THROUGHPUT_OUTPUT=str(run), FAST1_DEADLINE=args.deadline.isoformat(),
                      TMP=str(scratch), TEMP=str(scratch), PYTHONDONTWRITEBYTECODE="1")
    if extra_environment:
        os.environ.update(extra_environment)
    import guard
    guard.HERE, guard.OUT, guard.RAW = CAMPAIGN, run, run
    monitor = SystemMonitor()
    save(run / "environment.json", monitor.inventory())
    save(run / "launch.json", dict(job=args.job, layout=args.layout, workers=workers, masks=masks or [allowed]*workers,
                                   panel=args.panel, cases=expected, arguments=sys.argv[1:], free=free,
                                   start=datetime.now(args.deadline.tzinfo).isoformat(), supervisor=guard.win.process_identity(os.getpid())))

    class BasicAndIO(ctypes.Structure):
        _fields_ = [("basic", guard.win.JobAccounting), ("io", ctypes.c_uint64 * 6)]

    account = guard.account
    totals = {}
    observer = dict(samples=0, sample_cpu_ns=0, sample_wall_ns=0, ledger_cpu_ns=0, ledger_wall_ns=0)
    written = Written(run, workers)

    def counted(job=None):
        original = account(job)
        if job:
            result = BasicAndIO()
            guard.win.checked(guard.win.query_job(job, 8, ctypes.byref(result), ctypes.sizeof(result), None))
            totals.update(zip(("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes"), result.io, strict=True))
        return original

    def observe(path, gpu=False):
        begin, cpu = perf_counter_ns(), process_time_ns()
        values = monitor.sample()
        ledger_start, ledger_cpu = perf_counter_ns(), process_time_ns()
        written.update()
        observer["ledger_cpu_ns"] += process_time_ns() - ledger_cpu
        observer["ledger_wall_ns"] += perf_counter_ns() - ledger_start
        values["tree_bytes"] = prior + written.bytes
        values["tree_scan_ns"] = 0
        values["published_receipts"] = written.cases
        if (values["free_bytes"] < FLOOR or values["tree_bytes"] >= cap-RESERVE) and not (run/"stop.json").exists():
            save(run/"stop.json", dict(free=values["free_bytes"], ledger_bytes=values["tree_bytes"]))
        observer["samples"] += 1
        observer["sample_cpu_ns"] += process_time_ns() - cpu
        observer["sample_wall_ns"] += perf_counter_ns() - begin
        return values

    guard.account, guard.win.resources = counted, observe
    command = [args.panel, "--workers", str(workers), "--arms", "S"]
    if probe:
        command += ["--probe", "--probe-interval", "90"]
    if masks:
        command += ["--affinity-masks", *map(str, masks)]
    if args.menus:
        command += ["--menu-cap", str(args.menus), "--baseline-ledgers", str(PREVIOUS / "extension")]
    command.extend(extra_command)
    cpu_start = process_time_ns()
    try:
        result = guard.supervise("campaign", command)
    finally:
        observer["supervisor_cpu_ns"] = process_time_ns() - cpu_start
        monitor.close()
        written.update()
        save(run / "job-io.json", totals)
        save(run / "resources.json", dict(bytes=written.bytes, cases=written.cases, prior=prior, **observer))
    if not result:
        assert written.cases == expected, (written.cases, expected)
    raise SystemExit(result)


if __name__ == "__main__":
    main()
