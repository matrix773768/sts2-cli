"""Tabulate O96 observations and same-roster X/Q performance receipts."""
from argparse import ArgumentParser
from collections import Counter
from runpy import run_path
from statistics import median

from tp71_build import HERE, ROOT, open_pin, pin, read, save

CHECKPOINTS=(8,16,32,48,64,96)
MILESTONES=("first_barrier","first_end","second_end","second_competitive_first","selected_at","c_reference")


def milestone(values):
    values=[n for n in values if n is not None]
    return dict(count=len(values),median=median(values) if values else None,
                before=[sum(n<=k for n in values) for k in CHECKPOINTS])


def prefixes(rows):
    course={field:milestone(r[field] for r in rows) for field in MILESTONES}
    c=[r for r in rows if r["cmenu"]]
    course["c_active"]=milestone(n for r in c for n in r["c_active"])
    course["c_menu_random_prefix"]=milestone(n for r in c for n in r["c_menu_barriers"])
    ready=[max([r["c_reference"],*r["c_active"]]) for r in c]
    course["c_observed_dependencies"]=milestone(ready)
    return dict(roots=len(rows),course=course,actual_offers=len(c),
        c_transitions=sum(r["transitions"] for r in c),
        c_transitions_after_dependencies=sum(r["transitions"]-n for r,n in zip(c,ready,strict=True)),
        c_action_reasons=dict(Counter(n for r in c for n in r["c_action_reasons"])),
        total_at={str(k):[sum(r["checkpoints"][str(k)][i] for r in rows) for i in range(5)] for k in CHECKPOINTS},
        roots_with_late={str(k):[sum(r["checkpoints"][str(k)][i]<r["checkpoints"]["96"][i] for r in rows) for i in range(5)]
                         for k in CHECKPOINTS[:-1]})


def compare(metrics,pairs):
    legacy=run_path(str(HERE.with_name("throughput-6")/"measure.py"))
    load_rows,paired_cpu=legacy["load_rows"],legacy["paired_cpu"]
    out={}
    for x,q in pairs:
        a,b=metrics[x],metrics[q]
        assert a["panel_pin"]==b["panel_pin"] and a["included_case_ids"]==b["included_case_ids"]
        menu=read(open_pin(a["panel_pin"]))
        cases={r["id"]:r for group in menu["menus"] for r in group["group"]}
        left,right=(load_rows(ROOT/n)[0] for n in (x,q))
        receipts=[read(open_pin(r["job_receipt"])) for r in (a,b)]
        environment=[]
        for run,receipt in zip((a,b),receipts,strict=True):
            rates=[probe["end"]-probe["start"] for probe in run["probes"]]
            modes=[(z["power"].get("ac"),z["power"].get("saver")) for z in receipt["samples"]]
            environment.append(dict(ac=sorted({z["power"]["ac"] for z in receipt["samples"]}),
                  probe_span_s=[v/1e9 for v in rates],power_modes=len(set(modes)),
                  window_core_busy=[w.get("core_busy") for w in run["phases"][0]["windows"]]))
        out[x+"/"+q]=dict(
             paired=paired_cpu(left,right,cases),environment=environment,
             warm_ratio=b["phases"][0]["rate"]/a["phases"][0]["rate"],job_ratio=b["job_rate"]/a["job_rate"],
             job_cpu_delta_ms=(b["job_cpu_s"]-a["job_cpu_s"])*1000/a["cases"],
             warm_cpu_delta_ms=(b["phases"][0]["cpu_per_battle"]-a["phases"][0]["cpu_per_battle"])*1000)
    return out


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("historical")
    cli.add_argument("diagnostic")
    cli.add_argument("validations",nargs="+")
    cli.add_argument("--pair",action="append",nargs=2,default=[])
    args=cli.parse_args()
    parts=[ROOT/(name+".json") for name in args.validations]
    historical=ROOT/args.historical/"result.json"
    diagnostic=ROOT/(args.diagnostic+".json.gz")
    rows=read(diagnostic)["records"]
    metrics={name:r for part in parts for name,r in read(part)["jobs"].items()}
    save(ROOT/"study-summary.json",dict(historical=pin(historical),diagnostic=pin(diagnostic),validations=[pin(p) for p in parts],
        prefix={band:prefixes([r for r in rows if band=="all" or r["band"]==band]) for band in ("all","1/N","2/N","1/E","2/E","1/Boss","2/Boss")},
        pairs=compare(metrics,args.pair)))
