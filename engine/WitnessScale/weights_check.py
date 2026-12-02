"""Compare every saved checkpoint to the frozen initializer before publication."""
from scale_config import *
from model_io import torch


def main():
    start=torch.load(assets.verify(PIN["source"]),map_location="cpu",weights_only=False)["model"]
    params=js(RUN/"fit-input.json")["parameters"]
    out={}
    for tag in ["initial"]+["new-"+str(i) for i in STAGES]+["update-500","update-2000","update-5000"]:
        files=js(MODELS/tag/"files.json")
        for ref in files.values():assets.verify(ref)
        state=torch.load(assets.verify(files["model"]),map_location="cpu",weights_only=False)["model"]
        assert state.keys()==start.keys()
        changed={}
        for k,tensor in state.items():
            if torch.equal(tensor,start[k]):continue
            assert params[k]["train"],k
            changed[k]=int((tensor!=start[k]).sum())
        out[tag]=dict(changed_tensors=len(changed),changed_elements=sum(changed.values()))
    assert not out["initial"]["changed_elements"]
    assert js(MODELS/"initial/files.json")["weights"]["sha256"]==PIN["weights"]["sha256"]
    save(RUN/"weight-check.json",dict(stages=out,trainable=sum(p["count"] for p in params.values() if p["train"]),
            frozen=sum(p["count"] for p in params.values() if not p["train"]),
            torch=torch.__version__,device=torch.cuda.get_device_name(),cuda=torch.version.cuda))


if __name__=="__main__":main()
