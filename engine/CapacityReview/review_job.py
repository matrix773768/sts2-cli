"""Bind diagnostic processes to the unchanged Windows Job supervisor."""
import os
import sys

from review_paths import HERE,OUT,RAW,read
import guard

if __name__=="__main__":
    stage=sys.argv[1]
    assert stage in ("classic","closing","supplement","terminal","candidate_proof","windows","timing")
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    os.environ["FAST1_DEADLINE"]=read(OUT/"protocol.json")["hard_stop"]
    raise SystemExit(guard.supervise(stage,sys.argv[2:]))
