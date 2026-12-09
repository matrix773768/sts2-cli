"""Build the nightly report from the frozen inventory and independent ledgers."""
from datetime import datetime, timezone, timedelta
from statistics import median

from bs_paths import OUT, REPO, read

CHINA=timezone(timedelta(hours=8))
LINK="../experiments/m1-rep-20-outer-3/"
OLD="BV64-OUTER1"


def n(value,d=3):
    return "—" if value is None else f"{value:,.{d}f}"


def range_text(delta):
    ci=delta.get("ci")
    return n(delta.get("rmse_delta"))+ (f" [{n(ci[0])}, {n(ci[1])}]" if ci else "")


def i125(epoch):
    return datetime.fromtimestamp(epoch,CHINA).strftime("%m-%d %H:%M:%S")


def section(lines,title):
    lines.extend(("", f"## {title}", ""))


def table(lines, names, rows):
    lines.extend(("", "| "+" | ".join(names)+" |", "| "+" | ".join(["---"]*len(names))+" |"))
    for r in rows:
        assert len(names)==len(r)
        lines.append("| "+" | ".join(map(str,r))+" |")
    lines.append("")


def verdict(interval):
    if not interval:
        return "有效独立来源不足以估计配对区间"
    if interval[1] < 0:
        return "误差下降，配对区间低于零"
    if interval[0] > 0:
        return "误差上升，配对区间高于零"
    return "配对区间跨零"


