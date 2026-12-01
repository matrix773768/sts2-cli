"""Save and hash the accepted assets, independent of all disposable performance trials."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
from deploy import *
def package(src,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with src.open("rb") as f,dest.open("wb") as b,gzip.GzipFile(filename="",fileobj=b,mode="wb",compresslevel=5,mtime=0) as out:
        shutil.copyfileobj(f,out)
    sha=file_hash(src)
    assert hashlib.sha256(gzip.decompress(dest.read_bytes())).hexdigest()==sha
    return dict(sha256=sha,archive=file_hash(dest),bytes=src.stat().st_size)
def main():
    gate=read(OUT/"gate.json")
    doc=dict(parent=SHA,arm={},worker=package(EXE,OUT/"worker.exe.gz"),formal_updates=0)
    for arm in gate["arm"]:
        path=ENGINEERING/arm;dest=OUT/arm
        entry={k:package(path/(k+".pt"),dest/(k+".pt.gz")) for k in ("start","interrupt","latest")}
        assert file_hash(path/"best.pt")==entry["start"]["sha256"]
        entry["best_alias"]="start"
        for p in list(path.glob("update-*.json"))+list(path.glob("dev-*.json"))+[path/"natural.jsonl"]:
            package(p,dest/(p.name+".gz"))
        for role in ("start","latest"):
            cp=torch.load(path/(role+".pt"),map_location="cpu",weights_only=False)
            entry[role]["step"]=cp["state"]["step"]
            entry[role]["online_weights"]=cp["state"]["weights"]
            e=hashlib.sha256()
            for k,v in cp["ema"].items():
                e.update(k.encode("utf8"));e.update(v.contiguous().numpy().tobytes())
            entry[role]["ema_named_tensor_hash"]=e.hexdigest()
        doc["arm"][arm]=entry
    save(OUT/"checkpoints.json",doc)
if __name__=="__main__":main()
