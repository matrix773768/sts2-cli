"""Run 4A stages in the accepted kill-on-close Windows Job supervisor."""
from datetime import datetime
import os
import sys

from special_portfolio_paths import HERE, OUT, RAW, cutoff
import guard

if __name__ == "__main__":
    module, *args = sys.argv[1:]
    stage = {"special_portfolio_data":"fit", "special_portfolio_fit":"fit", "special_portfolio_eval":"eval"}[module]
    os.environ["FAST1_DEADLINE"] = datetime.fromtimestamp(cutoff(stage)).astimezone().isoformat()
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(module,args))
