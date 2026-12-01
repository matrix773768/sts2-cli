"""Reconstruct the production selection; the legacy reader checks all retained final shards."""
from pathlib import Path
import sys, pickle
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("m1-rep-4b")))
import reconstruct as replay
from common import REPO, RUN, WORK, EXP, EXE, Workers, model, read, load, sha, gzip, json
import numpy as np
OUT = REPO.parent / "rep4b1-work"

def capture(cp, db, rows):
    assert len(rows) == 4096
    with (OUT/"selected.pkl").open("wb") as stream:
        pickle.dump(rows, stream, protocol=5)
    return {"index":783,"action":rows[783][4],"native_lp":rows[783][5]}

if __name__ == "__main__":
    lock=read(HERE.with_name("m1-rep-4b")/"selection-lock.json")
    assert sha(EXE)==lock["native"] and sha(RUN/"latest.pt")==lock["models"]["latest"]["sha256"]
    cp=load(RUN/"latest.pt")
    db=read(WORK/"dataset.json")
    db.pop("records")
    folder=OUT/"reconstruction"
    net=model("B2",db)
    net.load_state_dict(cp["model"])
    net.export(folder,db)
    assert sha(folder/"capacity.bin")==cp["weights"]
    fixed=replay.eligible(json.loads(gzip.decompress((REPO/"experiments/m1-rep-4a1/fixed.json.gz").read_bytes()))["roots"])
    workers=Workers(EXE,EXP.parent,folder,4)
    try:
        workers.publish()
        replay.fault_probe=capture
        row=replay.sample(cp,db,np.array([r[1] for r in db["rows"]]),workers,fixed)
        replay.save(HERE/"selection.json",dict(row,selected_pickle_sha256=sha(OUT/"selected.pkl")))
    finally:
        workers.close()
