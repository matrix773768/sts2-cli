"""Summarize equal-work windows, component accounting and the frozen archive."""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import Counter, defaultdict
import json
from statistics import mean, median

import numpy as np

from stability_entry import ROOT, TP0, TP1, output, pin, read, save


NS = 1_000_000_000


def q(values):
    return [float(v) for v in np.quantile(values,[0,.1,.5,.9,.95,1])] if len(values) else None


def cpu_change(before,after):
    result=[]
    for a,b in zip(before,after,strict=True):
        idle,kernel,user=(y-x for x,y in zip(a[:3],b[:3],strict=True))
        result.append((kernel+user-idle)/(kernel+user) if kernel+user>0 else 0)
    return result


def visible_overhead(samples,root_pid):
    snapshots=[s for s in samples if "processes" in s]
    totals=defaultdict(Counter)
    for a,b in zip(snapshots,snapshots[1:]):
        parent={r["pid"]:r["parent"] for r in b["processes"]}
        descendants={root_pid}
        while additional:={pid for pid,ppid in parent.items() if ppid in descendants}-descendants:
            descendants.update(additional)
        previous={(v["pid"],v["name"]):v for v in a["processes"]}
        for r in b["processes"]:
            old=previous.get((r["pid"],r["name"]))
            if not old or r["pid"] in descendants or r["cpu_ns"] is None or old["cpu_ns"] is None:
                continue
            d=r["cpu_ns"]-old["cpu_ns"]
            if d<0:
                continue
            item=totals[(r["name"],r["pid"])]
            item["cpu_s"]+=d/NS
            if r["io"] and old["io"]:
                item["read_bytes"]+=max(0,r["io"][0]-old["io"][0])
                item["write_bytes"]+=max(0,r["io"][1]-old["io"][1])
    rows=[dict(name=k[0],pid=k[1],**m) for k,m in totals.items()]
    return dict(snapshot_count=len(snapshots), visible_count=q([len(s["processes"]) for s in snapshots]),
                top_cpu=sorted(rows,key=lambda r:r["cpu_s"],reverse=True)[:10],
                top_io=sorted(rows,key=lambda r:r.get("read_bytes",0)+r.get("write_bytes",0),reverse=True)[:10])


def stages(rows):
    kinds=("native","proof","digest","serialize","compress","publish")
    out=dict(count=len(rows))
    if not rows:
        return out
    out["wall_ms"]={k:mean(r["stages"][k]/1e6 for r in rows) for k in kinds}
    out["latencies_ms"]={k:q([r["stages"][k]/1e6 for r in rows]) for k in kinds}
    out["cpu_cycles"]={}
    for group in ("collector","verifier","host"):
        vals=[r[group+"_cpu_cycles"] for r in rows]
        cpu=[x[0] for x in vals if x[0] is not None]
        cycles=[x[1] for x in vals if x[1] is not None]
        out["cpu_cycles"][group]=dict(cpu_s=sum(cpu)/NS,n_cpu=len(cpu),cycles=sum(cycles),n_cycles=len(cycles))
    out.update(short=sum(r["short"] for r in rows),o96_roots=sum(r["o96_roots"] for r in rows),
               o96_ms=mean(r["o96_ns"]/1e6 for r in rows),ancestor_hits=sum(r["ancestor_hits"] for r in rows),
               source_steps=sum(r["source_steps"] for r in rows),proof_bytes=sum(r["file"]["bytes"] for r in rows),
               strata=Counter(f'{r["act"]}/{r["tier"]}' for r in rows),
               o96_counts=q([r["o96_roots"] for r in rows]), short_counts=q([r["short"] for r in rows]))
    return out


def load_rows(folder):
    rows=defaultdict(list)
    for path in sorted(folder.glob("lane-*.jsonl")):
        with path.open("rb") as stream:
            for line in stream:
                if line.endswith(b"\n"):
                    r=json.loads(line)
                    rows[r["phase"]].append(r)
    return rows


