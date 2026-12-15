"""Post-hoc diagnostic. First in-budget encounter per arm/world, common keys at two HP settings."""
from rp_query import *
from rp_readback import decode
from rp_run import put


def freeze(out):
    source=JOB/"audit/development4.json.gz"
    data=read(source)
    roots=[]
    for g in data["groups"]:
        if g["arm"]=="A":
            continue
        entry=next((r for r in g["rows"] if r["inside"] and r["status"] in ("Death","Victory")
                    and any(f[0]==3 for f in r["fights_detail"])),None)
        if not entry:
            continue
        receipt=decode(g["summary"])["receipts"][entry["index"]]
        record=decode(receipt)
        assert entry["digest"]==record["file"]["sha256"]
        roots.append(dict(seed=g["seed"],arm=g["arm"],index=entry["index"],ref=receipt))
    plan=dict(roots=roots,source=pin(source),draws=3,fold="hp-control",until=END.timestamp()-900,
              limit=450,backend=pin(JOB/"build3/backend.json"),time=now().isoformat(),
              rule="first verified in-budget fight 3 per development C/D/E, without filtering its result")
    return put(out/"plan.json",plan)


def run(tag):
    check()
    verify_backend()
    out=JOB/"diagnostic"/tag
    ref=freeze(out)
    plan=decode(ref)
    lab=ReplayLab("build3",out/"runtime")
    initial=lab.cpu()
    results=[]
    try:
        for root in plan["roots"]:
            if time.time()>=plan["until"] or lab.cpu()-initial>=plan["limit"]:
                break
            receipt=decode(root["ref"])
            record=decode(receipt["file"])["record"]
            seed=root["seed"]
            assert record["verified"] and record["seed"]==seed
            w=record["world"]
            encounter=next(f for f in w["settled"] if f["boss"]==3)
            moves=[r for r in w["rows"] if r["step"]<encounter["entry_step"] and
                r["ov_pre"]["act"]==3 and r["ov"]["kind"]=="route"]
            row=moves[-1]
            state=row["ov_pre"]
            enemy=inspect(lab,seed,w,row)[-1]
            assert encounter["enc"]==enemy and state["phase"]=="MapChoice"
            info=dict(**root,enemy=enemy,hp=state["hp"],max=state["max"],step=row["step"],
                live_entry=encounter["entry"],live_exit=encounter["hp"],live_win=encounter["win"],pairs=[])
            for i in range(plan["draws"]):
                tests=[]
                modes=["actual","full"] if state["hp"]!=state["max"] else ["actual"]
                for hp in modes:
                    assay=measure(lab,seed,w,row,enemy,i,plan["fold"],hp)
                    t=assay["label"]
                    assert t["assigned"]==state["max" if hp=="full" else "hp"]
                    target=out/f"{len(results):02d}-{i}-{hp}.json.gz"
                    raw=put(target,assay)
                    proof=decode(raw)
                    assert proof["label"]==t and proof["proof"]["verified"]
                    tests.append(dict(**t,raw=raw))
                assert len({(t["key"],t["actor"]) for t in tests})==1
                info["pairs"].append(tests)
            results.append(info)
            print(seed,info["arm"],enemy,state["hp"],state["max"],round(lab.cpu()-initial,1),flush=True)
        print(put(out/"result.json",dict(plan=ref,rows=results,cpu=lab.cpu()-initial)))
    finally:
        lab.close()


if __name__=="__main__":
    run(sys.argv[1])
