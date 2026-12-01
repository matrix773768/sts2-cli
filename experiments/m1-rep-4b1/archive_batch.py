"""Export portable, ordered frozen observations and independently verify both original manifests."""
from freeze import *
from diagnose import frame
from common import save
import hashlib

def archive():
    rows=pickle.loads((OUT/"selected.pkl").read_bytes())
    dst=HERE/"fault-batch.jsonl.gz"
    with dst.open("wb") as f, gzip.GzipFile(fileobj=f,mode="wb",mtime=0) as stream:
        for d in rows:
            packed=frame(d[1])
            row=dict(frame=packed,phase=d[0],chosen=d[4],logp=d[5],value=d[6],
                     reward=d[7],advantage=d[8],task=d[9],act=d[10])
            stream.write(json.dumps(row,separators=(",",":"),allow_nan=False).encode()+b"\n")
    save(HERE/"batch-identity.json",dict(rows=len(rows),sha256=sha(dst),
        native_predictions=sha(OUT/"latest-pred.jsonl"),chosen_783=rows[783][4]))
    (HERE/"native-menus.jsonl.gz").write_bytes(gzip.compress((OUT/"latest-pred.jsonl").read_bytes(),mtime=0))
    audit=HERE.with_name("m1-rep-4b")
    old=json.loads(gzip.decompress((audit/"production-manifest.json.gz").read_bytes()))
    cp=read(audit/"checkpoints.json")
    for name,r in {**old,**cp}.items():
        assert sha(RUN/name)==r["sha256"],name
    save(HERE/"integrity.json",dict(production_files=len(old),checkpoint_files=len(cp),
        manifest=sha(audit/"production-manifest.json.gz"),checkpoint_manifest=sha(audit/"checkpoints.json"),
        frozen_commit="ccca99dd80ab7d89ce9a3a9098e9af47ea829822",checks="all SHA-256 match"))
if __name__=="__main__":archive()
