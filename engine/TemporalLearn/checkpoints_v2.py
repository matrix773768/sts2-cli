"""Formal training/deployment roles and identity-checked loading."""
from study_paths import ARCH, INIT, OLD, OUT, RAW, SCHEMA, V2, pinned, read, sha
from value_v2 import TemporalValue
import torch

TRAINING="temporal-v2-formal-training"
DEPLOYMENT="temporal-v2-deployment"


def initial():
    pin=read(V2/"acceptance.json")["model"]["checkpoint"]["T0"]
    if pin["sha256"]!=INIT:
        raise ValueError("T0 engineering initial fingerprint differs")
    obj=torch.load(pinned(pin),map_location="cpu",weights_only=True)
    model=TemporalValue.restore(obj,OLD)
    assert model.architecture=="T0" and sum(p.numel() for p in model.parameters())==227306
    return model


def identity(role,step):
    return dict(role=role,schema=SCHEMA,architecture_version=ARCH,architecture="T0",
                initial_sha256=INIT,base_sha256=OLD,dtype="float32",
                cache=sha(OUT/"cache-index.json"),contract=sha(OUT/"training-freeze.json"),step=step)


def validate(obj,role,step):
    exp=identity(role,step)
    if obj.get("identity")!=exp:
        raise ValueError("Formal T0 checkpoint identity mismatch")
    sd=obj["weights"]
    if not all(w.dtype==torch.float32 and torch.isfinite(w).all().item() for w in sd.values()):
        raise ValueError("Non-finite or non-FP32 formal T0 weight")
    return sd


def deploy(receipt):
    path=RAW/receipt["deployment"]["path"]
    if sha(path)!=receipt["deployment"]["sha256"]:
        raise ValueError(f"Deployment weight digest mismatch: {path}")
    obj=torch.load(path,map_location="cpu",weights_only=True)
    sd=validate(obj,DEPLOYMENT,receipt["step"])
    model=initial()
    model.load_state_dict(sd,strict=True)
    return model.eval()


def atomic_save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".partial")
    torch.save(obj,tmp)
    tmp.replace(path)
    return dict(path=path.relative_to(RAW).as_posix(),sha256=sha(path),bytes=path.stat().st_size)
