"""Re-read the complete FULL evidence using the independent legacy reader."""
from argparse import ArgumentParser
import os
import shutil
import sys

from tp6_config import ASSET, END, FLOOR, HERE, ROOT, now, pin, read, save
from monitoring import SystemMonitor
import guard


def supervise(name, jobs):
    folder = ROOT / name
    candidates = [ROOT/job for job in jobs] if jobs else [
        p.parent for p in sorted(ROOT.glob("*/resources.json")) if (p.parent/"result.json").is_file()
    ]
    accepted = []
    for item in candidates:
        receipt, = (item/"jobs").glob("*.json")
        status = read(receipt)
        assert status["active_after"] == 0 and not status["exit"] and not status["forced"], item
        accepted.append(item.name)
    assert accepted and now() < END and shutil.disk_usage(ASSET).free >= FLOOR
    temp = folder/"tmp"
    temp.mkdir(parents=True, exist_ok=False)
    os.environ.update(THROUGHPUT_OUTPUT=str(folder), FAST1_DEADLINE=END.isoformat(),
                      TMP=str(temp), TEMP=str(temp), PYTHONDONTWRITEBYTECODE="1")
    guard.HERE, guard.OUT, guard.RAW = HERE, folder, folder
    save(folder/"audit-launch.json", dict(start=now().isoformat(), jobs=accepted,
         supervisor=guard.win.process_identity(os.getpid()), evidence=[pin(ROOT/job/"result.json") for job in accepted]))
    monitor = SystemMonitor()
    try:
        guard.win.resources = lambda path, gpu=False: monitor.sample()
        return guard.supervise("audit", ["--worker", name+"-output", *accepted])
    finally:
        monitor.close()


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--worker", action="store_true")
    cli.add_argument("name")
    cli.add_argument("jobs", nargs="*")
    args = cli.parse_args()
    if args.worker:
        sys.path.insert(0, str(HERE.with_name("throughput-3")))
        import audit_host
        audit_host.ROOT = ROOT
        sys.argv = [sys.argv[0], args.name, *args.jobs, "--workers", "12"]
        audit_host.main()
    else:
        raise SystemExit(supervise(args.name, args.jobs))
