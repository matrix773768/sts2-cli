"""Readable tables from the archived independent and development statistics."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def data(name):
    return json.loads((HERE/(name+".json")).read_bytes())


def interval(metric,scale=100):
    a,b = metric["ci"]
    return f'{metric["diff"]*scale:+.2f} [{a*scale:+.2f}, {b*scale:+.2f}]'


def main():
    cap = data("capability")
    panels = data("panels")
    design = data("selection")
    archive = data("archive")
    pairs = data("final-paired")
    models = data("models")
    names = ["confirm-"+arm for arm in design["arms"]]
    lines = ["# OUTER-RL-1 能力、探索和资源核验","","## 独立自然开局","",
        "以已结算开局为分母。单组双幕概率使用 Wilson 95% 区间。两幕都进入正式战斗策略，抵达后击破按已实际进入相应 Boss 战的开局计算。","",
        "| 方案 | 已结算／分配 | 第一幕通过 | 第一幕抵达后击破 | 第二幕 Boss 抵达 | 抵达后击破 | 两幕通过及区间 |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for name in names:
        r = cap[name]
        m = r["means"]
        lo,hi = r["wilson95"]
        lines.append(f'| {name[8:]} | {r["resolved"]}/{r["assigned"]} | {m["clear1"]:.2%} | {r["conversion"]["1"]:.2%} | {m["reach2"]:.2%} | {r["conversion"]["2"]:.2%} | {r["wins"]} 局，{m["clear2"]:.2%} [{lo:.2%}, {hi:.2%}] |')
    lines += ["","按同一初始种子配对，从共同结算对重采样 5,000 次。表中效应和 95% 区间均以百分点计，另列双侧精确 McNemar 检验与将所有未决分别按最不利和最有利情况分配后的全名单差值界。","",
        "| 差值 | 共同结算 | 新增／丢失击杀 | 两幕通过 | 一幕通过 | 二幕抵达 | 抵达后击破 | p | 未决影响界 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    table = {arm+" − legacy":v for arm,v in pairs.items()}
    if (HERE/"ablation-paired.json").exists():
        table["late − matched-camp"] = data("ablation-paired")
    if (HERE/"replication.json").exists():
        extra = data("replication")
        table["探索性后半复验，late − matched-camp"] = extra["second"]
        table["探索性合并，late − matched-camp"] = extra["pooled"]
        table["探索性合并，matched-camp − legacy"] = extra["camp_vs_legacy"]
    for key,pair in table.items():
        m = pair["differences"]
        lo,hi = pair["worst_case_primary"]
        lines.append(f'| {key} | {pair["pairs"]} | {pair["discord"].get("01",0)} / {pair["discord"].get("10",0)} | {interval(m["clear2"])} | {interval(m["clear1"])} | {interval(m["reach2"])} | {interval(m["boss2"])} | {pair["exact_mcnemar_two_sided"]:.3f} | [{100*lo:+.2f}, {100*hi:+.2f}] |')
    lines += ["","## 行为和构筑","",
        "下表按开局计房间及资源均值，I／II 分别为两幕。普通战损按实际进入的普通或弱怪战斗计，治疗后净战损下限为零。","",
        "| 方案 | 改选开局 | 普通 I／II | 精英 I／II | 休息／升级 | 永久升级牌 | 遗物 | 牌组规模 | 跳过率 | 普通战损 HP | 高战损率 | 普通死亡率 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name in names:
        r = cap[name]
        m = r["means"]
        o = r["ordinary"]
        lines.append(f'| {name[8:]} | {r["changed_worlds"]} | {m["a1_ordinary"]:.2f} / {m["a2_ordinary"]:.2f} | {m["a1_elite"]:.2f} / {m["a2_elite"]:.2f} | {m["rest"]:.2f} / {m["smith"]:.2f} | {m["upgrades"]:.2f} | {m["relics"]:.2f} | {m["deck"]:.2f} | {r["skip_rate"]:.2%} | {o["loss_hp"]:.2f} | {o["high"]:.2%} | {o["death"]:.2%} |')
    for name in names[1:]:
        p = pairs[name[8:]]
        lines += ["",f'{name[8:]} 对 Legacy 每场普通净战损差 {interval(p["differences"]["ordinary_hp"],1)} HP。按幕、遭遇及入战血量比例四档，以 Legacy 比例重加权，归一化战损差 {p["ordinary_reweighted"]["diff"]*100:+.3f} 个百分点。']
    lines += ["","这些战损还受路线选择、战斗组成和存活人群影响。逐幕访问、药水、金币、选牌暴露、死亡楼层、遭遇和改选数量见[统计文件](capability.json)，每组按种子排序的最早分歧和对应终局牌组见[配对文件](final-paired.json)。",
        "","## 开发面板上的候选选择","",
        "各策略使用相同 384 个开发起点。开发排序以实际击杀数为先，同数按抵达和一幕通过数决定。各面板有技术未决时，此表保留分配总数，百分比以已结算局数为分母。","",
        "| 策略 | 改选开局 | 第一幕通过数 | 第二幕抵达数 | 双幕击杀／结算 | 双幕通过率 |",
        "|---|---:|---:|---:|---:|---:|"]
    for label,score in sorted(design["scores"].items(),key=lambda item:item[1],reverse=True):
        r = cap["dev-"+label]
        lines.append(f'| {label} | {r["changed_worlds"]} | {score[2]} | {score[1]} | {score[0]}/{r["resolved"]} | {r["means"]["clear2"]:.2%} |')
    lines += ["","## 训练单步干预","",
        "第二轮表格包含第一轮库存。折外选择指预测分差大于 0.02 的已采集挑战者，净获胜数按对应单一改选与当前续策的真实胜负计算。","",
        "| 训练 | 菜单／幕 | 分叉数 | 挑战新增／丢失击杀 | 折外选择数 | 折外净胜 | 预测差 RMSE | 零差基准 RMSE |",
        "|---|---|---:|---:|---:|---:|---:|---:|"]
    for name in ("joint","updated"):
        for kind,acts in models[name]["parameters"]["diagnostics"].items():
            for act,r in acts.items():
                lines.append(f'| {name} | {kind} / {act} | {r["n"]} | {r["gained"]} / {r["lost"]} | {r["cv_selected"]} | {r["cv_gain"]:+d} | {r["cv_rmse"]:.4f} | {r["zero_rmse"]:.4f} |')
    lines += ["","## 供电、资源和恢复","",
        f'启动 {archive["start"]}，封存 {archive["end"]}，墙钟 {archive["elapsed"]/3600:.2f} 小时。主机采样 {archive["host_samples"]:,} 次，交流供电。主机平均 CPU 占用 {archive["host_cpu_mean"]:.1%}，最高内存占用 {archive["max_memory_load"]}%。原生 Job 峰值内存 {archive["peak_mb"]/1024:.2f} GiB。外置研究目录采样峰值 {archive["peak_bytes"]/1e9:.3f} GB，封存 {archive["stable_bytes"]/1e9:.3f} GB。C 盘最低可用 {archive["min_free"]/1e9:.2f} GB。',
        "",f'共 {len(archive["jobs"])} 次受控原生 Job，含 {sum(j["exit"]!=0 for j in archive["jobs"])} 次异常退出。全部退出收据均为 active_after=0。受控原生任务 CPU 合计 {archive["native_cpu_s"]/3600:.2f} 小时，模型拟合和汇总另在主机记录中。下表的实际运行秒数包含同面板所有尝试。',
        "","| 面板 | 起点数 | FULL | 真实结算 | 可用分叉 | 收集墙钟秒 | FULL／秒 |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for name,p in panels.items():
        sec = sum(j["stop"]-j["start"] for j in archive["jobs"] if j["args"][-1]==name)
        c = p["counts"]
        lines.append(f'| {name} | {p["families"]} | {c["full"]} | {c["effective"]} | {c.get("contrasts",0)} | {sec:.1f} | {c["full"]/sec:.2f} |')
    lines += ["","### 未决名单",""]
    for name,p in panels.items():
        for t in p["technical"]:
            lines.append(f'- {name}，种子 {t["seed"]}，{t["status"]}，已核验前缀 {t["full"]}。')
    lines += ["",f'证据索引含 {archive["files"]:,} 个外置文件，SHA-256 为 `{archive["index_sha256"]}`。互斥锁文件只计入磁盘占用。完整外置路径以工作区 sts2-assets 为根。[外置索引](external-index.json.gz) · [资源收据](archive.json) · [逐面板证明](panels.json) · [参数与模型指纹](models.json)']
    (HERE/"evidence.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
