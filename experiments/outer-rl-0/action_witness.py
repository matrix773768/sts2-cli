"""Replay one prespecified engineering panel until the first changed common draw."""
import sys
from rl_natural import HERE, JOB, read, save, request_for, open_pin
sys.path.insert(0,str(HERE))
from accept import cases
from rl_policy import ActorCritic, decide
from campaign import block
import torch


def main():
    torch.set_num_threads(1)
    ckpt=read(JOB/"checkpoints/pilot-update.json")["checkpoint"]
    model=ActorCritic().eval()
    model.load_state_dict(torch.load(open_pin(ckpt),weights_only=False)["model"])
    for old in cases("pilot"):
        rows={r["step"]:r for r in old["world"]["rows"]}
        for original in old["model_requests"]:
            if original["reason"]!="sample":
                continue
            step=original["step"]
            selected,after=decide(model,request_for(old["world"],rows[step]),old["seed"],ckpt["sha256"],"sample")
            if selected==original["choice"]:
                continue
            seed=old["seed"]
            block("changed-pilot","sample",seed,1,"pilot-update")
            updated,=cases("changed-pilot")
            earlier=old["world"]["tape"]
            later=updated["world"]["tape"]
            assert earlier[:step]==later[:step] and later[step]==selected!=earlier[step]
            live=next(r for r in updated["model_requests"] if r["step"]==step)
            assert live==after and old["verified"] and updated["verified"]
            save(JOB/"action-witness.json",dict(seed=seed,step=step,kind=original["kind"],act=original["act"],
                before=original,after=live,old_status=old["status"],new_status=updated["status"],
                role="directed engineering witness; selected for the first changed draw in pilot seed order",
                old_file=read(JOB/"panels/pilot"/f"{seed}.receipt.json")["file"],
                new_file=read(JOB/"panels/changed-pilot"/f"{seed}.receipt.json")["file"]))
            return
    raise ValueError("no common draw changed")


if __name__=="__main__":
    main()
