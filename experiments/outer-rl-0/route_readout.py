"""Summarize the locked alternative's logged route residuals on fresh worlds."""
from collections import Counter
from analyze import write
from rl_backend import HERE, JOB, open_pin, read


def main():
    panel=JOB/"panels/extra-route"
    result=read(panel/"result.json")
    counts=Counter()
    max_margin=0.
    changed_worlds=0
    for seed in read(panel/"plan.json")["seeds"]:
        receipt=read(panel/f"{seed}.receipt.json")
        record=read(open_pin(receipt["file"]))
        changed=False
        for decision in record["model_requests"]:
            if decision.get("deployment")!="route-residual":
                continue
            margin=decision["residual_margin"]
            assert decision["kind"]=="route" and margin>=0
            override=decision["choice"]!=decision["base"]
            assert override==(margin>.10)
            counts.update(routes=1,positive_margin=int(margin>0),overrides=int(override))
            max_margin=max(max_margin,margin)
            changed|=override
        changed_worlds+=changed
    write(HERE/"route-readout.json",dict(worlds=result["n"],changed_worlds=changed_worlds,
            decisions=counts["routes"],positive_margin=counts["positive_margin"],
            overrides=counts["overrides"],max_margin=max_margin,threshold=.10))


if __name__=="__main__":
    main()
