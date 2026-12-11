"""Run audit and fault fixtures with genuine Windows Job receipts."""
from argparse import ArgumentParser
from datetime import datetime
import os
import shutil
import sys

from tp5_config import ASSET, END, FLOOR, HERE, ROOT, now, save
from monitoring import SystemMonitor
import guard


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("entry",choices=("tp5_faults","tp5_audit"))
    cli.add_argument("--deadline",type=datetime.fromisoformat,default=END)
    split=sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    args=cli.parse_args(sys.argv[1:split])
    assert args.job.isascii() and args.job.replace("-","").isalnum() and now()<args.deadline<=END
    area=ROOT/args.job
    temp=area/"tmp"
    temp.mkdir(parents=True,exist_ok=False)
    os.environ.update(THROUGHPUT_OUTPUT=str(area),FAST1_DEADLINE=args.deadline.isoformat(),
                      TMP=str(temp),TEMP=str(temp),PYTHONDONTWRITEBYTECODE="1")
    guard.HERE,guard.OUT,guard.RAW=HERE,area,area
    free=shutil.disk_usage(ASSET).free
    assert free>=FLOOR
    save(area/"launch.json",dict(job=args.job,entry=args.entry,free=free,start=now().isoformat(),
                                supervisor=guard.win.process_identity(os.getpid()),deadline=args.deadline.isoformat()))
    monitor=SystemMonitor()
    save(area/"environment.json",monitor.inventory())
    try:
        guard.win.resources=lambda path,gpu=False:monitor.sample()
        return guard.supervise(args.entry,sys.argv[split+1:])
    finally:
        monitor.close()


if __name__=="__main__":
    raise SystemExit(main())
