"""Restore the public decision state immediately before an archived physical action."""
from argparse import ArgumentParser
import json
import re
import sys
from uuid import uuid4

from review_capture import observe
from review_index import read_gzip
from review_job import HERE, ROOT, open_pin, read


def physical_hash(actions):
    h=0
    mask=(1<<64)-1
    for a in actions:
        h=(((h<<7)&mask)|(h>>57))^a
    return h


def restore(label, step, view="decision"):
    assert re.fullmatch(r"case-(0[1-9]|1[0-2])",label), "Scope is case-01 through case-12"
    ref=read(HERE/label/"evidence.json")
    data=read_gzip(ref["raw"])
    tape=data["run"]["tape"]
    if not 0<=step<len(tape):
        raise ValueError(f"Step must be on the archived physical tape (0 through {len(tape)-1})")
    seed=ref["original"]["seed"]
    path=ROOT/("root-"+uuid4().hex+".json")
    request=path.with_suffix(".input.json")
    try:
        row,=observe(open_pin(ref["native_replay"]),[dict(seed=seed,tape=tape[:step],until=step)],path)
    finally:
        path.unlink(missing_ok=True)
        request.unlink(missing_ok=True)
    assert row["steps"]==step and row["hash"]==physical_hash(tape[:step])
    public=row["end"]
    outside=next((r for r in data["run"]["rows"] if r["step"]==step),None)
    combat=next((r for r in data["observed"]["actions"] if r["step"]==step),None)
    if outside is not None:
        assert public["run"]==outside["ov_pre"] and public["menu"]==outside["menu"] and public["mask"]==outside["mask"]
        visible_offers=outside["offers"]
        atlas=outside["pre"]["map"]
        visible_map=data["run"]["maps"][atlas] if isinstance(atlas,int) else None
    elif combat is not None:
        assert public==combat["before"]
        visible_offers=None
        visible_map=None
    else:
        matched=[a for fight in data["run"]["settled"] for a in fight["actions"] if a[0]==step]
        (i,n,action),=matched
        assert tape[step]==n and public["menu"][n]==action and public["mask"]!=n
        visible_offers=None
        visible_map=None
    restored=dict(case=label,step=step,seed=seed,public=public,
                  visible_offers=visible_offers,visible_map=visible_map,
                  legal=[dict(native=i,label=a) for i,a in enumerate(public["menu"]) if i!=public["mask"]])
    if view=="result":
        restored.update(actual=dict(native=tape[step],label=public["menu"][tape[step]]),
              outside_post=outside["ov_post"] if outside else None,
              combat_post=combat["after"] if combat else None,
              c_boundary=[b for fight in data["run"]["settled"] for i,b in fight["cs"] if i==step],
              search=next((q for q in data["search"] if q["step"]==step),None),
              actor=next((a for a in data["actor"] if a["step"]==step),None),
              bxl=next((a for a in data["bxl"] if a["step"]==step),None),
              rep5=next((a for a in data["outside_scores"] if a["step"]==step),None),
              conditions=[q for label in ("b_quotes","c_quotes") for q in data[label] if q["step"]==step])
    return restored


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("step",type=int)
    parser.add_argument("--view",choices=("decision","result"),default="decision")
    cli=parser.parse_args()
    value=restore(cli.case,cli.step,cli.view)
    sys.stdout.buffer.write((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode())


if __name__=="__main__":
    main()
