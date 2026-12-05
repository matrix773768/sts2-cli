"""Run review stages inside the existing absolute-deadline Windows Job guard."""
import os
import sys

from review_paths import HERE,OUT,RAW
import guard

if __name__=="__main__":
    assert sys.argv[1] in ("capture_review","render_review")
    os.environ["FAST1_RUN"]="first"
    guard.HERE=HERE
    guard.OUT=OUT
    guard.RAW=RAW
    raise SystemExit(guard.supervise(sys.argv[1],sys.argv[2:]))
