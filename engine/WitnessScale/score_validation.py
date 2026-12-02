"""Score the frozen 600 routes directly from each published checkpoint for diagnostics."""
from scale_config import *
from fit import banks,initial,np,torch,validation_steps


def main(tags):
    db,h=initial()
    bank=banks(np.array([r[1] for r in db["rows"]]),("validation",))["validation"]
    baseline={k:p.detach().cpu().clone() for k,p in h.net.state_dict().items()}
    for tag in tags:
        if tag=="A":state=baseline
        else:
            ref=(next(r["checkpoint"]["model"] for r in js(OLD/"curves.json") if r["epoch"]==int(tag[4:]))
                 if tag.startswith("old-") else js(MODELS/tag/"files.json")["model"])
            state=torch.load(assets.verify(ref),map_location="cpu",weights_only=False)["model"]
        h.net.load_state_dict(state)
        validation_steps(h,bank,tag)


if __name__=="__main__":main(sys.argv[1:])
