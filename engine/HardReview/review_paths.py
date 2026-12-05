"""Private review output rooted in the already opened 12J Hard confirmation."""
import os
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
for name in ("HardLearn","HardBattle","InfraFast1"):
    sys.path.insert(1,str(HERE.parent/name))
from learn_paths import ASSET,FAST,HIST,REPO,PINS,OUT as LEARN,bind,read,save,sha,pinned

RUN=os.environ.get("REVIEW_RUN","first")
assert RUN.isascii() and RUN.replace("-","").isalnum() and LEARN.name=="first" and FAST.name=="first"
OUT=LEARN.parent/("review" if RUN=="first" else f"review-{RUN}")
RAW=ASSET/"experiment-logs/rep12j-review"/RUN
OLD="O96"
NEW="J-B-2048-O96"
ARMS=(OLD,NEW)
