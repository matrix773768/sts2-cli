"""Render the complete independent tables from the frozen JSON ledger."""
import json
from pathlib import Path

out=Path(__file__).resolve().parents[2]/"experiments/m1-rep-5"
def read(name):return json.loads((out/name).read_bytes())
results=read("results.json")
manifest=read("manifest.json")
def pct(x):return f"{100*x:.2f}%"
def ci(d,scale):return f"{d['paired_delta']*scale:+.2f} [{d['ci95'][0]*scale:+.2f}, {d['ci95'][1]*scale:+.2f}]"
lines=["# 独立配对评测","",
       "每种模式内所有候选共享世界种子，采样也共享策略随机流起点。每个新开世界等权。未决局保留在分母中。胜率区间使用 Wilson 95%，各配对差使用 2,000 次按世界重采样的百分位 95% 区间。两臂都没有观察到胜局时，胜率差的经验重采样区间退化为零，单臂 Wilson 区间给出有限样本的不确定性。",""]
for mode,label in [("greedy","贪心"),("sample","策略采样")]:
    lines+=["## "+label,"","| 部署 | 局数 | 通关 | 胜率 [95%] | 到二幕 | 到三幕 | 平均楼层 | 楼层差对 REP-4B [95%] |",
            "|---|---:|---:|---|---:|---:|---:|---|"]
    for k,d in results[mode].items():
        meta=manifest["independent"][k][mode]
        w=d["win"]
        lines.append(f"| {k} | {meta['n']} | {meta['status'].get('Victory',0)} | {pct(w['mean'])} [{', '.join(pct(x) for x in w['wilson95'])}] | {pct(d['act2']['mean'])} | {pct(d['act3']['mean'])} | {d['floor']['mean']:.2f} | {ci(d['floor'],1)} |")
    lines+=["","| 部署 | Boss 阶段 | 遭遇 / 总局 | 遭遇率 | 通过 / 遭遇 | 遭遇后通过率 | 通过占总局 |",
            "|---|---|---:|---:|---:|---:|---:|"]
    for k,d in results[mode].items():
        n=manifest["independent"][k][mode]["n"]
        for i in range(1,5):
            v=d[f"boss{i}"]
            cond=pct(v["pass_given_seen"]) if v["seen"] else "无遭遇"
            lines.append(f"| {k} | {i} | {v['seen']} / {n} | {pct(v['seen']/n)} | {v['passed']} / {v['seen']} | {cond} | {pct(v['passed']/n)} |")
    lines+=["","| 部署相对 REP-4B | 胜率差 | 到二幕差 | 到三幕差 |","|---|---:|---:|---:|"]
    for k,d in results[mode].items():
        if k!="REP4B":lines.append(f"| {k} | {ci(d['win'],100)} | {ci(d['act2'],100)} | {ci(d['act3'],100)} |")
    lines+=["","率差以百分点计，方括号内为配对区间。各 Boss 阶段及全部候选间的全部配对区间见 [paired.json](paired.json)。",""]
(out/"tables.md").write_text("\n".join(lines),encoding="utf8")
