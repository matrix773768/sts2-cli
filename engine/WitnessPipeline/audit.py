"""Independently rerun selected archived episodes using the original event executable."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from archive import Archive
from pipeline import OUT
import common
from common import assets, pool, run
from events import EVENT_EXE
from produce import make_episode


def check(archive,eids,scratch=None):
    by_model=defaultdict(list)
    for eid in eids:
        row=archive.get(eid)
        by_model[row["episode"]["model"]].append(row)
    counts=Counter()
    for model,items in by_model.items():
        with pool(model,"audit-original",exe=EVENT_EXE,n=min(8,len(items)),work=scratch or OUT/"scratch") as w:
            for pos in range(0,len(items),8):
                block=items[pos:pos+8]
                jobs=[dict(r["job"],prefix=r["root"]["prefix"],witness=True,effect_events=True)
                      for r in block]
                for item,job,row in zip(block,jobs,run(w,jobs),strict=True):
                    ep=item["episode"]
                    events=[s.pop("events") for s in row["detail"]]
                    old=make_episode(model,ep["source"],item["root"],job,row,assets.sha(EVENT_EXE))
                    if events!=item["events"]["steps"] or any(v!=ep[k] for k,v in old.items() if k!="native"):
                        raise AssertionError(("independent replay diverged",ep["id"]))
                    counts["episodes"]+=1
                    counts["decisions"]+=len(events)
    return dict(counts)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("episodes",nargs="+")
    args=parser.parse_args()
    print(check(Archive(args.directory),args.episodes))
