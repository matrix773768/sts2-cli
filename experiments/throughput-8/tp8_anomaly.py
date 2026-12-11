"""Preserve the natural action-limit first divergence and both certified prefixes."""
from collections import Counter

from tp8_natural_run import first_act
from tp8_build import ROOT, pin, read, save


def inspect(seed):
    early=ROOT/"natural-early-c32"/"worlds"
    control=ROOT/"natural-o96"/"worlds"/f"{seed}.json.gz"
    traces=sorted(early.glob(f"error-{seed}-*.json.gz"))
    old=read(control)
    packets=[read(path)["record"] for path in traces]
    assert len(packets)==2 and all(r["verified"] and r["status"]=="ActionLimit" for r in packets)
    assert packets[0]["world"]["tape"]==packets[1]["world"]["tape"]
    new=packets[0]
    assert first_act(old["world"],old["result"])==first_act(new["world"],new["result"])
    a,b=old["world"],new["world"]
    step=next(i for i,(x,y) in enumerate(zip(a["tape"],b["tape"])) if x!=y)
    o,c=(next(q for q in world["search_log"] if q["step"]==step) for world in (a,b))
    quote=next(q for q in new["result"]["c_receipts"] if q["step"]==step)
    final=b["search_log"][-1]
    payload=dict(seed=seed,first_act_identical=True,baseline=old["status"],nested_status=new["status"],
        control=pin(control),retries=[pin(p) for p in traces],censored_at=b["steps"],first_difference=step,
        original_action=a["tape"][step],early_action=b["tape"][step],original_root=o,early_root=c,early_quote=quote,
        last_500=dict(tape=Counter(str(x) for x in b["tape"][-500:]),
                      triggers=sum(q.get("tp8_search",{}).get("early_c",False) for q in b["search_log"][-500:]),
                      final_root=final),battle=b["ov_fights"][-1])
    save(ROOT/"natural-action-limit.json.gz",payload)
    print(seed,step,old["status"],b["steps"],quote["estimates"],flush=True)


if __name__=="__main__":
    inspect(4080800345)
