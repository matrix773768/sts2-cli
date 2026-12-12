"""Paired descriptive decomposition of natural outcomes and first divergences."""
from collections import Counter
from orl_job import HERE, JOB, read
from orl_measure import aggregate, write


def stage(world):
    if not world["resolved"]:
        return "unresolved"
    m = world["metrics"]
    if m["clear2"]:
        return "won"
    if m.get("reach2"):
        return "boss2_loss"
    return "act2_before_boss" if m["clear1"] else "act1"


def describe(left,right):
    matrix = Counter()
    by_first = {}
    examples = {}
    for x,y in zip(left,right,strict=True):
        assert x["seed"]==y["seed"]
        key = stage(x)+" -> "+stage(y)
        matrix[key] += 1
        if not x["resolved"] or not y["resolved"]:
            continue
        if x["choices"]==y["choices"]:
            assert x["status"]==y["status"]
            continue
        a,b = next((u,v) for u,v in zip(x["choices"],y["choices"]) if u!=v)
        assert a[:5]==b[:5] and a[5]!=b[5]
        label = str(a[1])+"/"+a[3]
        counter = by_first.setdefault(label,Counter())
        counter["n"] += 1
        counter["won_only_left"] += x["metrics"]["clear2"]>y["metrics"]["clear2"]
        counter["won_only_right"] += y["metrics"]["clear2"]>x["metrics"]["clear2"]
        if x["status"]!=y["status"]:
            examples.setdefault(label+" "+key,dict(seed=x["seed"],old=a,new=b,
                death=[x["death"],y["death"]],deck=[x["deck"],y["deck"]]))
    return dict(outcome_matrix=matrix,first_changed_menu=by_first,examples=examples)


def main():
    legacy,_ = aggregate("confirm-legacy")
    late,_ = aggregate("confirm-late")
    camp,_ = aggregate("confirm-camp")
    summary = dict(legacy_to_late=describe(legacy,late),legacy_to_camp=describe(legacy,camp))
    if (JOB/"ablation-paired.json").exists():
        matched,_ = aggregate("ablation")
        matched_result = describe(matched,late[:len(matched)])
        assert set(matched_result["first_changed_menu"])=={"2/route"}
        summary["matched_to_late"] = matched_result
    if (JOB/"replication.json").exists():
        second,_ = aggregate("replicate")
        rep = describe(second,late[len(matched):])
        assert set(rep["first_changed_menu"])=={"2/route"}
        summary["replicate_to_late"] = rep
    write(HERE/"stages.json",summary)


if __name__=="__main__":
    main()
