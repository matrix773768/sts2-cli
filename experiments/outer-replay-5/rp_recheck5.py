"""Recompute the fixed-opening audit from the stored FULL records, with no simulations."""
from rp_proof5 import *
from rp_chain import label


def verify():
    gate(120000000,False)
    path=JOB/"tactical/complete.json.gz"
    book=read(path)
    panel=read_ref(book["plan"])["tactical"]["entries"]
    assert len(panel)==len(book["refs"])==60
    assert book["code"]==sha(HERE/"rp_duel5.py")
    counts=defaultdict(Counter)
    tests()
    for rec,task in zip(book["refs"],panel,strict=True):
        details=tracked(rec)
        assert task==details["assignment"]
        record=read_ref(task["ref"])
        assert record["verified"] and record["identity"]=="O96-SF8"
        tape=record["world"]["tape"]
        cut=details["cut"]
        prefix=tape[:cut]
        assert details["prefix"]==sig(prefix) and sig(tape)==task["trace"]
        a,b=details["pair"]
        assert (a["level"],b["level"])==(96,384) and a["opening"]==b["opening"]
        for row in (a,b):
            obj=tracked(row["ref"])
            assert obj["verified"] and obj["identity"]==record["identity"] and obj["seed"]==task["seed"]
            assert obj["draw"]==record["draw"] and obj["policy_seed"]==task["actor"]
            assert obj["status"]==row["status"] and obj["search"]==row["profile"]
            # In-memory enemy pairs are tuples. Compare their canonical on-disk arrays.
            assert obj["world"]["tape"][:cut]==prefix and sig(label(obj)[-1])==sig(row["mark"])
            assert row["mark"]["enemy"]==task["enemy"] and row["mark"]["hp"]==task["hp"]
            if row["level"]==96:
                assert tape==obj["world"]["tape"]
            assert sig(obj["world"]["tape"])==row["trace"]
            accounted(obj["search"],obj)
            q=counts["tactical-"+str(row["level"])]
            count(q,obj["search"])
            q.update(dict(n=1,fights=1,play=obj["cpu_run"],proof=obj["cpu_proof"],
                     victory=int(row["mark"]["won"]),stored=row["ref"]["bytes"]))
    print(counts)
    print(put5(INDEX/"tactical.json.gz",dict(groups=dict(counts),pins=[pin(path)],
                pair_metadata_bytes=sum(v["bytes"] for v in book["refs"]),
                code=sha(HERE/"rp_recheck5.py"),at=now().isoformat())))


if __name__=="__main__":
    verify()
