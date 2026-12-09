"""Wait for proof and worker drain, then archive and render the nightly result."""
from time import sleep, time

from bs_archive import archive
from bs_paths import OUT, RAW, deadline, read
from bs_ready import read_stop
from bs_report import render


def active_jobs():
    completed={p.stem for p in (OUT/"jobs").glob("*.json")}
    return sorted({p.stem for p in RAW.glob("bs_*.log")}-completed)


def finish():
    analysis=OUT/"confirmation-analysis.json"
    while not analysis.exists() and time()<deadline("recovery"):
        sleep(20)
    while active_jobs():
        if time()>=deadline("recovery")+180:
            raise TimeoutError(f"The following Jobs have no drain receipt: {active_jobs()}")
        sleep(5)
    for ledger in ("production-progress.json","supplement-progress.json","training-world-progress.json"):
        path=OUT/ledger
        if path.exists() and read_stop(path)=="running":
            raise RuntimeError(f"A production stream has no terminal receipt: {ledger}")
    archive_path=OUT/"archive.json"
    if not archive_path.exists():
        archive()
    assert read(archive_path)["active_jobs"]==0 and not active_jobs()
    render()
    print("OUTER-3 archive and report complete",flush=True)


if __name__=="__main__":
    finish()
