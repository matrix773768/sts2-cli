#!/usr/bin/env python3
"""F11 v1.1. Exact miniature examples and optional checks of declared audit rows.
No game, model, simulator or hidden state access. Python 3.10+; standard library.
"""
import argparse
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction as F
import json
import math
from pathlib import Path


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("invalid example escaped rejection")


def mix(rows):
    # Positive, negative, unknown are logically different. None denotes no number.
    check(rows and sum(p for p, _, _ in rows) == 1, "incomplete mass")
    lower = missing = m1 = m2 = F(0)
    known = True
    for p, state, val in rows:
        check(0 < p <= 1 and state in ("yes", "no", "unknown"), "bad branch")
        if state == "yes":
            lower += p
            if val is None:
                known = False
            else:
                m1 += p * val
                m2 += p * val * val
        else:
            check(val is None, "amount is undefined")
            missing += p if state == "unknown" else 0
    out = {"p_lo": lower, "p_hi": lower + missing, "m1": None,
           "m2": None, "mean_if_yes": None, "var_if_yes": None}
    if known and not missing:
        out.update(m1=m1, m2=m2)
        if lower:
            out.update(mean_if_yes=m1 / lower,
                       var_if_yes=m2 / lower - (m1 / lower) ** 2)
    return out


def prefixes(cards, energy=2, attack=0, block=0, path=()):
    # Toy deterministic cards (identifier, energy price, attack, block).
    yield path, attack, block
    for i, (cid, cost, d, b) in enumerate(cards):
        if cost <= energy:
            yield from prefixes(cards[:i]+cards[i+1:], energy-cost, attack+d,
                                block+b, path+(cid,))


def solve(cards, d, b, complete_first=None):
    all_first = {k for k, cost, *_ in cards if cost <= 2}
    check(len(all_first) == len(cards), "toy hand needs distinct affordable IDs")
    done = all_first if complete_first is None else set(complete_first)
    check(done <= all_first and d > 0 and b > 0, "bad toy domain")
    paths = [path for path, dmg, blk in prefixes(cards)
             if path and path[0] in done and dmg >= d and blk >= b]
    good = {path[0] for path in paths}
    return {"answer": "yes" if good else ("no" if done == all_first else "unknown"),
            "good": sorted(good), "bad": sorted(done-good),
            "unknown": sorted(all_first-done), "paths": sorted(paths)}


def check_config(cfg):
    check(cfg["version"] == "1.1" and cfg["fit"]["main"] == "KB", "wrong design")
    check(cfg["fit"]["design_fields"] == ["ability_pretrain","ability_finetune",
                                           "W_pretrain","W_finetune"], "field order")
    for arm, mask in {"KA":[1,1,0,0], "KB":[1,1,1,0], "K0":[0,0,0,0]}.items():
        check(cfg["fit"]["design"][arm] == mask, "arm mismatch " + arm)
    for k in ("allow_online_conditional_actions", "allow_online_witness_access",
              "allow_post_reveal_inputs_at_C"):
        check(cfg["release"][k] is False, "forbidden access: " + k)
    check(cfg["ability"]["W_is_offline_only"] is True, "W must be offline")
    check(cfg["event_contract"]["unknown_as_negative"] is False, "unknown is not no")
    check(cfg["confirm"]["inference_W_calls_required"] == 0, "W call policy")
    check(cfg["confirm"]["primary_pair"] == ["Plan-Leaf[KB]", "Plan"], "main pair")
    check(cfg["confirm"]["fixed_root_training_pair"] ==
          ["Plan-Leaf[KB]", "Plan-Leaf[KA]"], "transfer pair")


def audit(rows, tol):
    """Compare three trace versions and swapped hidden-conditions replicas.
    The independent caller must also verify completeness, hashes and actual calls.
    """
    check(math.isfinite(tol) and tol >= 0, "bad tolerance")
    variants = {"disabled", "randomized", "stripped"}
    groups = defaultdict(dict)
    invariants = {}
    for row in rows:
        for k in ("case", "swap", "variant", "input_hash", "questions_hash",
                  "trial_stream", "commit_hash"):
            check(isinstance(row[k], str) and row[k].strip(), "missing " + k)
        key = row["case"], row["swap"]
        variant = row["variant"]
        check(variant in variants and variant not in groups[key], "duplicate or bad variant")
        check(type(row["w_calls"]) is int and row["w_calls"] == 0, "W was called")
        check(row["label_read"] is False and row["hidden_read"] is False, "prohibited read")
        if variant == "stripped":
            check(row["has_w_weights"] is False, "W still in export")
        pred = row["quotes"]
        check(isinstance(pred, list) and pred and all(type(x) in (int, float) and
              math.isfinite(x) for x in pred), "invalid quotes")
        ids = tuple(row[k] for k in ("input_hash", "questions_hash", "trial_stream", "commit_hash"))
        ref, q = invariants.setdefault(key[0], (ids, pred))
        check(ids == ref and len(pred) == len(q) and
              all(abs(x-y) <= tol for x, y in zip(pred, q)), "invariance failed")
        groups[key][variant] = True
    check(groups and all(set(v) == variants for v in groups.values()), "missing trace")
    for case in invariants:
        check(len({s for c,s in groups if c == case}) >= 2, "need two hidden swaps")
    return {"cases": len(invariants), "swap_groups": len(groups),
            "audit_rows": len(rows), "passed_declared_checks_only": True}


