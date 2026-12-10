"""Summarize topology, FULL throughput and monitoring cost from sealed Jobs."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter
from datetime import datetime
from statistics import mean, median

from affinity_run import ROOT, read, save
from stability_entry import pin
from summarize import campaign, cpu_change, load_rows, processor_groups

NS = 10**9


def measure(folder):
    launch = read(folder / "launch.json")
    job = read(next((folder / "jobs").glob("*.json")))
    summary = campaign(folder)
    assert not job["exit"] and not job["forced"] and job["active_after"] == 0
    result = read(folder / "result.json")
    phase, = result["phases"]
    assert result["expected"] == phase["completed"] == launch["cases"]
    assert len(phase["lanes"]) == launch["workers"]
    for lane, mask in zip(phase["lanes"], launch["masks"], strict=True):
        before, after = lane["affinity_start"], lane["affinity_end"]
        assert before == after and set(before) == {"host", "collector", "verifier"}
        assert all(actual == mask for _, actual in before.values())

    groups = processor_groups(read(folder / "environment.json")["topology"])
    samples = [row for row in job["samples"] if phase["start"] <= row["qpc"] <= phase["end"]]
    per_logical = [cpu_change(a["per_cpu"], b["per_cpu"]) for a,b in zip(samples, samples[1:])
                   if a.get("per_cpu") and b.get("per_cpu")]
    busy = {tier: mean(sum(row[i] for i in indices) for row in per_logical) if per_logical else None
            for tier,indices in groups.items()}
    parked = Counter(tuple(sum(bool(z[3]&1) for z in row["cpu_set_flags"] if z[2]==tier) for tier in sorted(groups,reverse=True))
                     for row in samples if row.get("cpu_set_flags"))
    timeline = []
    for i, w in enumerate(summary["phases"][0]["windows"]):
        os_cpu = w.get("cpu_per_logical")
        if os_cpu:
            w["class_busy"] = {tier: sum(os_cpu[j] for j in ids) for tier,ids in groups.items()}
        win_samples = [s for s in samples if w["start"]<=s["qpc"]<w["end"] and s.get("cpu_set_flags")]
        w["class_parked"] = {tier: median(sum(bool(z[3]&1) for z in s["cpu_set_flags"] if z[2]==tier) for s in win_samples)
                             for tier in groups} if win_samples else None
        timeline.append(dict(minute=i, span=w["s"], rates=w["throughput"], busy=w.get("class_busy"), parked=w["class_parked"],
                             cpu=w["cpu_per_battle"], steady=w["steady"]))
    ends = sorted(row["end"] for row in load_rows(folder)[0])
    length = 120*NS
    cutoff = phase["end"] - length
    rolling = [(bisect_left(ends,a+length)-bisect_left(ends,a))/120
               for a in range(phase["start"], cutoff+1, 10*NS)]
    summary["layout"] = launch["layout"]
    summary["affinity"] = launch["masks"]
    summary["affinity_verified"] = launch["workers"]*3
    summary["phase_busy_logical_by_class"] = busy
    summary["parked_phase_sample_counts_p_e"] = [[*state,count] for state,count in sorted(parked.items())]
    summary["minimum_rolling_120s"] = min(rolling, default=None)
    summary["maximum_rolling_120s"] = max(rolling, default=None)
    summary["timeline"] = timeline
    summary["monitor"] = read(folder / "resources.json")
    return summary


def collect(prefix):
    completed = {}
    for folder in sorted(ROOT.glob(prefix+"*")):
        if folder.is_dir() and (folder / "resources.json").exists() and (folder / "result.json").exists():
            completed[folder.name] = measure(folder)
    return completed


def select():
    runs = collect("screen-")
    save(ROOT / "screen-summary.json", runs)
    by_layout = {}
    for run in runs.values():
        phase = run["phases"][0]
        by_layout.setdefault(run["layout"], []).append((phase["rate"], phase["cpu_per_battle"]))
    assert set(by_layout) >= {"Default-12", "Default-8", "P4", "P8", "PE8", "PE12"}
    ranks = {layout: (min(row[0] for row in results), median(row[1] for row in results))
             for layout,results in by_layout.items() if not layout.startswith("Default-")}
    top_rate = max(row[0] for row in ranks.values())
    winner = min((layout for layout in ranks if ranks[layout][0] >= .95 * top_rate), key=lambda layout:ranks[layout][1])
    default = {"P4":"Default-4", "PE8":"Default-8", "P8":"Default-8", "PE12":"Default-12"}[winner]
    typical = min(ranks[winner][0], min(row[0] for row in by_layout.get(default, [(ranks[winner][0],None)])))
    menus = max(18, min(46, int(typical * 150 / 160)*2))
    selection = dict(candidate=winner, default=default, menus=menus, ranking=ranks, typical=typical,
                     rule="best observed lower rate, favor lower CPU cost within five percent; 150s target, bound 18-46 menus",
                     selection_time=datetime.now().astimezone().isoformat(), screen=pin(ROOT / "screen-summary.json"))
    save(ROOT / "selection.json", selection)
    return selection


def plot(runs):
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    figure = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=.09,
                           subplot_titles=("Published FULL battles/s", "Windows Job CPU seconds/battle", "Busy logical processors by class"))
    first = min(run["phases"][0]["start"] for run in runs.values())
    for name, run in sorted(runs.items(), key=lambda item:item[1]["phases"][0]["start"]):
        windows = run["timeline"]
        begin = (run["phases"][0]["start"]-first)/(60*NS)
        x = [begin+w["minute"]+w["span"]/120 for w in windows]
        color = "#205381" if run["layout"].startswith("Default") else "#ab5228"
        label = f'{run["layout"]} {name.rsplit("-",1)[1]}'
        symbols = ["circle" if w["span"]==60 else "circle-open" for w in windows]
        figure.add_trace(go.Scatter(x=x, y=[w["rates"]["end"] for w in windows], name=label,
                         mode="lines+markers", line=dict(color=color), marker=dict(symbol=symbols)), row=1,col=1)
        figure.add_trace(go.Scatter(x=x, y=[w["cpu"] for w in windows], name=label,
                         mode="lines+markers", line=dict(color=color), marker=dict(symbol=symbols), showlegend=False), row=2,col=1)
        for tier,label_core,dash in ((1,"P cores","solid"),(0,"E cores","dot")):
            figure.add_trace(go.Scatter(x=x, y=[(w["busy"] or {}).get(tier) for w in windows], name=f"{label} {label_core}",
                             mode="lines+markers", line=dict(color=color,dash=dash), marker=dict(symbol=symbols)), row=3,col=1)
    figure.update_xaxes(title_text="Elapsed minutes from first warm production block",row=3,col=1)
    figure.update_layout(template="plotly_white",height=880,title="THROUGHPUT-1.2 | Matched menu blocks, 60-second windows")
    figure.write_html(str(ROOT/"sustained.html"), include_plotlyjs=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("choose", "report"))
    args = parser.parse_args()
    if args.mode == "choose":
        print(select(), flush=True)
    else:
        runs = collect("sustain-")
        save(ROOT / "sustained-summary.json", runs)
        if runs:
            plot(runs)
        print([(name, run["layout"], run["phases"][0]["rate"], run["minimum_rolling_120s"])
               for name,run in sorted(runs.items())], flush=True)
