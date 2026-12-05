"""Launch a REP-12J stage inside a kill-on-close Windows Job and absolute guard."""
import os
import sys
from learn_paths import HERE,OUT,RAW
import guard

STAGES={"source","produce","fit","assess","decide","confirm","report","gates","matched","rank","teacher_rank","pure_timing"}
assert sys.argv[1] in STAGES
os.environ["FAST1_RUN"]="first"
guard.HERE=HERE
guard.OUT=OUT
guard.RAW=RAW
raise SystemExit(guard.supervise(sys.argv[1],sys.argv[2:]))
