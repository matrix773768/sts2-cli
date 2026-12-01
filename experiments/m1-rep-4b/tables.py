"""Readable tables generated from the frozen audit ledgers."""
from pathlib import Path
import json
p=Path(__file__).resolve().parent
def read(name): return json.loads((p/name).read_bytes())
audit=read("training-audit.json"); formal=read("confirmation.json")
all_runs=read("attempted.json"); dev=read("dev-curve.json")
lines=["# REP-4B 统计附表",""]
def title(s):lines.extend(["## "+s,""])
def table(headers,rows):
    lines.extend(["| "+" | ".join(headers)+" |","|"+"|".join(["---"]*len(headers))+"|"])
    lines.extend("| "+" | ".join(map(str,r))+" |" for r in rows)
    lines.append("")
def pct(n):return "—" if n is None else f"{100*n:.2f}"
def interval(pair,scale=1):
    if any(v is None for v in pair):return "—"
    return " 至 ".join(f"{scale*v:.2f}" for v in pair)
def stat(d,k):return f"{d[k]:.5g}" if d.get(k) is not None else "—"

title("独立确认的四阶段 Boss")
lines.extend(["每格为遇到局数、通过局数，以及遭遇率 / 条件通过率 / 无条件通过率（%）。横线表示没有遇到该阶段。",""])
rows=[]
for mode,arms in formal["summaries"].items():
    for arm,d in arms.items():
        cells=[f"{d['seen'][i]}、{d['passed'][i]}；{pct(d['seen_rate'][i])} / {pct(d['conditional'][i])} / {pct(d['unconditional'][i])}" for i in range(4)]
        rows.append([mode,arm,d["n"],*cells])
table(["策略","模型","总局数","Boss 1","Boss 2","Boss 3","Boss 4"],rows)
title("独立面板内配对差值与逐项 95% 区间")
lines.extend(["百分率之差使用百分点，楼层使用层。条件通过差异的两端模型均须实际遇到该 Boss。",""])
for mode,pairs in formal["pairs"].items():
    lines.extend(["### "+mode,""])
    fields=list(next(iter(pairs.values())))
    table(["指标",*pairs],([k,*["—" if q[k] is None else
        f"{q[k]['delta']*(1 if k=='floor' else 100):.2f} [{interval(q[k]['ci'],1 if k=='floor' else 100)}]" for q in pairs.values()]] for k in fields))
title("开发面板分段表现")
lines.extend(["每行汇总 20 次相邻评测，共 1,920 局次，重复使用相同 96 个世界。各 Boss 单元为遭遇 / 通过次数。",""])
rows=[]
for i in range(0,len(dev),20):
    group=dev[i:i+20]
    rows.append([f"{group[0]['total']:,}–{group[-1]['total']:,}",f"{group[0]['wall_s']/3600:.2f}–{group[-1]['wall_s']/3600:.2f}",
        f"{sum(d['mean_floor'] for d in group)/len(group):.2f}",*[pct(sum(d['reach'][act] for d in group)/(len(group)*96)) for act in (1,2)],
        *[f"{sum(d['seen'][j] for d in group)} / {sum(d['passed'][j] for d in group)}" for j in range(4)]])
table(["累计决策","小时","平均层","幕二 %","幕三 %","Boss 1","Boss 2","Boss 3","Boss 4"],rows)
title("全部自然 A 训练尝试")
lines.extend([f"包括未提交批次，共 {all_runs['natural_A_attempts']:,} 局。表中为已留存证据给出的计数界限和频率界限。区间宽度来自缺失历史记录。Boss 4 的条件通过率仅在发生遭遇时定义。",""])
rows=[]
for k,pair in all_runs["natural_A_count_bounds"].items():
    ratio=all_runs["natural_A_rate_bounds"][k]
    rows.append([k,f"{pair[0]:,}–{pair[1]:,}",interval(ratio,100)])
table(["指标","次数范围","全分母占比范围 %"],rows)
table(["Boss","遇到该 Boss 时的条件通过率范围 %"],([k,interval(z,100)] for k,z in all_runs["natural_A_conditional_bounds"].items()))
title("约半小时一个完整提交窗口")
rows=[]
for w in audit["windows"]:
    d=w["ppo"]; g=w["grad"]
    rows.append([f"{w['first']}–{w['last']}",f"{w['wall_s']/3600:.3f}",f"{w['counts']['selected']:,}",f"{w['throughput']:.1f}",
        *(f"{sum(v.get(str(i),0) for v in w['acts'].values()):,}" for i in (1,2,3)),
        stat(d,"kl"),pct(d["clip_fraction"]),stat(d,"entropy"),f"{g['mean']:.3f} / {g['maximum']:.3f}",f"{g['clipped']} / {g['n']}"])
table(["更新","端点小时","入选","决策/s","第一幕","第二幕","第三幕","KL","clip %","熵","梯度均值 / 最大","触发 / Adam"],rows)
title("全部已提交样本的价值与优势")
heads=["任务 / 阶段","n","预测","目标","原始优势均值","原始优势 SD","MSE","EV"]
def diagnostics(groups):
    return [[k,f"{d['n']:,}",*[stat(d,x) for x in ("prediction","target","advantage_mean","advantage_sd","mse","ev")]] for k,d in sorted(groups.items())]
table(heads,diagnostics(audit["all"]["diagnostics"]))
title("按幕、任务及局内外重建的价值与优势")
lines.extend(["201 个可重放更新，共 823,296 条原始入选经验。combat 为战斗，outside 为战斗外。",""])
table(heads,diagnostics(audit["all"]["replayed_strata"]))
title("各时间窗口的分层统计")
lines.extend(["每个窗口先列出全量账本中的任务与局内外分层，再列出留存批次中可进一步按幕分层的结果。缺少样本的组合省略。",""])
for w in audit["windows"]:
    lines.extend([f"### 更新 {w['first']}–{w['last']}",""])
    table(heads,diagnostics(w["diagnostics"])+diagnostics(w["replayed_strata"]))
(p/"tables.md").write_text("\n".join(lines).rstrip()+"\n",encoding="utf8")
