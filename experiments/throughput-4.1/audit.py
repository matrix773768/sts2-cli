"""Replay the independent legacy reader under the study's absolute deadline."""
from datetime import timedelta
import os
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import ASSET, END, HERE, ROOT, now, read, save
from monitoring import SystemMonitor
import guard


def check():
    sys.path.insert(0,str(HERE.with_name("throughput-3")))
    import audit_host
    audit_host.ROOT=ROOT
    audit_host.main()


def supervise():
    deadline=END-timedelta(minutes=2)
    assert now()<deadline
    jobs=[]
    for path in sorted(ROOT.glob("*/result.json")):
        folder=path.parent
        receipt,=(folder/"jobs").glob("*.json")
        result=read(receipt)
        assert result["exit"]==result["active_after"]==0 and not result["forced"]
        jobs.append(folder.name)
    assert jobs
    name=sys.argv[1] if len(sys.argv)==2 else "independent-audit"
    assert name.startswith("independent-audit") and name.replace("-","").isascii() and name.replace("-","").isalnum()
    target=ROOT/name
    target.mkdir(exist_ok=False)
    os.environ.update(THROUGHPUT_OUTPUT=str(target),FAST1_DEADLINE=deadline.isoformat(),
                      PYTHONDONTWRITEBYTECODE="1",TMP=str(target),TEMP=str(target))
    guard.HERE,guard.OUT,guard.RAW=HERE,target,target
    free=shutil.disk_usage(ASSET).free
    assert free>=150_000_000_000
    save(target/"launch.json",dict(deadline=deadline.isoformat(),jobs=jobs,free=free,
                                   supervisor=guard.win.process_identity(os.getpid())))
    monitor=SystemMonitor()
    try:
        guard.win.resources=lambda path,gpu=False:monitor.sample()
        output=name.replace("independent","legacy",1)
        return guard.supervise("audit",["--child",output,*jobs,"--workers","12"])
    finally:
        monitor.close()


if __name__=="__main__":
    if sys.argv[1:2]==["--child"]:
        del sys.argv[1]
        check()
    else:
        raise SystemExit(supervise())
