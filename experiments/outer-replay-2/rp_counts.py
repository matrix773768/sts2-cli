"""Distinguish an unavailable quote from a submitted condition world."""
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
                    assert sample["failure"]=="ConditionalPublicMismatch",sample.get("failure")
                    assert not offer["applied"] and offer["quote"] is None
                    assert not sample["actions"] and not sample["physical"] and not sample["search"]
                    dropped+=1
        assert valid+dropped==total
