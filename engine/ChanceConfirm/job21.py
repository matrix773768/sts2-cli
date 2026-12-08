"""Assign each study process to a kill-on-close Windows Job."""
import os
import sys
from paths21 import CLOCK, HERE, OUT, RAW
import guard

if __name__=="__main__":
    assert sys.argv[1] in {"sources21","build21","battle21","act21","guard21","late21","fallback21","single_reference21"}
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    os.environ["FAST1_DEADLINE"]=CLOCK["hard"]
    raise SystemExit(guard.supervise(sys.argv[1],sys.argv[2:]))