def campaign(folder):
    data=read(folder/"result.json")
    watched=read(next((folder/"jobs").glob("*.json")))
    assert watched["active_after"]==0
    all_samples=[s for s in watched["samples"] if s.get("qpc")]
    records=load_rows(folder)
    probe_file=folder/"probes.jsonl"
    probes=[json.loads(s) for s in probe_file.read_bytes().splitlines()] if probe_file.exists() else []
    qpcs=[s["qpc"] for s in all_samples]
    cpu_values=[s["job_cpu"] for s in all_samples]
    phase_summary=[]
    for i,ph in enumerate(data["phases"]):
        rows=records[i]
        assert len(rows)==ph["completed"] and len({r["id"] for r in rows})==len(rows)
        ends=sorted(rows,key=lambda r:r["end"])
        stops={key:sorted(r[key] for r in rows) for key in ("collected","verified","end")}
        cutoff=min(x["end"] for x in ph["lanes"])
        windows=[]
        for a in range(ph["start"],ph["end"],60*NS):
            b=min(a+60*NS,ph["end"])
            width=(b-a)/NS
            counts={k:bisect_left(v,b)-bisect_left(v,a) for k,v in stops.items()}
            done=ends[bisect_left(stops["end"],a):bisect_left(stops["end"],b)]
            samples=[s for s in all_samples if a<=s["qpc"]<b]
            util=[]
            for x,y in zip(samples,samples[1:]):
                if x.get("per_cpu") and y.get("per_cpu"):
                    util.append(cpu_change(x["per_cpu"],y["per_cpu"]))
            measured_cpu=(float(np.interp(b,qpcs,cpu_values)-np.interp(a,qpcs,cpu_values))
                          if qpcs and qpcs[0]<=a<b<=qpcs[-1] else None)
            cpu_per=[mean(v) for v in zip(*util)] if util else None
            w=dict(start=a,end=b,s=width,steady=(width==60 and a>ph["start"] and b<=cutoff),
                   throughput={k:n/width for k,n in counts.items()},counts=counts,
                   cpu_s=measured_cpu,cpu_per_battle=measured_cpu/len(done) if measured_cpu is not None and done else None,
                   cpu_per_logical=cpu_per, host_busy_cores=sum(cpu_per) if cpu_per else None,
                   background_unattributed_cores=max(0,sum(cpu_per)-measured_cpu/width) if cpu_per and measured_cpu is not None else None,
                   mem_peak_mb=max((s["peak_mb"] for s in samples),default=None),
                   reported_mhz=q([v for s in samples for v in (s.get("reported_mhz") or [])]),
                   tail_idle_worker_s=sum(max(0,b-max(a,x["end"]))/NS for x in ph["lanes"]),
                   probes=[j for j,p in enumerate(probes) if p["start"]<b and p["end"]>=a],
                   stages=stages(done))
            windows.append(w)
        steady=[w for w in windows if w["steady"]]
        threads=defaultdict(list)
        for lane in ph["lanes"]:
            for role, values in lane.get("thread_deltas",{}).items():
                threads[role].append(dict(matched=len(values),active=sum(x>1e7 for x in values),
                                          fraction_top=values[0]/sum(values) if sum(values)>0 else None))
        phase_summary.append(dict(mode=ph["mode"],start=ph["start"],end=ph["end"],complete=len(rows),
            wall_s=ph["wall_ns"]/NS,cpu_s=ph["cpu_s"],cpu_per_battle=ph["cpu_s"]/len(rows) if rows else None,
            rate=len(rows)*NS/ph["wall_ns"],tail_s=ph["tail_ns"]/NS,windows=windows,
            steady=q([w["throughput"]["end"] for w in steady]), n_steady=len(steady),
            windows_over_30s=q([w["throughput"]["end"] for w in windows if w["s"]>=30]),
            minimum_two_minutes=min((sum(w["counts"]["end"] for w in (a,b))/120
                for a,b in zip(windows,windows[1:]) if a["s"]==b["s"]==60 and a["start"]>ph["start"] and b["end"]<=cutoff),default=None),
            stages=stages(rows),mask=sorted({x["mask"] for x in ph["lanes"]}),threads=threads,
            working_set_peak_mib=max(((x.get("verifier_memory") or {}).get("peak_working_set_bytes",0)/2**20 for x in ph["lanes"]),default=0)))
    grouped={}
    for arm in set(s["mode"] for s in phase_summary):
        chosen=[s for s in phase_summary if s["mode"]==arm]
        stable=[w for p in chosen for w in p["windows"] if w["steady"]]
        count=sum(x["complete"] for x in chosen)
        wall=sum(x["wall_s"] for x in chosen)
        grouped[arm]=dict(full=count,wall_s=wall,rate=count/wall,cpu_per_battle=sum(x["cpu_s"] for x in chosen)/count,
                          steady=q([w["throughput"]["end"] for w in stable]),steady_windows=len(stable),
                          minimum_two_minutes=min((x["minimum_two_minutes"] for x in chosen if x["minimum_two_minutes"] is not None),default=None))
    total=watched["stop"]-watched["start"]
    paired=[]
    for early,later in ((0,1),(1,2),(2,3),(0,3)):
        if later not in records:
            continue
        base={r["id"]:r for r in records[early]}
        next_={r["id"]:r for r in records[later]}
        matched=base.keys() & next_.keys()
        paired.append(dict(early=early,later=later,n=len(matched),ratios={m:q([
            next_[i]["stages"][m]/base[i]["stages"][m] for i in matched if base[i]["stages"][m]>0])
            for m in ("native","proof","digest","compress")}))
    production_start=min(p["start"] for p in phase_summary)
    production_end=max(p["end"] for p in phase_summary)
    gap=sum((later["start"]-earlier["end"])/NS for earlier,later in zip(phase_summary,phase_summary[1:]))
    startup=(all_samples[0]["epoch"]-watched["start"]+(production_start-qpcs[0])/NS) if qpcs else None
    drain=total-(production_end-production_start)/NS-startup if startup is not None else None
    return dict(file=pin(folder/"result.json"),workers=data["workers"],arrangement=data["arrangement"],core=data["core"],
        expected=data["expected"],completed=data["completed"],phases=phase_summary,grouped=grouped,probes=probes,paired=paired,
        peak_mb=watched["peak_mb"],wall_s=total,cpu_s=watched["cpu"],job_rate=data["completed"]/total,
        startup_s=startup,drain_s=drain,between_blocks_s=gap,
        io=read(folder/"job-io.json"),background=visible_overhead(all_samples,watched["pid"]),
        per_sample_ms=q([s["sampler_cost_ns"]/1e6 for s in all_samples]),
        sampler_s=sum(s["sampler_cost_ns"] for s in all_samples)/NS,
        tree_scan_s=sum(s.get("tree_scan_ns",0) for s in all_samples)/NS,
        minimum_free=min(s["free_bytes"] for s in all_samples),peak_tree=max(s["tree_bytes"] for s in all_samples),
        ac_states=sorted({(s["power"]["ac"],s["power"]["saver"]) for s in all_samples if s["power"]}),
        battery=q([s["power"]["percent"] for s in all_samples if s["power"] and s["power"]["percent"]<=100]),
        reported_mhz=q([n for s in all_samples for n in (s["reported_mhz"] or [])]),
        available_mem_gb=q([s["mem"]["free"]/1e9 for s in all_samples if s["mem"]]))


