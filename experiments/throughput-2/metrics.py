"""Extract exact workload and performance summaries from completed FULL Jobs."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("throughput-1.1")))
from stability_entry import ASSET, read, save
from summarize import campaign, figures, load_rows, processor_groups

ROOT = ASSET / "experiment-logs/throughput-2"
NS = 10**9


def run(folder, collector_mask=None):
    detail = campaign(folder)
    launch = read(folder/"launch.json")
    result = read(folder/"result.json")
    phases = load_rows(folder)
    job, = (folder/"jobs").glob("*.json")
    receipt = read(job)
    assert not receipt["exit"] and not receipt["forced"] and receipt["active_after"]==0
    assert len(detail["phases"])==1 and result["completed"]==launch["cases"]
    rows = phases[0]
    phase = detail["phases"][0]
    timing = Counter()
    strata = defaultdict(Counter)
    for row in rows:
        timing.update(row.get("o96_profile",{}))
        strata[f'{row["act"]}/{row["tier"]}'].update(count=1,native_ns=row["stages"]["native"],o96_ns=row["o96_ns"])
    ends = sorted(row["end"] for row in rows)
    elapsed = phase["end"]-phase["start"]
    rolling = [(bisect_left(ends, t+120*NS)-bisect_left(ends,t))/120
               for t in range(phase["start"],phase["end"]-120*NS+1,10*NS)]
    expected_masks=launch["masks"]
    for lane,mask in zip(result["phases"][0]["lanes"],expected_masks,strict=True):
        assert lane["affinity_start"]==lane["affinity_end"] and all(
            m==(collector_mask if role=="collector" and collector_mask else mask)
            for role,(_,m) in lane["affinity_start"].items())
    groups=processor_groups(read(folder/"environment.json")["topology"])
    samples=[row for row in receipt["samples"] if phase["start"]<=row["qpc"]<=phase["end"]]
    for window in phase["windows"]:
        util=window["cpu_per_logical"]
        window["core_busy"]={k:sum(util[i] for i in group) for k,group in groups.items()} if util else None
        flags=[sample["cpu_set_flags"] for sample in samples if window["start"]<=sample["qpc"]<window["end"] and sample.get("cpu_set_flags")]
        window["parked_samples"]=dict(Counter(str(tuple(sum(bool(f&1) for _,_,t,f in values if t==tier)
            for tier in sorted(groups,reverse=True))) for values in flags))
    detail.update(name=folder.name,native_mode=launch["arguments"][1],panel=launch["panel"],
                  native_timing=dict(timing),strata=dict(strata),measurements=read(folder/"resources.json"),
                  full_minutes=[w["throughput"]["end"] for w in phase["windows"] if w["s"]==60],
                  minimum_120s=min(rolling,default=None), maximum_120s=max(rolling,default=None),
                  included_case_ids=sorted(row["id"] for row in rows),
                  duration=elapsed/NS,collector=result["configuration"]["binary"])
    return detail


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("prefixes",nargs="+")
    cli.add_argument("--figure",action="store_true")
    args=cli.parse_args()
    assert args.name.isascii() and args.name.replace("-", "").isalnum()
    findings={}
    for folder in sorted(ROOT.iterdir()):
        if folder.name.startswith(tuple(args.prefixes)) and (folder/"result.json").is_file():
            findings[folder.name]=run(folder)
    save(ROOT/(args.name+".json"),findings)
    for name,record in findings.items():
        p=record["phases"][0]
        o=record["native_timing"]
        print(name,p["complete"],round(p["rate"],3),round(p["cpu_per_battle"],4),
              [round(o.get(k,0)/p["complete"]/1e6,3) for k in ("open_plan_ns","actor_encode_ns","actor_forward_ns")],flush=True)
    if args.figure and findings:
        ordered=sorted(findings.values(),key=lambda row:row["phases"][0]["start"])
        phases=[]
        probes=[]
        for index, record in enumerate(ordered):
            # The plotting helper expects the two recurring series to be A and S.
            phases.append(dict(record["phases"][0],mode="A" if record["native_mode"]=="A" else "S"))
            probes.extend(dict(probe,phase=index) for probe in record["probes"])
        topology=read(ROOT/ordered[0]["name"]/"environment.json")["topology"]
        selected_label=next((trial["native_mode"] for trial in ordered if trial["native_mode"]!="A"),"候选")
        figures(dict(phases=phases,probes=probes),args.name,topology,ROOT,study="THROUGHPUT-2",
                series_labels={"A":"A","S":selected_label})


if __name__=="__main__":
    main()
