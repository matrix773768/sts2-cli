"""Check the first behavior difference introduced by the Act II event compatibility."""
from collections import Counter
import gzip

import orjson

from act2_entry import named_run, open_pin, pin, read, save


def run(output,before,after):
    past=named_run(before)/"result.json"
    current=named_run(after)/"result.json"
    olds=read(past)["parts"]
    news=read(current)["parts"]
    counts=Counter()
    events=[]
    for old_part,new_part in zip(olds,news,strict=True):
        pair=[orjson.loads(gzip.decompress(open_pin(p["raw"]).read_bytes())) for p in (old_part,new_part)]
        for old,new in zip(*pair,strict=True):
            assert old["seed"]==new["seed"] and old["arms"].keys()==new["arms"].keys()
            for arm,witness in old["arms"].items():
                extension=new["arms"][arm]
                assert witness["verified"] and extension["verified"], (old["seed"],arm)
                a,b=witness["world"],extension["world"]
                stop=a["steps"]
                assert a["tape"]==b["tape"][:stop], (old["seed"],arm,"first difference preceded the Sphere")
                if witness["status"]=="UnsupportedMechanism":
                    assert "CrystalSphereDigMenu" in a["status"]
                    fallback=b["act2_fallbacks"][0]
                    outside=next(r for r in b["rows"] if r["step"]==stop)
                    assert fallback["step"]==stop and fallback["native"]==a["act2_attempted_action"]
                    assert outside["ov_pre"]==a["ov_end"]
                    assert extension["status"] in ("Boss2Clear","Death")
                    counts["resumed"]+=1
                    counts[f'resumed/{extension["status"]}']+=1
                    events.append(dict(arm=arm,seed=old["seed"],pre=outside["ov_pre"],post=outside["ov_post"],
                        offered=outside["menu"],action=outside["menu"][outside["action"]],proof=extension["verification"],
                        fallback=fallback,status=extension["status"]))
                else:
                    assert a["tape"]==b["tape"] and a["ov_end"]==b["ov_end"]
                    assert witness["status"]==extension["status"] and not b["act2_fallbacks"]
                    counts["exact_without_fallback"]+=1
    save(output/"result.json",dict(before=pin(past),after=pin(current),counts=counts,events=events))
