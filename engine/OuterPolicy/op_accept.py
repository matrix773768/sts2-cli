"""Prove disabled and identity control reproduce the promoted strategy."""
from collections import Counter
import sys

from op_paths import OUT, RAW, open_pin, read, save, sha


def acceptance():
    import torch
    import official20
    import ov_check
    torch.set_num_threads(1)
    # The upstream check is read-only until publication. Redirect that receipt
    # into this experiment and retain the originally archived upstream result.
    saved=ov_check.save
    try:
        ov_check.save=lambda path,data: save(OUT/path.name,data)
        ov_check.sealed_inference()
    finally:
        ov_check.save=saved
    receipt=read(OUT/"play-engineering.json")
    assert not any(k.endswith("/engine_error") for k in receipt["counts"])
    rows=[r for part in receipt["parts"] for r in read(open_pin(part["raw"]))]
    counts=Counter()
    for row in rows:
        a=row["arms"]["Official"]["world"]
        b=row["arms"]["Identity"]["world"]
        for k in ("tape","status","end","settled","ov_fights","ov_end","all_card_picks"):
            assert a[k]==b[k],(row["seed"],k)
        counts.update(x["kind"] for x in row["arms"]["OV1-All"]["model_requests"] if x["reason"]=="scored")
    assert set(counts)=={"route","card","rest","smith"}
    official20.RAW=RAW/"official-parity-runtime"
    official20.RAW.mkdir(parents=True,exist_ok=True)
    lab=official20.BattleKernel()
    normalized=[]
    try:
        for row in rows[:4]:
            source=row["arms"]["Official"]
            a=source["world"]
            b,info=lab.actual(row["seed"],trace=True)
            assert info["verified"]
            for k in ("tape","status","end","picks","all_card_picks"):
                assert a[k]==b[k],(row["seed"],k)
            for aa,bb in zip(a["settled"],b["settled"],strict=True):
                # Local card-table numbering is scoped to the collector.
                assert [a["cards"][i] for i in aa["deck"]]==[b["cards"][i] for i in bb["deck"]]
                keep=aa.keys()-{"cs","deck"}
                assert all(aa[k]==bb[k] for k in keep),(row["seed"],aa["enc"])
            assert source["result"]["proof"]["entries"]==info["proof"]["entries"]
            normalized.append(dict(seed=row["seed"],tape_steps=len(a["tape"]),fights=len(a["settled"]),
                                   conditional_B=info["b_label_verified"],conditional_C=info["c_label_verified"]))
    finally:
        lab.close()
    save(OUT/"engineering-acceptance.json",dict(identity_worlds=len(rows),formal_parity=normalized,scored=counts,
         source=sha(OUT/"play-engineering.json"),old_parity=sha(OUT/"sealed-inference-check.json"),
         normalization="native physical tape and independent entries; resolve per-collector card identifiers in permanent decks"))
    save(OUT/"selection-rules.json",dict(
        scope="Route if All minus Official or Route is at most -0.025 with upper 95% interval below -0.01, or >1% of eligible All menus fail to score; otherwise all",
        readout="M if average of Direct and Growth paired M-W clear improvement is >= 0.005 and neither loses > 0.025; otherwise W",
        fallback="official then smallest physical ID on ties; official on absent projection or nonfinite prices; scope fixed per comparison",
        primary="Act-I clear",case_selection="first discordant outcome by model, result direction and first differing menu",
        sample="largest of 4096, 2048, 1024 fitting the measured runtime and a 25% reserve before confirmation"))
    print("Engineering proof passed",dict(counts),flush=True)


def menus():
    from op_play import Lab, MATERIAL
    from native22 import p
    basis=read(OUT/"play-engineering.json")
    selected=Counter()
    roots=[]
    for part in basis["parts"]:
        for row in read(open_pin(part["raw"])):
            run=row["arms"]["OV1-All"]
            w=run["world"]
            for r in w["rows"]:
                kind=r["ov"]["kind"]
                if kind=="fixed" or selected[kind]>=2 or len(r["ov"]["candidates"])<2:
                    continue
                roots.append((row["seed"],w,r))
                selected[kind]+=1
    assert set(selected)=={"route","card","rest","smith"}
    lab=Lab()
    checked=[]
    try:
        for seed,w,r in roots:
            step=r["step"]
            candidates=r["ov"]["candidates"]
            jobs=[p.full(seed,ov_transcript=w["tape"][:step]+[c["id"]]) for c in candidates]
            nodes=w["maps"][r["pre"]["map"]]
            all_results=lab.outer_proof.check(jobs)
            for candidate,proof in zip(candidates,all_results,strict=True):
                replay=proof["ov_transcript"]
                state=replay["outside"][-1]
                assert replay["steps"]==step+1 and state["step"]==step,proof
                assert state["pre"]==r["ov_pre"] and state["menu"]==r["menu"] and state["mask"]==r["mask"]
                opt=candidate["id"]
                assert opt!=state["mask"] and state["menu"][opt]==candidate["action"]
                if candidate["node"] is not None:
                    assert candidate["node"] in state["pre"]["moves"]
                    assert nodes[candidate["node"]][0]==state["post"]["pos"]
                if candidate["projection"] is not None:
                    assert candidate["projection"]=={k:state["post"][k] for k in MATERIAL}
            checked.append(dict(seed=seed,step=step,kind=r["ov"]["kind"],native_count=len(candidates),
                                unvisited_count=len(candidates)-1,ids=[c["id"] for c in candidates]))
    finally:
        lab.close()
    save(OUT/"candidate-acceptance.json",dict(roots=checked,source=sha(OUT/"play-engineering.json"),
                                      public_structure="fixed snapshot allowlist; route bound before entering, hidden outcome read only in proof"))
    print("independently verified native candidate projections",sum(r["native_count"] for r in checked),flush=True)


if __name__=="__main__":
    menus() if "--menus" in sys.argv else acceptance()