def historical():
    out={}
    for name in ("fixed-main","fixed-interleave","fixed-dynamic","p0-one","p0-six","holdout-run"):
        path=TP1/name/"result.json"
        data=read(path)
        phases=[]
        rows=defaultdict(list)
        for row in data["rows"]:
            rows[row["phase"]].append(row)
        pair={}
        for i,phase in enumerate(data["phases"]):
            r=rows[i]
            mode=phase["mode"]
            first=pair.setdefault(mode,{x["id"]:x for x in r})
            phases.append(dict(arm=mode, n=len(r), rate=len(r)*NS/phase["wall_ns"],cpu=phase["cpu_s"]/len(r),
                tail_s=phase["latest_lane_tail_ns"]/NS,
                means_ms={k:mean(x[k]/1e6 for x in r) for k in ("native_ns","proof_ns","o96_ns","validate_digest_ns")},
                paired_ratio_vs_first={k:q([x[k]/first[x["id"]][k] for x in r if first[x["id"]][k]>0])
                                      for k in ("native_ns","proof_ns","o96_ns","validate_digest_ns")},
                o96_roots=sum(x["o96_queries"] for x in r),short=sum(x["short"] for x in r)))
        out[name]=dict(file=pin(path),phases=phases)
    return out


def processor_groups(topology):
    groups = defaultdict(set)
    for core in topology:
        for mask, group in core["masks"]:
            groups[core["efficiency_class"]].update(group * 64 + bit for bit in range(mask.bit_length()) if mask & (1 << bit))
    return dict(groups)