def render():
    ov=read(OUT/"reuse-ov2.json")
    bv1=read(OUT/"reuse-bv1.json")
    clock=read(OUT/"clock.json")
    freeze=read(OUT/"production-freeze.json")
    loop=read(OUT/"production-progress.json")
    extra=read(OUT/"supplement-progress.json") if (OUT/"supplement-progress.json").exists() else None
    extension=read(OUT/"training-world-progress.json") if (OUT/"training-world-progress.json").exists() else None
    extra_n=extra["counts"].get("verified",0) if extra else 0
    pilot=read(OUT/"battle-pilot.json")
    receipt=read(OUT/"archive.json")
    lineage=read(OUT/"lineage.json")
    config=read(OUT/"training-freeze.json") if (OUT/"training-freeze.json").exists() else None
    seal=read(OUT/"model-sealed.json") if (OUT/"model-sealed.json").exists() else None
    outcome=read(OUT/"confirmation-analysis.json") if (OUT/"confirmation-analysis.json").exists() else None
    standardized=loop["counts"].get("verified",0)+pilot["counts"].get("verified",0)+extra_n
    ext_count=extension["counts"] if extension else {}
    new=standardized+ext_count.get("natural",0)+ext_count.get("assay",0)
    natural=ov["counts"]["natural"]
    boss=ov["counts"]["assay"]
    total=new+natural+boss+bv1["n"]
    lines=["# REP-20-OUTER-3 · 大规模 BV64 经验与连续 Boss 能力", "",
          f"已核验 {total:,} 条可用训练标签，本轮新取得 {new:,} 条，其中连续标准化查询 {standardized:,} 条。既有自然战斗 {natural:,} 条，"
          f"旧失败构筑满血 Boss 测试 {boss:,} 条。"
          "正式战斗续策和局外策略沿用冻结配置。 "
          "[任务合同](m1-rep-20-outer-3-contract.md) · [架构与数据口径](m1-rep-20-outer-3-architecture.md) · "
          f"[批次与验证索引]({LINK}README.md)"]
    section(lines,"数据生产、入口兼容性与覆盖")
    table(lines,("来源","核验有效","取得方式"),[
        ("OUTER-1 历史训练",f"{bv1['n']:,}","逐值复核训练计划、索引键与实际结果"),
        ("OUTER-2 自然战斗",f"{natural:,}","公开地图前序、永久资源、实际入口和真实结算匹配"),
        ("OUTER-2 满血测试",f"{boss:,}","独立重放的失败构筑，真实满血测试"),
        ("OUTER-3 工程先导",f"{pilot['counts']['verified']:,}","训练区独立原生证明"),
        ("OUTER-3 连续生产",f"{loop['counts']['verified']:,}",f"{len(loop['batches']):,} 批，固定标识和停止线"),
        *([("OUTER-3 覆盖补充",f"{extra_n:,}",f"{len(extra['batches']):,} 批，独立键空间和同一停止线")] if extra else []),
        *(([("OUTER-3 新世界自然战斗",f"{ext_count.get('natural',0):,}","复用 OUTER-2 的合法探索和同一自然入口兼容性规则"),
            ("OUTER-3 新世界满血 Boss",f"{ext_count.get('assay',0):,}","失败构筑的标准化复评和原生证明")]) if extension else [])])
    misses={k:v for k,v in ov["counts"].items() if k.startswith("rejected/") or k in ("unsettled_natural","assay_missing")}
    lines.append(f"OUTER-2 有 {sum(v for k,v in misses.items() if k.startswith('rejected/')):,} 场自然战斗在本轮入口口径下不兼容。"
                 f"其中原生快照或实战入口 HP 不同 {misses.get('rejected/entry_hp_or_native_snapshot_mismatch',0):,} 场，"
                 f"地图到开场期间永久资源变化 {misses.get('rejected/changed_permanent_or_resource_on_entry',0):,} 场。"
                 f"修复 Wuppy 混入主敌方名册的判定后恢复了 {ov['counts'].get('recovered_assay_Z',0):,} 条旧 Boss 进度。"
                 f"仍无法取进度的旧测试 {misses.get('assay_missing',0):,} 条。"
                 f" [复用审计]({LINK}reuse-ov2.json)")
    if config:
        counts=config["train_stats"]
        cov=counts["coverage"]
        lines.append(f"训练库覆盖 {counts['source_worlds']:,} 个独立来源，含 {counts['construction_fingerprints']:,} 个构筑指纹、"
                     f"{counts['build_encodings']:,} 个实体构筑编码与 "
                     f"{counts['query_encodings']:,} 个查询编码。相同构筑可产生不同遭遇、HP 或资源条件的 Query。")
        table(lines,("来源","普通","精英","Boss","低于 40% HP","合法连续进度","专项机制补充"),[
            (p,*[f"{c.get(k,0):,}" for k in ('room/ordinary','room/elite','room/boss','hp/under_40pct',
                                             'verified_progress','targeted_qualified_combination')]) for p,c in cov.items()])
        table(lines,("来源，标签／独立构筑／世界","消耗联动","自损联动","力量多段","能量与抽牌／费用","格挡成长"),[
            (p,*[f"{c.get('mechanism/'+k,0):,} / {counts['mechanism_builds'].get(p,{}).get(k,0):,} / "
                 f"{counts['mechanism_worlds'].get(p,{}).get(k,0):,}"
                 for k in ('exhaust','HP_loss','strength_multihit','energy_draw_or_cost','block_growth')])
            for p,c in cov.items()])
    streams=[("连续生产",loop),("覆盖补充",extra)] if extra else [("连续生产",loop)]
    throughput=[]
    for label,stream in streams:
        verified=stream["counts"].get("verified",0)
        attempted=sum(b["attempted"] for b in stream["batches"])
        spent=[sum(b["seconds"].get(k,0) for b in stream["batches"])/3600 for k in ("battle","proof")]
        failures=" / ".join(f"{k} {v:,}" for k,v in stream["counts"].items() if k!="verified") or "0"
        throughput.append((label,f"{verified:,}/{attempted:,}",n(verified/max(1,stream["wall_s"]),2),
                           n(spent[0],2),n(spent[1],2),failures,f"{stream['planned']-attempted:,}"))
    table(lines,("生产线","严格核验／实际尝试","核验标签/秒","原生对局工时","独立证明工时","未决和异常","截止时未启动"),throughput)
    lines.append(f"[连续生产批次、条件键索引及未决收据]({LINK}production-progress.json)")
    if extra:
        lines.append(f"独立面板工作器全部退出后，利用闲置 CPU 增开低血量、同难度替代遭遇和自然机制组合生产。"
                     f"补充吞吐 {extra_n/max(1,extra['wall_s']):.2f} 条／秒，采用独立请求键和相同绝对停止线。"
                     f" [补充规则]({LINK}supplement-freeze.json) · [补充批次]({LINK}supplement-progress.json)")
    if extension:
        valid=ext_count.get("verified_worlds",0)
        seconds=max(1,extension["wall_s"])
        rejections="，".join(f"{k} {v:,}" for k,v in ext_count.items()
                            if k not in ("verified_worlds","natural","assay"))
        lines.append(f"独立训练来源扩展核验 {valid:,} 个新世界，耗时 {seconds/60:.1f} 分钟，"
                     f"吞吐 {valid/seconds:.3f} 世界／秒。入口拒绝与异常为 {rejections or '0'}。"
                     f" [扩展冻结]({LINK}training-world-freeze.json) · [新世界证据]({LINK}training-world-progress.json)")

    section(lines,"固定库存学习与匹配剂量")
    if seal:
        curve=read(OUT/"training-progress.json")
        table(lines,("模型","Best","共同 Latest","初始开发损失","Best 开发损失","Latest 开发损失","末段裁剪率"),[
            (a,p["step"],seal["latest"],n(curve["history"][0]["dev"][a]["shared_loss"],5),n(p["value"],5),
             n(curve["history"][-1]["dev"][a]["shared_loss"],5), n(curve["history"][-1]["gradient"][a]["clip_rate"]*100,2)+"%")
            for a,p in seal["best"].items()])
        rate=median(row["updates_s"] for row in curve["history"][1:])
        lines.append(f"GPU 实测公共剂量中位速率 {rate:.1f} 步/秒。停止原因为 `{seal['stopped']}`。"
                     f"每个开发区间均保存原两头分项、进度损失、实际裁剪及共同恢复状态。 [固定优化合同]({LINK}training-freeze.json) · "
                     f"[完整曲线]({LINK}training-progress.json) · [封存模型]({LINK}model-sealed.json)")
        for a,p in seal["best"].items():
            last=curve["history"][-1]
            best=next(r for r in curve["history"] if r["step"]==p["step"])
            change=last["dev"][a]["shared_loss"]-p["value"]
            delta=last["train"][a]["shared_loss"]-best["train"][a]["shared_loss"]
            lines.append(f"{a} 在 Best 之后的开发联合损失变化 {change:+.5f}，固定训练探针变化 {delta:+.5f}。"
                         +("训练拟合继续改善而开发回升。" if change>.002 and delta<0 else "本剂量内未见同样明显的后期过拟合。"))
        lines.append("OUTER-1 的历史 Best 到 Latest 开发联合损失由 0.4373 升至 0.4995，训练探针由 0.2739 降至 0.1409。"
                     "比较各实验内部学习趋势时，须保留不同开发面板与剂量的差异。 [OUTER-1 曲线](m1-rep-20-outer-1-results.md)")
    else:
        lines.append("硬截止前仅交付了已核验数据及可恢复状态，正式权重尚未封存。")

    section(lines,"独立绝对能力与低血量")
    if outcome:
        tab=[]
        order=("all","room/ordinary","room/elite","room/boss","stage/early","stage/middle","stage/late",
               "HP/full","HP/intermediate","HP/under_40pct","rare/HP_loss","rare/exhaust")
        for k in order:
            if k not in outcome["absolute"]:
                continue
            for a,stats in outcome["absolute"][k].items():
                q=stats["terminal_query"]
                tab.append((k,a,stats["death"]["n"],q["n"],n(stats["death"]["bce"],4),n(stats["death"]["brier"],4),
                            n(stats["death"]["ece"],4),n(stats["loss"].get("mae"),2),n(stats["loss"].get("rmse"),2),n(q["rmse"],2),
                            range_text(outcome["paired"][k][a]) if a!=OLD else "—"))
        table(lines,("测试组","模型","已证战斗","独立 Query","死亡 BCE","Brier","ECE","存活战损 MAE","存活战损 RMSE",
                     "终局 HP Query RMSE","相对原 BV64 及 95% 区间"),tab)
        lines.append(f"本表使用新确认来源的原生物理结果，冻结前未运行这些预测。校准箱、逐敌人和完整分层见 [独立明细]({LINK}confirmation-analysis.json)。")
        matched=[(group,range_text(c["PROGRESS−DATA"])) for group,c in outcome["paired"].items()
                 if group in order and "PROGRESS−DATA" in c]
        if matched:
            table(lines,("开发选出的 Best 比较范围","PROGRESS − DATA 终局 HP RMSE，95% 区间"),matched)
        latest=outcome.get("matched_latest",{})
        if latest:
            table(lines,(f"同为 {latest['step']:,} 步的 Latest","PROGRESS − DATA 终局 HP RMSE，95% 区间"),
                  [(group,range_text(c["PROGRESS−DATA"])) for group,c in latest["paired"].items() if group in order])
            lines.append("主要权重按各臂共享的开发规则确定。共同 Latest 复评比较完全相同的实际更新数，作为辅助匹配诊断。")

        section(lines,"同难度适配、构筑边际和真实成长")
        table(lines,("同难度不同对手","模型","来源","终局 HP 差 RMSE"),[(k,a,v["n"],n(v["rmse"],2))
              for k,p in outcome["adaptation"].items() for a,v in p.items()])
        tab=[]
        for group in (outcome["growth"],outcome["marginal"]):
            for kind,summary in group.items():
                for a,r in summary["arms"].items():
                    ci=r["gain_ci"]
                    tab.append((kind,a,summary["roots"],n(r["error"]["rmse"],2),n(r["cross_fold_MSE"],2),
                                n(100*r["direction_accuracy"],1)+"%" if r["direction_accuracy"] is not None else "—",r["directional_n"],
                                range_text(dict(rmse_delta=r["error"]["rmse"]-summary["arms"][OLD]["error"]["rmse"],ci=r["RMSE_delta_ci"])) if a!=OLD else "—",
                                n(r["chosen_gain_vs_outer1"],2)+ (f" [{n(ci[0],2)},{n(ci[1],2)}]" if ci else "")))
        table(lines,("专项","模型","完整来源","终局 HP 差 RMSE","跨折 MSE","同折同号根方向正确率","明确方向根",
                     "相对原 BV64 RMSE 差及区间","相对原 BV64 选择兑现 HP"),tab)
        lines.append("跨折误差可为负，保留有限样本下的去噪估计。成长两边在相同合法精英遭遇和共同 HP 口径下接受原生战斗，"
                     "并保留二者实际剩余药水。明确方向要求两折均达到 2 HP 且同号。")

        section(lines,"连续 Boss 击杀进度")
        table(lines,("范围","模型","标签","MAE","RMSE","实际均值","预测均值","相对本模型 P/L 控制 RMSE 差及区间"),[
            (kind,arm,metric["n"],n(metric["mae"],4),n(metric["rmse"],4),n(metric["target_mean"],3),n(metric["prediction_mean"],3),
             range_text(metric.get("paired_RMSE_vs_own_PL",{})))
            for kind,arms in outcome["progress"].items() if isinstance(arms,dict) for arm,metric in arms.items()])
        lines.append("OUTER-1 与 DATA 的进度参照为 1−死亡概率。PROGRESS 使用独立的连续输出头。另用开发集真实 Boss 进度"
                     "对各模型的存活和战损两个评分作同一形式的最小二乘校准，其中含两个评分的交互项。确认集冻结后用来检验连续头是否优于这一两头参照。"
                     "高死亡概率区域按冻结原模型的 p≥0.90 定义，实际失败单独给出。")

    section(lines,"夜间调度、回收与证据边界")
    rows=[]
    for j in receipt["jobs"]:
        rows.append((j["module"]," ".join(j["args"]) or "—",i125(j["start"]),i125(j["stop"]),n(j["seconds"]/60,2),
                     n(j["peak_mb"],0),n(j["peak_gpu"],0),j["exit"]))
    table(lines,("Job","阶段","开始 北京时间","结束 北京时间","耗时 min","Job RAM 峰值 MB","GPU 峰值 MB","退出"),rows)
    lines.append(f"OUTER-2 已于 {lineage['ov_end']} 完成资产封存。OUTER-3 实际启动于 {clock['started']}，"
                 f"生产停止线 {freeze['data_stop']}，停止原因 `{loop['stop']}`。"
                 f"归档于 {receipt['at']} 核验 {receipt['assets']:,} 个外置资产，各 Windows Job 活动成员均为零。"
                 f"合同硬截止 {clock['hard']}。 [归档与工作器]({LINK}archive.json)")
    if outcome:
        section(lines,"研究判断")
        for label,key in (("整体绝对终局 HP","all"),("低于 40% HP","HP/under_40pct"),
                          ("自损组合","rare/HP_loss"),("消耗组合","rare/exhaust")):
            group=outcome["paired"].get(key,{})
            if not group:
                lines.append(f"- {label}暂无可比的新独立样本。")
                continue
            report="。".join(f"{arm} {range_text(metric)}，{verdict(metric['ci'])}" for arm,metric in group.items() if arm!="PROGRESS−DATA")
            lines.append(f"- {label}的终局 HP RMSE 相对原 BV64。{report}。")
        for name,population in (outcome["marginal"]|outcome["growth"]).items():
            report="。".join(f"{arm} {verdict(stats['RMSE_delta_ci'])}" for arm,stats in population["arms"].items() if arm!=OLD)
            lines.append(f"- {name} 有 {population['roots']} 个完整配对根。价值差 RMSE 相对原 BV64。{report}。")
        for scope in ("all","actual_failure","outer1_death_p_ge_90pct"):
            item=outcome["progress"].get(scope,{}).get("BV64-PROGRESS",{}).get("paired_RMSE_vs_own_PL")
            if item:
                lines.append(f"- Boss 进度 {scope}。相对同模型的两个原任务评分，RMSE 差 {range_text(item)}，{verdict(item['ci'])}。")
        lines.append("")
        lines.append("自然标签有可复用的独立原生证据，适用范围由入口兼容性定义。扩大数据后与 OUTER-1 的差异同时包含训练剂量和新分布。"
                     "DATA 与 PROGRESS 用同一库存和选点规则，共同 Latest 也提供精确剂量匹配。"
                     "实际策略能力、不同战斗续策、罕见组合的专门机制归因和第二幕以上的泛化仍需其他证据。")
    else:
        lines.append("保留已核验库存和全部可恢复状态。独立能力结论尚未取得完整证据。")
    (REPO/'docs/m1-rep-20-outer-3-results.md').write_text("\n".join(lines).replace("；","。")+"\n", encoding="utf8")


if __name__=="__main__":
    render()
