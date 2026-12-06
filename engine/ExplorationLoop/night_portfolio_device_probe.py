"""Confirm the local CUDA interpreter can read and score the frozen C input."""
import torch

from loop1_fit import CData,model_values,setup,tensorize
from night_portfolio_paths import JB,OUT,checked,read,save
from pipeline import Lane,p


def run():
    setup()
    assert torch.cuda.is_available()
    plan=read(OUT/"diagnosis-plan.json")["roots"][:12]
    weights=read(OUT/"teachers.json")["policies"][JB]["weight"]
    state=torch.load(checked(weights)[0],map_location="cpu",weights_only=False)["model"]
    lane=Lane("O96","compact")
    lane.sc.model.load_state_dict(state)
    model=p.value().model.to("cuda")
    model.load_state_dict(state)
    bank=CData()
    ids=[]
    known=[]
    baseline=[]
    from collections import Counter
    with torch.inference_mode():
        for root in plan:
            deck=root["deck"]
            routes=root["routes"]
            lane.clock=Counter()
            _,cpu=lane.score(dict(c_menu=[dict(actions=c["path"],end=c["endpoint"]) for c in routes],deck=deck))
            for route in routes:
                ids.append(bank.add(route["endpoint"],deck))
                known.append(float(route["endpoint"]["hp"]))
            baseline.extend(cpu)
        data=tensorize(bank.tensors(),"cuda")
        device=model_values(model,data,ids,torch.tensor(known,device="cuda")).cpu()
    diff=(device-torch.tensor(baseline)).abs()
    assert torch.isfinite(diff).all() and float(diff.max())<1e-3
    receipt=dict(device=torch.cuda.get_device_name(0),version=str(torch.__version__),candidates=len(baseline),
                 cpu_gpu_max_difference_hp=float(diff.max()),initial=weights)
    save(OUT/"cuda-forward-probe.json",receipt)
    print(receipt,flush=True)


if __name__=="__main__":
    run()
