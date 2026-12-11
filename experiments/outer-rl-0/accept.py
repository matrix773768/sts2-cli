"""Check paired native controls, initial prior, and reloaded on-policy actions."""
from collections import Counter
import torch
from rl_natural import JOB, open_pin, read, save, request_for
from act2_play import without_times
from rl_policy import ActorCritic,decide


def cases(block):
    root=JOB/"panels"/block
    plan=read(root/"plan.json")
    assert read(root/"result.json")["full"]==len(plan["seeds"])
    for seed in plan["seeds"]:
        receipt=read(root/f"{seed}.receipt.json")
        yield read(open_pin(receipt["file"]))


def main():
    torch.set_num_threads(1)
    pairs=[]
    for a,b in zip(cases("parity-legacy"),cases("parity-off"),strict=True):
        assert a["seed"]==b["seed"] and a["status"]==b["status"] and a["verified"] and b["verified"]
        for field in ("hash","tape","rows","ov_end","maps","settled","act2_milestones","ov_fights","search_log","tp8_offers"):
            assert without_times(a["world"][field])==without_times(b["world"][field]),field
        for field in ("b_receipts","c_receipts"):
            assert without_times(a["result"][field])==without_times(b["result"][field]),field
        assert a["reward"]==b["reward"]
        pairs.append([a["seed"],a["world"]["hash"],a["status"]])
    checkpoint=read(JOB/"checkpoints/pilot-update.json")["checkpoint"]
    model=ActorCritic().eval()
    model.load_state_dict(torch.load(open_pin(checkpoint),weights_only=False)["model"])
    counts=Counter()
    prob_moves=changes=explored=0
    for case in cases("pilot"):
        assert case["verified"] and case["reward_replayed"]
        source={r["step"]:r for r in case["world"]["rows"]}
        for r in case["model_requests"]:
            if r["reason"]!="sample":
                continue
            row=source[r["step"]]
            ids=[o["id"] for o in row["ov"]["candidates"]]
            assert all(abs(v-(.8*(i==r["base"])+.2/len(ids)))<2.e-7 for i,v in zip(ids,r["probs"]))
            counts[f'act{r["act"]}/{r["kind"]}']+=1
            explored+=r["choice"]!=r["base"]
            selected,after=decide(model,request_for(case["world"],row),case["seed"],checkpoint["sha256"],"sample")
            prob_moves+=max(abs(a-b) for a,b in zip(after["probs"],r["probs"]))>1.e-6
            changes+=selected!=r["choice"]
    assert len(counts)==8 and explored and prob_moves and changes,(counts,changes)
    live_pairs=[]
    for initial,updated in zip(cases("engineering-sample"),cases("updated-live"),strict=True):
        assert updated["verified"] and updated["reward_replayed"] and initial["seed"]==updated["seed"]
        live_pairs.append([initial["seed"],initial["world"]["hash"],updated["world"]["hash"]])
    save(JOB/"acceptance.json",dict(controls=pairs,prior_strata=counts,exploratory_actions=explored,
        changed_distributions=prob_moves,changed_common_uniform_samples=changes,reloaded_native=live_pairs,
        pilot=read(JOB/"panels/pilot/result.json"),checkpoint=checkpoint))


if __name__=="__main__":
    main()
