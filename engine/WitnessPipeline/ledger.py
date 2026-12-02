"""Assemble the committed timing ledger from trial receipts and external asset identities."""
import json
import platform
import sys
from statistics import median

from benchmark import P0
from pipeline import OUT
from build import BUILD, EXE, REPO
from common import assets, read, INDEX
from events import EVENT_EXE


def load(p):return json.loads(p.read_bytes())


def summarize(series,units):
    wall=median([x["wall"] for x in series])
    return dict(trials=series,median_s=wall,per_second={k:v/wall for k,v in units.items()})


def main():
    samples={m:[] for m in ("D","F","P1")}
    checks=[]
    for i in range(1,4):
        name=f"quiet-p1-{i}"
        trial=OUT/f"quiet-base{i}"
        for mode,passes in (("D","BE"),("F","F")):
            times=[load(trial/(c+".json"))["times"] for c in passes]
            ext=load(trial/mode/"extract-144-plain.json")
            capture=sum(t["publish"]+t["wall_ex_qa"] for t in times)
            samples[mode].append(dict(wall=capture+ext["wall"],capture=capture,
                 publish=sum(t["publish"] for t in times),index_s=ext["wall"],
                 index_phases={k:ext[k] for k in ("extract","episode_read","comparison","integrity")},
                 raw_bytes=sum(t["raw_bytes"] for t in times),prefix=sum(t["prefix"] for t in times),
                 executed_combat=sum(t["decisions"] for t in times),qa_excluded=sum(t["qa_digest"] for t in times)))
        samples["P1"].append(load(OUT/(name+".json")))
        checks.append(load(OUT/(name+"-verified.json")))
    assert checks[0]==checks[1]==checks[2]
    counts=checks[0]["counts"]
    units=dict(battles=288,roots=144,decisions=7112,**counts)
    snapshot=load(OUT/"snapshots.json")
    for k in ("2","4","8"):
        row=snapshot[k]
        row["unique_branches"]=len(row.pop("attempts"))
    primary=OUT/"quiet-p1-3"
    archive=[assets.entry(f) for f in sorted(primary.iterdir()) if f.is_file()]
    base=OUT/"quiet-base3"/"F"
    old_files=[p for n in ("episodes","events") for p in (base/n).glob("*.gz")]
    ledger=dict(freeze="a3fd9c945f77886a2059dfc3d41d815bb4ff503e",python=sys.version,
                platform=platform.platform(),workers=8,
                weights=INDEX["models"]["latest"]["weights"],panel=assets.entry(P0/"panel.json.gz"),
                native=assets.entry(EXE),frozen_event_exe=assets.entry(EVENT_EXE),
                native_source=assets.entry(BUILD/"engine/src/bin/collect.rs"),
                repetitions={m:summarize(v,units) for m,v in samples.items()},logical_checks=checks,
                snapshot=snapshot,snapshot_receipt=assets.entry(OUT/"snapshots.json"),
                paired_evidence=load(OUT/"evidence-check.json"),assets=archive,
                same_round_crosschecks=load(OUT/"crosscheck.json"),production_cli=load(OUT/"entry-check.json"),
                final_build_run=load(OUT/"release-check.json"),final_build_qa=load(OUT/"release-check-verified.json"),
                final_collection=[assets.entry(f) for f in sorted((OUT/"release-check").iterdir()) if f.is_file()],
                archive_bytes=sum(a["size"] for a in archive if a["path"].endswith(".gz")),
                legacy_gzip_bytes=sum(f.stat().st_size for f in old_files),legacy_files=len(old_files))
    dest=REPO/"experiments/m1-rep-9b1-p1/ledger.json"
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(ledger,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print({m:round(v["median_s"],3) for m,v in ledger["repetitions"].items()})


if __name__=="__main__":
    main()
