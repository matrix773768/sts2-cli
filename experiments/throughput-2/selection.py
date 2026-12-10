"""Select a collector on fixed-panel repeats before exposing the holdout."""
from argparse import ArgumentParser
from datetime import datetime
from math import prod

from metrics import ROOT, read, save
from stability_entry import pin


def orientation(record):
    phase=record["phases"][0]
    assert phase["complete"]==144
    return phase["rate"], phase["cpu_per_battle"]


def select(refined=True):
    path=ROOT/("refined-summary.json" if refined else "developer-summary.json")
    prefix="refine-" if refined else "fixed-"
    options=("EK","TEK","TEKG","MTEKG") if refined else ("EK","EKV","MEK")
    data=read(path)
    baseline=[orientation(data[prefix+"a-"+order]) for order in ("first","last")]
    scores={}
    for mode in options:
        runs=[data[prefix+mode.lower()+"-"+order] for order in ("first","last")]
        rates_cpu=[orientation(r) for r in runs]
        throughput=[a[0]/b[0] for a,b in zip(rates_cpu,baseline,strict=True)]
        cpu=[a[1]/b[1] for a,b in zip(rates_cpu,baseline,strict=True)]
        scores[mode]=dict(throughput=throughput,geomean=prod(throughput)**.5,cpu=cpu,
                          native_cpu=[r["phases"][0]["stages"]["cpu_cycles"]["collector"]["cpu_s"]/144 for r in runs])
    high=max(score["geomean"] for score in scores.values())
    eligible=[mode for mode in options if scores[mode]["geomean"]>=high*.99]
    top=min(eligible,key=lambda mode:(len(mode),prod(scores[mode]["cpu"])))
    pin_file=ROOT / "selection.json"
    assert not pin_file.exists(), "Selection has already been frozen"
    chosen=dict(mode=top, build="build-v3b" if refined else "build-v2", production_menus=40,
                scores=scores,basis=pin(path), time=datetime.now().astimezone().isoformat(),
                rule="geometric mean of forward/reverse full rates; within one percent prefer fewer components, then CPU",
                baseline=[row[0] for row in baseline])
    save(pin_file,chosen)
    return chosen


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--v2",action="store_true",help="Select from completed v2 arms if the refined path was rejected")
    print(select(not parser.parse_args().v2),flush=True)
