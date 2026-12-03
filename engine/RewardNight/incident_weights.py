"""Preserve all four provisional native models without opening any comparison scores."""
from night_inputs import *

def preserve():
    incident=LOG/"interruption-1767"; lock=read(incident/"confirm-lock.json")
    folders=[incident/"model-export",assets.verify(INDEX["initial"]["weights"]).parent,
             assets.verify(INDEX["best"]["files"]["weights"]).parent]
    folders.extend(p.parent for p in MODEL.glob("*/index.json"))
    out={}
    for name,ref in lock["candidates"].items():
        folder=next((d for d in folders if assets.sha(d/"capacity.bin")==ref["sha256"]),None)
        if folder is None:raise RuntimeError("provisional weight no longer available: "+name)
        dest=incident/"candidate-weights"/name;dest.mkdir(parents=True,exist_ok=True)
        for file in ("capacity.bin","capacity.json"):copyfile(folder/file,dest/file)
        assert assets.sha(dest/"capacity.bin")==ref["sha256"]
        out[name]={n:assets.entry(dest/n) for n in ("capacity.bin","capacity.json")}
    save(incident/"candidate-weights.json",out)
if __name__=="__main__":preserve()
