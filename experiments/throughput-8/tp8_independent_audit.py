"""Audit each natural Early-C switch against O96 on the same native root."""
from argparse import ArgumentParser
from collections import Counter

from tp8_validate import without_times
from tp8_build import ROOT, open_pin, pin, read, save
from tp8_mechanism import c_actions, c_offer, comparable, early, first_root, receipts, selected


def contrast(origin, old):
    menu=origin["quote"]
    reference=old["menu"]
    return dict(kind="A_C" if old["c"] else "C_plan" if old["path"] else "B_new_endpoint" if old["options"] else "D_other",
        changed_first=old["actual"]!=origin["first"],c_menu_diff=old["c"] and reference!=menu,
        c_omitted=sorted(set(reference)-set(menu)) if old["c"] else [],
        old_endpoints=old["options"],steps_saved=old["steps"]-32,old=old)


def direct(proof, q, step):
    c=c_offer(proof,step)
    index=selected(q)
    return dict(c=bool(c),menu=c_actions(c),actual=proof["actions"][step],options=q["count"],
        steps=q["stats"]["steps"],path=q["options"][index]["actions"] if index is not None else None,
        wall_ns=q["generation_ns"],actor=q["actor"],
        sample_count=len(c["samples"]) if c else 0,sample_physical=sum(x["physical"] for x in c["samples"]) if c else 0)


def freeze(name,reference,study):
    a,b=(read(ROOT/key/"tp8-validated.json.gz") for key in (reference,study))
    assert a["panel"]==b["panel"]
    plan=read(open_pin(a["panel"]))
    originals={r["id"]:r for r in plan["cases"]}
    left,right=({r["id"]:r["file"] for r in m["rows"]} for m in (a,b))
    roots,matched=[],[]
    control=Counter()
    for cid in sorted(right):
        old=read(open_pin(left[cid]))["proof"]
        body=read(open_pin(right[cid]))
        new=body["proof"]
        assert old["entry"]==new["entry"],cid
        old_by_step={q["step"]:q for q in old["queries"]}
        previous={kind:{row["step"]:row for row in old[kind]} for kind in ("conditional_B","conditional_C")}
        proposed={kind:{row["step"]:row for row in new[kind]} for kind in ("conditional_B","conditional_C")}
        for q in new["queries"]:
            step=q["step"]
            common=step in old_by_step and old["actions"][:step]==new["actions"][:step]
            if not early(q):
                if common:
                    assert without_times(q)==without_times(old_by_step[step]),(cid,step)
                    for kind in previous:
                        assert without_times(previous[kind].get(step))==without_times(proposed[kind].get(step)),(cid,step,kind)
                    assert old["actions"][step]==new["actions"][step],(cid,step)
                    control["common_non_trigger"]+=1
                continue
            root=first_root(originals[cid],body,q,"early")
            origin=root["origin"]
            if not common:
                root["id"]=len(roots)
                roots.append(root)
                continue
            counterpart=old_by_step[step]
            assert counterpart["actor"]==q["actor"] and counterpart["legal"]==q["legal"]
            assert counterpart["prefixes"][:len(q["prefixes"])]==q["prefixes"]
            entry=contrast(origin,direct(old,counterpart,step))
            matched.append(dict(case=cid,step=step,origin=origin,evidence=[left[cid],right[cid]])|entry)
    out=ROOT/name
    out.mkdir(exist_ok=False)
    save(out/"matched.json.gz",dict(rows=matched,common=dict(control),total=len(matched)+len(roots),
        inputs=[pin(ROOT/key/"tp8-validated.json.gz") for key in (reference,study)]))
    save(out/"panel.json.gz",{k:plan[k] for k in ("policy","binary","proof")}|dict(cases=roots))
    print(len(matched),"directly matched",len(roots),"requiring exact root restarts",flush=True)


def summarize(name,restarted):
    source=ROOT/name
    matched=read(source/"matched.json.gz")
    roots=read(source/"panel.json.gz")["cases"]
    rows=matched["rows"]
    if roots:
        outcomes=receipts(restarted)
        assert outcomes.keys()=={r["id"] for r in roots}
        for case in roots:
            body=outcomes[case["id"]]
            origin=case["origin"]
            check=comparable(body,case)
            original=body["proof"]["queries"][0]
            assert check["actor"]==origin["actor"] and original["prefixes"][:len(origin["prefixes"])]==origin["prefixes"]
            rows.append(dict(case=origin["case"],step=origin["step"],origin=origin,restarted=case["id"])|contrast(origin,check))
    assert len(rows)==matched["total"]
    counts=Counter(r["kind"] for r in rows)
    result=dict(roots=len(rows),direct=len(rows)-len(roots),restarted=len(roots),counts=dict(counts),
        new_endpoints=sum(r["old_endpoints"] for r in rows),changed_first=sum(r["changed_first"] for r in rows),
        c_menu_diff=sum(r["c_menu_diff"] for r in rows),c_omitted=sum(len(r["c_omitted"]) for r in rows),
        steps_saved=sum(r["steps_saved"] for r in rows),matched=pin(source/"matched.json.gz"))
    save(source/"result.json",result)
    save(source/"contrasts.json.gz",rows)
    print(result,flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    parser=cli.add_subparsers(dest="mode",required=True)
    f=parser.add_parser("freeze")
    for field in ("name","reference","study"):
        f.add_argument(field)
    f=parser.add_parser("summarize")
    for field in ("name","restarted"):
        f.add_argument(field)
    args=cli.parse_args()
    assert all(x.isascii() and x.replace("-", "").isalnum() for x in vars(args).values())
    if args.mode=="freeze":
        freeze(args.name,args.reference,args.study)
    else:
        summarize(args.name,args.restarted)
