"""Fork a frozen Best or Latest with its optimizer, EMA, sampling state and history."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import torch

def fork(source,destination):
    source=source.resolve()
    archived=source.suffix==".gz"
    key_name=source.name.removesuffix(".gz").removesuffix(".pt")
    if source.name not in ("best.pt","best.pt.gz","latest.pt","latest.pt.gz"):
        raise ValueError("supply a frozen Best or Latest")
    manifest=json.loads(source.with_name("manifest.json").read_bytes()) if archived else None
    if archived:
        with gzip.open(source,"rb") as f:cp=torch.load(f,map_location="cpu",weights_only=False)
    else:cp=torch.load(source,map_location="cpu",weights_only=False)
    state=cp["state"]
    if not state["warm"] or state["bad"]>=2:raise ValueError("checkpoint is not eligible for continuation")
    if destination.exists():raise FileExistsError(destination)
    final=destination
    destination=destination.with_name(destination.name+".preparing")
    destination.mkdir(parents=True,exist_ok=False)
    for key in dict.fromkeys(("best","start",key_name)):
        dest=destination/(key+".pt")
        if archived:
            with gzip.open(source.with_name(key+".pt.gz"),"rb") as src,dest.open("wb") as dst:shutil.copyfileobj(src,dst)
            if hashlib.sha256(dest.read_bytes()).hexdigest()!=manifest["archives"][key]["sha256"]:
                raise ValueError("archived checkpoint digest mismatch")
        else:shutil.copyfile(source.with_name(key+".pt"),dest)
    if key_name=="best":shutil.copyfile(destination/"best.pt",destination/"latest.pt")
    if state["last_first"]:
        proof=destination/state["last_first"]
        if archived:
            proof.mkdir()
            for p in (source.parent/"first-natural-A").glob("*.gz"):
                with gzip.open(p,"rb") as src,(proof/p.stem).open("wb") as dst:shutil.copyfileobj(src,dst)
            if not (proof/"replay.json").exists():raise ValueError("missing archived victory proof")
        else:shutil.copytree(source.parent/state["last_first"],proof)
    record=dict(parent=str(source),sha256=hashlib.sha256((destination/"latest.pt").read_bytes()).hexdigest(),
                step=state["step"],inherited_effective=state["step"]*4096)
    (destination/"parent.json").write_text(json.dumps(record,indent=2))
    os.rename(destination,final)
    print(json.dumps(record))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("destination",type=Path)
    a=p.parse_args()
    fork(a.source,a.destination)
