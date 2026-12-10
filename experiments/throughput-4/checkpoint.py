"""Write a small, unique overnight checkpoint without starting or reusing a job."""
from argparse import ArgumentParser
import shutil

from state import ASSET, ROOT, read, receipt


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("id")
    cli.add_argument("phase")
    cli.add_argument("remaining",nargs="+")
    args=cli.parse_args()
    assert args.id.isascii() and args.id.replace("-", "").isalnum()
    done,open_jobs,failed=[],[],[]
    for folder in sorted(ROOT.iterdir()):
        if not (folder/"launch.json").is_file():
            continue
        jobs=list((folder/"jobs").glob("*.json"))
        if not jobs:
            open_jobs.append(folder.name)
            continue
        assert len(jobs)==1
        job=read(jobs[0])
        (done if job["exit"]==0 else failed).append(dict(id=folder.name,exit=job["exit"],live=job["active_after"]))
    receipt("checkpoint-"+args.id,phase=args.phase,remaining=args.remaining,free=shutil.disk_usage(ASSET).free,
            done=done,failed=failed,without_exit_receipt=open_jobs)


if __name__=="__main__":
    main()
