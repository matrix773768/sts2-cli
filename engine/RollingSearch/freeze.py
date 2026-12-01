"""Index the boundary archive; verify the native export from its frozen tensors."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"TacticalLearning"))
from checkpoint import Session, read_checkpoint, directory
from contract import assets, OUT
from policy import base
RESULT=OUT.parent/"m1-rep-8a"

def digest(value):
    h=hashlib.sha256()
    def walk(v):
        if isinstance(v,dict):
            for k in sorted(v,key=str):
                walk(k)
                walk(v[k])
        elif isinstance(v,(list,tuple)):
            h.update(str(len(v)).encode()+b":")
            for item in v:walk(item)
        elif torch.is_tensor(v):
            h.update(str((v.dtype,v.shape)).encode()+v.contiguous().numpy().tobytes())
        else:h.update(repr(v).encode()+b"\0")
    walk(value)
    return h.hexdigest()

if __name__=="__main__":
    folder=directory("rep8a-frozen-01")
    path=folder/"latest.pt"
    cp=read_checkpoint(path)
    state=cp["state"]
    assert assets.sha(path)==assets.sha(directory("rep7b1-night-01")/"latest.pt")
    assert state["last_update"]["update"]==cp["ppo_steps"]
    assert state["weights"]==assets.sha(folder/"capacity.bin")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        s=Session(Path(tmp),path)
        assert assets.sha(Path(tmp)/"capacity.bin")==state["weights"]
    idx=dict(checkpoint=assets.entry(path),weights=assets.entry(folder/"capacity.bin"),description=assets.entry(folder/"capacity.json"),
             step=cp["ppo_steps"],elapsed=state["run_elapsed"],components={k:digest(cp[k]) for k in
             ("model","optimizer","ema","rng","cpu_rng","cuda_rng","aux_rng","sd")},
             curriculum={k:digest(state[k]) for k in ("success","exposures","rep7b_course","rep7b_pacing")},
             night_index=state["night_index"],implementation=state["rep7b_implementation"])
    RESULT.mkdir(exist_ok=True)
    (RESULT/"frozen.json").write_text(json.dumps(idx,indent=2)+"\n")
    print(idx["step"],idx["elapsed"],state["weights"])
