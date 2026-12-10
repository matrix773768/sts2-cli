"""Find independently verified same-entry, different-condition cases in finished FULL evidence."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from itertools import combinations

from state import ROOT, open_pin, pin, read, receipt
from summarize import load_rows
from bench import p


def digest(payload):
    return sha256(p.orjson.dumps(payload,option=p.orjson.OPT_SORT_KEYS)).hexdigest()


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("--receipt",default="rng-witness")
    args=cli.parse_args()
    assert all(name.isascii() and name.replace("-", "").isalnum() for name in (args.job,args.receipt))
    folder=ROOT/args.job
    run=read(folder/"result.json")
    panel=read(open_pin(run["panel"]))
    lookup={c["id"]:c for group in panel["menus"] for c in group["group"]}
    verified=load_rows(folder)[0]
    classes=defaultdict(list)
    for row in sorted(verified,key=lambda r:r["id"]):
        case=lookup[row["id"]]
        scenario=case["scenario"]
        group=case["menu"]["seed"],tuple(case["menu"]["tape"]),case["option"],scenario["encounter"],case["tier"]
        classes[group].append((scenario["key"],row))
    eligible=[group for group in classes.values() if len({key for key,_ in group})>1]
    witness=None
    closest=None
    observed=0
    for group in eligible[:128]:
        examined=[]
        for key,row in group[:6]:
            item=read(open_pin(row["file"]))
            assert item["proof"]["verified"] and item["proof"]["query"]["key"]==key
            examined.append((key,row,item["proof"]))
        observed+=len(examined)
        for (key_a,left,a),(key_b,right,b) in combinations(examined,2):
            if key_a==key_b:
                continue
            assert a["entry"]["source"]==b["entry"]["source"]
            first,second=(proof["entry"]["initial"]["board"] for proof in (a,b))
            fields=sorted(k for k in first.keys() | second.keys() if first.get(k)!=second.get(k))
            if closest is None or len(fields)<len(closest["different_public_fields"]):
                closest=dict(keys=[key_a,key_b],ids=[left["id"],right["id"]],files=[left["file"],right["file"]],
                     seed=a["seed"],act=left["act"],tier=left["tier"],encounter=a["query"]["enc"],
                     source_digest=digest(a["entry"]["source"]),initial_public=[digest(first),digest(second)],
                     different_public_fields=fields,tapes_equal=a["actions"]==b["actions"],
                     final_hp=[a["hp"],b["hp"]],ending_proofs=[left["digest"],right["digest"]])
            if not fields:
                witness=closest
                break
        if witness:
            break
    receipt(args.receipt,source=pin(folder/"result.json"),same_entry_key_groups=len(eligible),
            inspected_proofs=observed,equal_visible_start=witness,closest_visible_start=closest)


if __name__=="__main__":
    main()
