"""Diagnose common-candidate value differences with already verified A32 labels."""
from collections import Counter
from statistics import mean

from learn_paths import HARD,OUT,PINS,RAW,ROOMS,bind,clock,delta,pinned,read,save,sha
from metrics import paired


def model_pins():
    models={"old":PINS["value"]}
    for a in ("V16384","V65536"):
        models[a]=read(HARD/f"battle-{a}.json")["definition"]["weight"]
    for arm in ("A","B"):
        q=OUT/f"preselect-{arm}-A32.json"
        if q.exists():
            slot=read(q)
            models[f"J-{arm}-{slot['step']}"]=slot["checkpoint"]
    return models


def run():
    from pipeline import p

    begin=clock()
    source=HARD/"diagnostic.json"
    index=read(source)
    rows=[r for f in index["finished"] for r in read(pinned(f))]
    tags=model_pins()
    teacher_file=OUT/"teacher-rank.json"
    extra={}
    if teacher_file.exists():
        for a in read(teacher_file)["teachers"]:
            extra[a["teacher"]+" 原世界"]={(x["seed"],x["offset"]):x["gain"]
                for x in read(pinned(a["source"]))["rows"] if x["gain"] is not None}
    evaluator=p.value()
    ranked=[]
    diffs=[]
    for row in rows:
        targets={a:z["gain"] for a,z in row["labels"].items()}
        key=(row["job"]["seed"],len(row["job"]["prefix"]))
        targets.update({a:m[key] for a,m in extra.items() if key in m})
        if targets.get("A32") is None:
            continue
        ranked.append(dict(seed=row["job"]["seed"],offset=len(row["job"]["prefix"]),room=row["root_kind"],
                            targets=targets,old_full_pair=[o["old"] for o in row["plans"]],
                            paths=[p["trace"] for p in row["plans"]],scores={},flags=row["flags"]))
    checked=[row for row in rows if row["labels"].get("A32",{}).get("gain") is not None]
    for label,pin in tags.items():
        evaluator.model.load_state_dict(p.torch.load(pinned(pin),map_location="cpu",weights_only=False)["model"])
        for row,out in zip(checked,ranked,strict=True):
            assert out["seed"]==row["job"]["seed"] and out["offset"]==len(row["job"]["prefix"])
            boards=[o["board"] for o in row["plans"]]
            scores=evaluator.values(boards,row["deck"])
            out["scores"][label]=scores
            if label=="old":
                diffs.extend(abs(a-b) for a,b in zip(out["old_full_pair"],scores,strict=True))
    report={}
    for room in ROOMS:
        report[room]={}
        for label in ("A32","U5313",*extra):
            available=[r for r in ranked if r["room"]==room and r["targets"].get(label) is not None]
            if not available:
                continue
            result={}
            for model in tags:
                errs=[]
                disagreements=Counter()
                alt_gain=[]
                for q in available:
                    vs=q["scores"][model]
                    gain=vs[1]-vs[0]
                    target=q["targets"][label]
                    errs.append(gain-target)
                    disagreements["nonzero"]+=bool(gain and target)
                    disagreements["agree"]+=bool(gain and target and (gain>0)==(target>0))
                    disagreements["changed"]+=gain>0
                    alt_gain.append(dict(seed=q["seed"],offset=q["offset"],room=room,entry=0,
                                         hp=target if gain>0 else 0.))
                witness=paired(alt_gain,[dict(q,hp=0.) for q in alt_gain])
                result[model]=dict(mae=mean(map(abs,errs)),rmse=mean(x*x for x in errs)**.5,bias=mean(errs),
                                   signs=dict(disagreements),effect=witness)
            report[room][label]=result
    raw=RAW/"rank-diagnostic.json.gz"
    save(raw,ranked)
    save(OUT/"rank-diagnostic.json",dict(source=sha(source),identity=tags,results=report,rows=len(ranked),
        max_old_pair_vs_full_menu_abs=max(diffs),witness=bind(raw),wall=delta(begin,clock()),
        evidence="12I development; the original two alternatives and true A32 or U5313 suffixes; identical two-row score shape for all weights"))
    print("Ranked",len(ranked),"common candidate pairs",flush=True)

if __name__=="__main__":
    run()
