"""Previously labeled, frozen REP-7B mechanism tasks, with native-unit prediction errors."""
from scale_config import *
from model_io import initial,torch,np
from supervision import Bank,assess


def evaluate(tags):
    db,h=initial();mask=np.array([r[1] for r in db["rows"]])
    banks={name:Bank("dev",name,mask) for name in ("observed","search")}
    baseline={k:p.detach().cpu().clone() for k,p in h.net.state_dict().items()}
    for tag in tags:
        if tag=="A":state=baseline
        else:
            if tag.startswith("old-"):
                ref=next(r["checkpoint"]["model"] for r in js(OLD/"curves.json") if r["epoch"]==int(tag[4:]))
            else:ref=js(MODELS/tag/"files.json")["model"]
            state=torch.load(assets.verify(ref),map_location="cpu",weights_only=False)["model"]
        h.net.load_state_dict(state)
        save(RUN/(tag+"-mechanisms.json"),{mode:assess(h,b,mode) for mode,b in banks.items()})
        print(tag,flush=True)


if __name__=="__main__":evaluate(sys.argv[1:])
