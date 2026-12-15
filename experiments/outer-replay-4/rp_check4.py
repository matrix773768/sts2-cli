"""Validate both physical quote schemas. Missing C estimates are never scored or passed."""
from domain4 import *


def accounted(q,row):
    counts=row["proof"]["counts"]
    for k in "bc":
        valid=q.get(k+"_verified",0)
        total=q.get(k+"_samples",0)
        assert counts.get(k+"_passed",0)==counts.get(k+"_submitted",0)==valid
        if valid==total:
            continue
        dropped=0
        for offer in row["result"][k+"_receipts"]:
            for sample in offer["samples"]:
                if sample.get("failure"):
                    assert sample["failure"]==sample["status"]=="ConditionalPublicMismatch"
                    assert not offer["applied"] and not sample["verified"]
                    if k=="b":
                        assert offer["quote"] is None
                    else:
                        assert offer["estimates"]=={} and offer["chosen"]==offer["actor"]
                    assert not sample["actions"] and not sample["physical"] and not sample["search"]
                    assert sample["rejected_public_fields"]
                    dropped+=1
        assert valid+dropped==total


def tests():
    from copy import deepcopy
    for k in "bc":
        v=dict(status="ConditionalPublicMismatch",failure="ConditionalPublicMismatch",physical=0,
               search=0,actions=[],verified=False,rejected_public_fields=["top"])
        ref=dict(samples=[v],actor=0,chosen=0,applied=False)
        ref.update({"estimates":{}} if k=="c" else {"quote":None})
        q={k+"_samples":1}
        def check_case(z):
            accounted(q,dict(proof={"counts":{}},result={k+"_receipts":[z]}))
        check_case(ref)
        for bad in (dict(applied=True),dict(samples=[dict(v,actions=[0])]),
                    {"estimates":{"F":1}} if k=="c" else {"quote":.1}):
            try:
                check_case(dict(ref,**bad))
            except AssertionError:
                continue
            raise AssertionError("accepted invalid quote")
