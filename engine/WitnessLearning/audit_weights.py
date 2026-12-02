"""Verify frozen heads, source restoration, staged model identities and which tensors actually changed."""
from collections import defaultdict
from model_io import *


def main():
    baseline=torch.load(assets.verify(PIN["source"]),weights_only=False,map_location="cpu")["model"]
    params=js(RUN/"parameters.json")
    summary={}
    for step in js(RUN/"curves.json"):
        ck=step["checkpoint"]
        for ref in ck.values():
            assets.verify(ref)
        obs=torch.load(assets.verify(ck["model"]),weights_only=False,map_location="cpu")["model"]
        assert obs.keys()==baseline.keys()
        changed={}
        for name,tensor in baseline.items():
            mask=tensor!=obs[name]
            if bool(mask.any()):
                assert params[name]["train"],name
                changed[name]=int(mask.sum())
        if step["epoch"]==0:
            assert not changed and ck["weights"]["sha256"]==PIN["weights"]["sha256"]
        summary[step["epoch"]]=dict(changed_tensors=len(changed),changed_elements=sum(changed.values()),by_tensor=changed)
    save(RUN/"weight-audit.json",dict(epochs=summary,trainable_elements=sum(p["count"] for p in params.values() if p["train"]),
                 frozen_elements=sum(p["count"] for p in params.values() if not p["train"]),
                 trainable_tensors=sum(int(p["train"]) for p in params.values()),frozen_tensors=sum(int(not p["train"]) for p in params.values()),
                 device=torch.cuda.get_device_name(),torch=torch.__version__,cuda=torch.version.cuda,numpy=np.__version__))


if __name__=="__main__":
    main()