def figures(report,name,topology,destination=None,study="THROUGHPUT-1.1",series_labels=None):
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    phases=report["phases"]
    t0=phases[0]["start"]
    fig=make_subplots(rows=4,cols=1,shared_xaxes=True,vertical_spacing=.075,specs=[[{}],[{}],[{"secondary_y":True}],[{}]],
        subplot_titles=("Native, independent FULL and publication (battles/s)","Windows Job CPU per published battle (seconds)",
                        "Host busy logical cores and worker tail", "Host utilization by core class"))
    colors={"A":"#1c4874","S":"#ad4a21"}
    logical_groups=processor_groups(topology)
    block_counts=Counter()
    labels=series_labels or {"A":"A","S":"S"}
    for i,p in enumerate(phases):
        ws=p["windows"]
        t=[((w["start"]+w["end"])/2-t0)/NS/60 for w in ws]
        block_counts[p["mode"]]+=1
        block=f'{labels[p["mode"]]} {block_counts[p["mode"]]}'
        lines=[("collected","dash","Native"),("verified","dot","FULL verified"),("end","solid","Published")]
        for key,dash,label in lines:
            fig.add_trace(go.Scatter(x=t,y=[w["throughput"][key] for w in ws],mode="lines+markers",
                                    name=f"{block} {label}",line=dict(color=colors[p["mode"]],dash=dash),
                                    customdata=[(w["counts"][key],w["s"],w["steady"]) for w in ws],
                                    hovertemplate="%{x:.1f} min; %{y:.2f}/s; %{customdata[0]} cases in %{customdata[1]:.0f}s; steady=%{customdata[2]}"),row=1,col=1)
        for row,key in ((2,"cpu_per_battle"),(3,"host_busy_cores"),(3,"tail_idle_worker_s")):
            fig.add_trace(go.Scatter(x=t,y=[w[key] for w in ws],mode="lines+markers",showlegend=False,
                                    name=f"{block} {key}",line=dict(color=colors[p["mode"]],dash="dot" if key.startswith("tail") else "solid")),
                           row=row,col=1,secondary_y=key.startswith("tail") if row==3 else None)
        for efficiency, logical in sorted(logical_groups.items()):
            values = [w["cpu_per_logical"] for w in ws]
            busy = [sum(window[j] for j in logical) if window and max(logical)<len(window) else None for window in values]
            label, color = ("E cores", "#28866d") if efficiency==0 else ("P cores", "#723b9b")
            fig.add_trace(go.Scatter(x=t,y=busy,mode="lines+markers",name=label,legendgroup=label,
                                    showlegend=i==0,line=dict(color=color)),row=4,col=1)
        for probe in report["probes"]:
            if probe["phase"]==i and probe["position"]=="during":
                fig.add_vline(x=(probe["start"]-t0)/NS/60,line_dash="dot",line_color="#777",opacity=.2)
    fig.update_xaxes(title_text="Minutes since first measured block",row=4,col=1)
    fig.update_yaxes(title_text="logical cores",row=3,col=1,secondary_y=False)
    fig.update_yaxes(title_text="worker-seconds",row=3,col=1,secondary_y=True)
    fig.update_yaxes(title_text="logical cores",row=4,col=1)
    fig.update_layout(template="plotly_white",height=1040,title=f"{study} | {name.title()} production, 60-second windows")
    fig.write_html(str((destination or output())/f"{name}.html"),include_plotlyjs=True)


def main():
    args=ArgumentParser(description=__doc__)
    args.add_argument("runs",nargs="*")
    selection=args.parse_args()
    report={"history":historical(),"runs":{name:campaign(ROOT/name) for name in selection.runs}}
    save(output()/"summary.json",report)
    for name in ("sustained","extension"):
        if name in report["runs"]:
            figures(report["runs"][name],name,read(ROOT/name/"environment.json")["topology"])
    print(list(report["runs"]),flush=True)


if __name__=="__main__":
    main()