def example():
    return [dict(case="root1", swap=s, variant=v, input_hash="p1", questions_hash="q1",
                 trial_stream="t1", commit_hash="a1", w_calls=0, hidden_read=False,
                 label_read=False, has_w_weights=(v != "stripped"), quotes=[25.25,26.5])
            for s in ("h1","h2") for v in ("disabled","randomized","stripped")]


def test():
    u = F(1,4)
    result = mix([(2*u,"yes",18),(u,"yes",6),(u,"no",None)])
    check(result == dict(p_lo=3*u,p_hi=3*u,m1=F(21,2),m2=171,
                         mean_if_yes=14,var_if_yes=32), "conditional moments")
    r = mix([(F(p,10),"yes",a) for p,a in zip((4,3,2,1),(20,15,10,5))])
    check((r["mean_if_yes"],r["var_if_yes"]) == (15,25), "full moments")
    check(mix([(F(1),"no",None)])["mean_if_yes"] is None, "empty success")
    partial = mix([(u,"yes",8),(u,"no",None),(2*u,"unknown",None)])
    check((partial["p_lo"],partial["p_hi"],partial["m1"]) == (u,3*u,None), "bounds")
    check(mix([(F(1),"yes",None)])["m1"] is None, "missing optimum")
    rejects(lambda: mix([(u,"no",None)]))
    rejects(lambda: mix([(F(1),"no",0)]))
    first = (("bigD",2,20,0),("bigB",2,0,20))
    second = first + (("d",1,9,0),("b",1,0,9))
    a,b = (solve(h,9,9) for h in (first,second))
    check(a["answer"] == "no" and b["good"] == ["b","d"] and
          len(b["paths"]) == 2, "joint query and all witnesses")
    # With a single correct proof we know feasibility, not uniqueness.
    part = solve(second,9,9,["d"])
    check(part["answer"]=="yes" and "b" in part["unknown"] and not part["bad"],
          "incomplete action search")
    check(solve(second,9,9,["bigD"])["answer"]=="unknown", "unobserved solution")
    check(solve(second,10,9)["answer"]=="no", "tighter requirement")
    for hand in (first,second):
        for i in range(5):
            for j in range(5):
                check(max(i*d+j*b for _,d,b in prefixes(hand)) == 20*max(i,j),
                      "support function")
    # One pre-reveal commitment shared by both worlds vs a decision after reveal.
    wins = ((1,0),(0,1))
    before = max(sum(F(w[a],2) for w in wins) for a in range(2))
    after = sum(F(max(w),2) for w in wins)
    check((before,after) == (F(1,2),1), "observation timing")
    trace = example()
    good = audit(trace,0)
    for patch in (dict(w_calls=1),dict(label_read=True),dict(hidden_read=True),
                  dict(has_w_weights=True),dict(input_hash="other"),dict(quotes=[1.0,2]),
                  dict(commit_hash="other"),dict(questions_hash="other")):
        broken = deepcopy(trace)
        broken[-1].update(patch)
        rejects(lambda: audit(broken,0))
    rejects(lambda: audit(trace[:-1],0))
    rejects(lambda: audit(trace[:3],0))
    rejects(lambda: audit(trace+trace[:1],0))
    return dict(self_test="passed", moments=result, unknown_bounds=partial, first=a, second=b,
                partial=part, before=before, after=after, toy_trace=good)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    opts=parser.add_mutually_exclusive_group(required=True)
    opts.add_argument("--self-test",action="store_true")
    opts.add_argument("--example",action="store_true")
    opts.add_argument("--audit",metavar="JSONL")
    opts.add_argument("--config",metavar="JSON")
    parser.add_argument("--atol",type=float,default=0.0)
    args=parser.parse_args()
    if args.example:
        for row in example():
            print(json.dumps(row))
        return
    if args.self_test:
        result=test()
    elif args.config:
        check_config(json.loads(Path(args.config).read_text(encoding="utf-8-sig")))
        result={"design_fields":"passed","is_a_frozen_run_check":False}
    else:
        rows=[json.loads(line) for line in Path(args.audit).read_text(
            encoding="utf-8-sig").splitlines() if line.strip()]
        result=audit(rows,args.atol)
    print(json.dumps(result,indent=2,default=str,allow_nan=False))


if __name__ == "__main__":
    main()
