"""Small, isolated terminal-boss diagnostic. Does not modify the scoring run or fit."""
from rp_tactical import *


def gate(tag):
    check()
    verify_backend()
    home=JOB/"diagnostic"/tag
    source=JOB/"diagnostic/hp1/result.json"
    pool=read(source)["rows"]
    chosen=[]
    used=set()
    for enemy in sorted({r["enemy"] for r in pool}):
        eligible=[r for r in pool if r["enemy"]==enemy and not r["live_win"]]
        for r in sorted(eligible,key=lambda x:(-x["live_entry"]/x["max"],x["seed"],x["arm"])):
            if r["seed"] in used:
                continue
            chosen.append(r)
            used.add(r["seed"])
            if sum(v["enemy"]==enemy for v in chosen)==3:
                break
    verify384,digest=validator()
    plan=put(home/"plan.json",dict(parent=pin(source),limit=[96,384],code=digest,
        rule="first live Act 3 boss failures in hp1, top entrance HP / map max by enemy, up to 3 distinct worlds",
        selection=[{k:r[k] for k in ("seed","arm","index","ref","enemy","live_entry","max")} for r in chosen]))
    lab=Diagnostic("build3",home/"runtime")
    rows=[]
    try:
        for row in chosen:
            raw=decode(row["ref"])
            old=decode(raw["file"])["record"]["world"]
            target=old["settled"][-1]
            assert target["boss"]==3 and not target["win"] and target["entry"]==row["live_entry"]
            before=len(old["settled"])-1
            prefix=old["tape"][:target["entry_step"]]
            def respond(req):
                i=req["step"]
                return receipt(req,prefix[i] if i<len(prefix) else req["decision"]["base"])
            for limit in (96,384):
                assert time.time()<END.timestamp()-900
                lab.limit=limit
                tp8_natural_run.validate_policy=tp8_validate.validate_policy if limit==96 else verify384
                result=lab.play(raw["seed"],respond,prefix)
                w=result["world"]
                assert result["verified"] and w["status"] in ("Death","Victory")
                assert w["settled"][:before]==old["settled"][:before]
                assert w["ov_fights"][before]["entry"]==old["ov_fights"][before]["entry"]
                actual=w["settled"][before]
                assert all(actual[k]==target[k] for k in ("before","deck","enc","entry_step","entry","boss"))
                if limit==96:
                    assert w["tape"]==old["tape"] and w["settled"]==old["settled"]
                ref=put(home/f'{row["seed"]}-{limit}.json.gz',result)
                assert decode(ref)["verified"]
                item=dict(seed=row["seed"],arm=row["arm"],index=row["index"],enemy=target["enc"],
                        limit=limit,entry=target["entry"],exit=actual["hp"],win=actual["win"],
                        moves=len(actual["actions"]),status=w["status"],stages=result["proof"]["stages"],
                        payload=ref,searches=result["search"]["transitions"],
                        cpu=result["cpu_run"]+result["cpu_proof"])
                rows.append(item)
                print(row["seed"],item["enemy"],item["entry"],limit,item["exit"],item["status"],flush=True)
    finally:
        tp8_natural_run.validate_policy=tp8_validate.validate_policy
        lab.close()
    print(put(home/"result.json",dict(plan=plan,rows=rows)))


if __name__=="__main__":
    gate(sys.argv[1])
