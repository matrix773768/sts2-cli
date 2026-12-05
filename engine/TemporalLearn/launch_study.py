"""Guard all research work, including descendant native processes."""
from datetime import datetime
import os
import sys

from study_paths import HERE, OUT, RAW, cutoff
import guard

if __name__ == "__main__":
    name, *args = sys.argv[1:]
    stage = {"dev_produce":"deadline", "encode_corpus":"deadline", "train_value":"deadline",
             "battle_eval":"deadline", "mechanism_review":"deadline", "recovery_check":"deadline", "predict_value":"deadline", "package_study":"deadline", "audit_results":"deadline"}[name]
    os.environ["FAST1_DEADLINE"] = datetime.fromtimestamp(cutoff(stage)).astimezone().isoformat()
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(name,args))
