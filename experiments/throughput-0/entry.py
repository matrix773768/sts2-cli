"""Isolated inspection and bounded replay of frozen battle workloads."""
from argparse import ArgumentParser
from datetime import datetime
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/"experiments/baseline-audit-0"))
sys.path.insert(0,str(REPO/"experiments/m1-rep-23-rank-0"))
from audit_entry import ASSET, POLICY, RANK1, read, save, pin, open_pin, sha

ROOT=ASSET/"experiment-logs/throughput-0"
BASE="c2a40426aa680fbcedebadb476754203657ab77d"

def output():
    return Path(os.environ["THROUGHPUT_OUTPUT"])

if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("module",choices=["replay","inference","actor_build","analysis"])
    parser.add_argument("deadline")
    parser.add_argument("args",nargs="*")
    a=parser.parse_args()
    assert a.run.isascii() and a.run.replace("-","").isalnum()
    deadline=datetime.fromisoformat(a.deadline)
    assert datetime.now(deadline.tzinfo)<deadline
    folder=ROOT/a.run
    tmp=folder/"tmp"
    tmp.mkdir(parents=True,exist_ok=False)
    os.environ.update(THROUGHPUT_OUTPUT=str(folder),FAST1_DEADLINE=deadline.isoformat(),
                      TMP=str(tmp),TEMP=str(tmp),PYTHONDONTWRITEBYTECODE="1")
    import guard
    guard.HERE,guard.OUT,guard.RAW=HERE,folder,folder
    import ctypes as ct
    import shutil
    assert shutil.disk_usage(folder).free>=155_000_000_000
    if shutil.disk_usage(folder).free<180_000_000_000:
        print("Disk warning: keeping the frozen workload ceilings",flush=True)
    class BasicAndIO(ct.Structure):
        _fields_=[("basic",guard.win.JobAccounting),("io",ct.c_uint64*6)]
    old_account=guard.account
    last_io={}
    def account(job=None):
        stats=old_account(job)
        if job:
            io=BasicAndIO()
            guard.win.checked(guard.win.query_job(job,8,ct.byref(io),ct.sizeof(io),None))
            last_io.update(zip(("read_ops","write_ops","other_ops","read_bytes","write_bytes","other_bytes"),io.io))
        return stats
    guard.account=account
    measured=guard.win.resources
    def resources(path,gpu=False):
        values=measured(path,gpu)
        with_size=0
        for directory,_,names in os.walk(ROOT):
            for name in names:
                try:
                    with_size+=(Path(directory)/name).stat().st_size
                except FileNotFoundError:
                    pass
        values["throughput_tree_logical_bytes"]=with_size
        return values
    guard.win.resources=resources
    code=guard.supervise(a.module,a.args)
    save(folder/"job-io.json",last_io)
    raise SystemExit(code)
