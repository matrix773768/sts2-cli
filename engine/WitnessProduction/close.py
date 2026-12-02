"""Close the run only after every declared collection is independently published."""
import time
from config import *

def close():
    plans={p.name[:-8] for key in ("plans","follow-plans") for p in (OUT/key).glob("*.json.gz")}
    receipts={p.stem for p in (OUT/"receipts").glob("*.json")}
    collections={p.name for p in (OUT/"collections").iterdir() if p.is_dir() and not p.name.startswith(".")}
    assert plans==receipts==collections,(plans-receipts,collections-plans)
    for name in plans:
        assert (OUT/"collections"/name/"manifest.json.gz").is_file()
    path=OUT/"production-closed.json"
    if not path.exists():
        save_json(path,dict(timestamp=time.time(),collections=sorted(plans)))

if __name__=="__main__":close()
