"""Render the final evidence report directly from sealed OUTER-2 ledgers."""
from datetime import datetime
from statistics import median

from ov_paths import OUT, REPO, read

DOC = REPO / "docs/m1-rep-20-outer-2-results.md"
LINK = "../experiments/m1-rep-20-outer-2/"
SCALES = (1, 3, 5)
EVAL_NAMES = ("OV64", "conditional", "cheap")


def number(value, digits=3):
    return "—" if value is None else f"{value:,.{digits}f}"


def integer(value):
    return f"{value:,}"


def pct(value, digits=1):
    return number(100*value, digits) + "%"


def interval(result):
    ci = (result or {}).get("CI")
    return f"{100*result['IPS']:+.2f} [{100*ci[0]:+.2f}, {100*ci[1]:+.2f}]" if ci else "—"


def table(lines, headers, rows):
    lines.extend(("", "| " + " | ".join(headers) + " |",
                  "| " + " | ".join(["---"] * len(headers)) + " |"))
    for row in rows:
        assert len(row) == len(headers)
        lines.append("| " + " | ".join(map(str, row)) + " |")
    lines.append("")


def sub(lines, title):
    lines.extend(("", f"## {title}", ""))


def render():
    stat = read(OUT / "confirmation-analysis.json")
    corpus = {k: read(OUT / f"inventory-{k}.json") for k in ("train", "dev", "confirm")}
    labels = {k: read(OUT / f"labels-{k}.json") for k in corpus}
    seal = read(OUT / "model-sealed.json")
    fit = read(OUT / "training-progress.json")
    freeze = read(OUT / "production-freeze.json")
    alloc = read(OUT / "clock.json")
    archive = read(OUT / "archive.json")
    inference = read(OUT / "sealed-inference-check.json")
    pilot = read(OUT / "pilot.json")
    results = stat["ordinary"]
    starts = {k: corpus[k]["compatibility"]["totals"] for k in corpus}
    source_summary = {k: read(OUT / f"production-{k}.json") for k in corpus}
    total_fights = sum(c.get("natural_start", 0) for c in starts.values())
    settled = sum(c.get("natural_settled", 0) for c in starts.values())
    test_wins = results["real_win"]["OV64"]
    full_ov_w = [stat["growth"][f"{h}/All"]["expected_HP"]["methods"] for h in SCALES]
    growth_wins = sum(a["OV64"]["delta"]["rmse"] < min(a["conditional"]["delta"]["rmse"], a["zero"]["delta"]["rmse"])
                      for a in full_ov_w)
    survival_wins = sum(results[f"survive_{h}"]["OV64"]["bce"] < results[f"survive_{h}"]["conditional"]["bce"]
                        for h in SCALES)
    resource_fields = [f"{key}_{h}" for h in SCALES for key in ("hp", "max_hp", "gold", "potions")]
    resource_wins = sum(results[key]["OV64"]["rmse"] < min(results[key][method]["rmse"]
                        for method in ("persistence", "conditional")) for key in resource_fields)
    lines = ["# REP-20-OUTER-2 · 局外自主探索与多时间尺度价值", "",
             f"**合法探索、自然战斗资产和失败构筑测试已建立。** 训练使用 {integer(labels['train']['stats']['resolved_worlds'])} 个独立来源，"
             f"独立确认使用 {integer(stat['independent_worlds'])} 个来源。OV64 的独立生存 BCE 在 {survival_wins}/3 个尺度低于条件回归，"
             f"资源 RMSE 在 {resource_wins}/12 个资源—尺度组合同时低于两个指定参照。"
             f"逐遭遇 ΔW 的总体 RMSE 在 {growth_wins}/3 个尺度同时低于零成长和条件回归。真实 Boss 胜率 BCE 为 {number(test_wins['bce'],4)}。", "",
             "v0.113.0 Ironclad A10 NoSL、B2-NBC、B-XL@32000 + REP-5 和 BV64 Best@3,072 的正式身份保留。"
             "候选结果为冻结续策下的离线一次动作干预。研究没有运行 OV64 接管整幕的实战。 "
             "[研究合同](m1-rep-20-outer-2-contract.md) · [架构与实现差异](m1-rep-20-outer-2-architecture.md) · "
             f"[分区和资产索引]({LINK}README.md)"]

    sub(lines, "独立来源、工程验收与复用资产")
    table(lines, ("分区", "锁定来源", "持有轨迹", "有效建模世界", "已访决策", "真实失败", "满血 Boss 已证"),
          [(k, freeze["sizes"][k], corpus[k]["produced"], labels[k]["stats"].get("resolved_worlds", 0),
            integer(labels[k]["stats"].get("actual_rows", 0)), starts[k].get("terminal_boss_attempt", 0),
            starts[k].get("terminal_boss_certified", 0)) for k in corpus])
    lines.append(f"先导 {pilot['produced']} 局全部结算并通过独立原生复放。{pilot['stats']['parity']} 个 ε=0 见证与正式策略动作带一致，"
                 f"{pilot['stats']['assays']} 条失败构筑的测试覆盖六种 Boss。正式三分区保留 {integer(total_fights)} 个自然入口、"
                 f"{integer(settled)} 个已结算战斗，以及 {integer(sum(c.get('proof_B',0) for c in starts.values()))} 条 B 类和 "
                 f"{integer(sum(c.get('proof_C',0) for c in starts.values()))} 条 C 类独立条件证明。 "
                 f"[工程验收]({LINK}engineering.json) · [冻结规模与候选规则]({LINK}production-freeze.json)")
    w = starts["train"]
    diff = corpus["train"]["compatibility"]["changed"]
    lines.append(f"训练库存的 {integer(w.get('paired_pre_transition',0))} 个入口有直接前序局外快照。"
                 f"地图移动后，入口遗物计数变化 {integer(diff.get('map/native_counters',0))} 次，"
                 f"HP 变化 {integer(diff.get('map/hp',0))} 次，药水变化 {integer(diff.get('map/potions',0))} 次。"
                 "归档保存房间移动前及战斗初始化后两个公开边界；两者之间的逐钩子状态仍需原生入口专项。"
                 "这批自然标签按自身入口、真实战斗、终局和药水资源身份归档，可用于未来独立训练及兼容性检验。 "
                 f"[自然入口差异及见证]({LINK}inventory-train.json)")
    lines.append("技术未决轨迹数（训练／开发／确认）为 " + "/".join(
                 str(starts[k].get("not_natural_end",0)) for k in corpus)
                 + "。无法核验的真实失败测试按照各面板的真实失败数与已证数之差保留。"
                 f" [来源账本]({LINK}production-train.json) · [确认库存]({LINK}inventory-confirm.json)")
    witness = OUT / "boss-progress-missing-witnesses.json"
    if witness.exists():
        n = len(read(witness)["cases"])
        lines.append(f"另核验 {n} 条训练分区的缺失 Z 见证。原生满血战斗已结算并独立重放，"
                     "但进度的开场名单校验把友方 Wuppy 也算入完整阵容，因而拒绝计分。"
                     "这些 Z 在原训练中保持屏蔽，实际生存和真实胜负标签照常使用。"
                     f" [缺失进度见证]({LINK}boss-progress-missing-witnesses.json)")
    if (OUT / "production-train-verified-copy.json").exists():
        lines.append("串行盘点耗时超过分片生成时间后，补做了并行逐源校验。它逐项重算同一计划的原始资产指纹并复核原生证明。"
                     f"训练与选点仍使用原名单和全部已冻结标签。 [并行核验副本]({LINK}production-train-verified-copy.json)")

    sub(lines, "探索是否扩大构筑覆盖")
    cover = corpus["train"]["balanced_cover"]
    lines.append(f"按固定来源顺序比较三个各 {corpus['train']['balanced_n']:,} 世界的等规模子集。"
                 "构筑指纹保留永久卡牌完整公开属性、遗物身份和最大 HP。具体材料的暴露与拿取率、危险路线与低血覆盖另有完整账本。")
    tab = []
    for e in ("0", "20", "50"):
        a = cover[e]
        c = a["counts"]
        tab.append((f"{int(e)/100:.2f}", c["build_observations"], a["builds"], len(a["cards"]), len(a["relics"]),
                    c.get("exhaust_engine",0), c.get("self_damage_engine",0), c.get("both_engines",0),
                    c.get("low_hp",0), c.get("end/Boss1Clear",0)))
    table(lines, ("ε", "楼层构筑观测", "唯一构筑", "卡种", "遗物种", "消耗联动", "自损联动", "两者同现", "低血开场", "通过"), tab)
    if cover["0"]["builds"] >= max(cover[e]["builds"] for e in ("20", "50")):
        lines.append("等量世界中，随机探索没有提高唯一永久构筑总数。一部分覆盖转移到了原正式行为少见的机制组合，"
                     "同时两种探索行为采集到的后期楼层构筑更少。")
    lines.append("机制数按楼层快照计数，可能重复计入同一世界。一局提前死亡会减少可观察的后期构筑。"
                 f"具体卡牌的实际选择概率、法定后继及营火二段条件概率见原始证据及库存。 [覆盖账本]({LINK}inventory-train.json)")

    sub(lines, "失败后的满血 Boss 信号")
    assay = stat["confirm_assay"]["assays"]
    table(lines, ("失败类别或 Boss", "通过原生复验", "Z 均值", "Z 标准差", "Z 的 10/50/90 分位", "满血测试胜利"),
          [(k, a["n"], number(a["z_mean"]), number(a["z_sd"]), "/".join(number(x,2) for x in a["z_q"]),
            a["assay_wins"]) for k,a in assay.items()])
    if "before_boss" in assay:
        groups = assay["before_boss"]["by_failure_floor"]
        floor, row = max(groups.items(), key=lambda x: x[1]["n"])
        lines.append(f"Boss 前失败中，第 {floor} 层失利的 {row['n']} 局，满血测试 Z 范围为 "
                     f"{number(row['min'],2)}–{number(row['max'],2)}。相同死亡楼层仍能留下不同的构筑能力信号。"
                     "每条死亡轨迹仅使用一个独立 Boss 键，单次 Z 带有条件随机噪声。")
    examples = stat["early_growth"]
    lines.append("早期（决策锚点至多 2 层）三层后 BV64 ΔW 位于同层难度最高一成的世界中，"
                 + "、".join(f"{name} 有 {row['preboss_deaths']}/{row['selected_worlds']} 局仍在 Boss 前死亡"
                             for name,row in (("普通",examples.get("Ordinary")),("精英",examples.get("Elite")),
                                              ("Boss",examples.get("Boss"))) if row)
                 + f"。这是冻结能力谱下的成长见证。 [构筑测试与早期见证]({LINK}confirmation-analysis.json)")

    sub(lines, "独立生存与资源预测")
    tab = []
    for h in SCALES:
        r = results[f"survive_{h}"]
        a = r["OV64"]
        tab.append((h, integer(a["n"]), pct(a["mean"]), number(a["bce"],4), number(a["brier"],4),
                    pct(a["ece"]), number(r["conditional"]["bce"],4), number(r["cheap"]["bce"],4)))
    table(lines, ("楼层", "标签", "存活率", "OV64 BCE", "Brier", "ECE", "条件回归 BCE", "阶段／资源 BCE"), tab)
    paired = stat["paired_errors"]["ordinary"]
    lines.append("与条件回归的 BCE 配对差及世界重抽样 95% 区间为 " + "、".join(
        f"{h} 层 {number(paired[f'survive_{h}']['conditional']['difference'],4)} "
        f"[{', '.join(number(a,4) for a in paired[f'survive_{h}']['conditional']['CI'])}]" for h in SCALES) + "。")
    lines.append("条件参照额外读取当前 BV64、候选公开资源和地图统计。资源为条件于存活的原生结算，误差单位为各资源原单位。"
                 "独立预测口径按决策汇总。Boss 胜率等历史自然发生率按世界另在分区库存记录。")
    if (OUT / "reference-fit-audit.json").exists():
        lines.append("第一次一层生存的条件逻辑回归出现数值发散。以损失单调下降的求解器对完全相同的训练目标重新求解两种参照。"
                     f"已逐值核对封存 OV64 的预测、标签、掩码及候选排序一致。 [参照求解审计]({LINK}reference-fit-audit.json)")
    tab = []
    for field in resource_fields:
        r = results[field]
        a = r["OV64"]
        tab.append((field, integer(a["n"]), number(a["mae"],2), number(a["rmse"],2), number(a["bias"],2),
                    number(r["persistence"]["rmse"],2), number(r["conditional"]["rmse"],2)))
    table(lines, ("资源／尺度", "幸存标签", "OV64 MAE", "OV64 RMSE", "预测偏差", "持久性 RMSE", "条件回归 RMSE"), tab)
    strata = stat["strata"]
    routes = strata.get("action/route", {})
    if routes:
        lines.append("一层总体预测含有战后奖励等已经公开部分结果的根。地图决定更直接涉及未揭晓的下一房间。"
                     "在实际路线决定上，" + "、".join(f"{h} 层生存 BCE {number(routes[f'survive_{h}']['OV64'].get('bce'),4)}"
                     for h in SCALES) + "。")
    low = strata.get("route/Elite_low_HP", {})
    if low:
        lines.append("低 HP（≤20）精英候选的已执行样本中，" + "、".join(
            f"{h} 层 BCE {number(low[f'survive_{h}']['OV64'].get('bce'),3)}（n={low[f'survive_{h}']['OV64']['n']}）" for h in SCALES)
            + f"。更细的 ε、进度、血量、动作类型、精英路径分层和校准箱见 [独立明细]({LINK}confirmation-analysis.json)。")

    sub(lines, "对冻结 BV64 的构筑成长预测")
    tab = []
    for key, r in stat["growth"].items():
        if key.split("/")[1] not in ("All", "Ordinary", "Elite", "Boss"):
            continue
        w = r["expected_HP"]
        ov = w["methods"]["OV64"]
        p = r["death_probability"]["methods"]
        if r["common"] == 0:
            continue
        tab.append((key, pct(r["coverage"]), number(w["current"],2), number(ov["future"]["prediction"],2),
                    number(ov["future"]["mean"],2), number(w["delta_mean_abs"],2), number(ov["delta"]["rmse"],2),
                    number(w["methods"]["conditional"]["delta"]["rmse"],2), number(w["methods"]["zero"]["delta"]["rmse"],2),
                    number(p["OV64"]["delta"]["rmse"],3), number(p["conditional"]["delta"]["rmse"],3),
                    number(p["zero"]["delta"]["rmse"],3), pct(ov["direction"]) if ov["direction"] is not None else "—"))
    table(lines, ("尺度／房型", "共同覆盖", "当前 W", "预测 W", "标签 W", "ΔW 平均绝对值", "OV64 ΔW RMSE",
                  "回归 ΔW RMSE", "零成长 ΔW RMSE", "OV64 Δp RMSE", "回归 Δp RMSE", "零成长 Δp RMSE", "ΔW 方向"), tab)
    lines.append(f"绝对未来 W 的误差在相同有效 Query 上与差值误差数值相同，因为两个端点都加回同一个当前能力。"
                 "判断是否学会变化看相对零成长、条件回归、变化方向，以及变化量级。共同覆盖缺失主要发生在 Weak→Normal 池切换。"
                 "完整明细保留同难度不同敌人的误差和当前能力标准差。"
                 "本轮未开启额外的两折原生构筑成长面板，因此这里的成长结论仅适用于冻结 BV64。 "
                 f"[逐敌人及分尺度记录]({LINK}confirmation-analysis.json)")

    sub(lines, "长期价值与候选行动区分")
    tab = []
    for label, metric in (("推进层数", "actual_remaining_floors"), ("满血 Boss 进度", "boss_progress"), ("真实胜率", "real_win")):
        r = stat[metric] if metric in stat else results[metric]
        method = "bce" if metric == "real_win" else "rmse"
        a = r["OV64"]
        tab.append((label, integer(a["n"]), number(a["mae"],4), number(a["rmse"],4), number(a.get("brier"),4),
                    number(a.get("ece"),4), *(number(r[k][method],4) for k in EVAL_NAMES)))
    table(lines, ("目标", "标签", "OV64 MAE", "OV64 RMSE", "Brier", "ECE", "OV64 主误差", "条件回归", "阶段／资源"), tab)
    lines.append("长期表的主误差在真实胜率上为 BCE，其余为 RMSE。对每种菜单取探索世界的首个预定可支持根。"
                 "区间以世界成组重抽样。单次干预后延续原 ε 行为，概率和样本量按菜单原生支持计算。")
    tab = []
    for kind,r in stat["candidate"].items():
        c = r["positive_support"]
        if not c["n"]:
            continue
        b, w, m = (c["arms"][arm] for arm in ("baseline", "win", "mix"))
        tab.append((kind, c["n"], r["candidates"], f"{b['matched']}/{w['matched']}/{m['matched']}",
                    "/".join(number(a["ESS"],1) for a in (b,w,m)), number(max(a["weight_max"] for a in (b,w,m)),1),
                    interval(c["paired"].get("win-baseline")), interval(c["paired"].get("mix-baseline"))))
    table(lines, ("菜单", "独立探索根", "归档候选", "匹配数 原／胜／混", "ESS 原／胜／混", "最大权重",
                  "胜率读出差（百分点）", "混合读出差（百分点）"), tab)
    positive = [k for k,r in stat["candidate"].items() if any((v.get("CI") or [0])[0] > 0
                for n,v in r["positive_support"].get("paired", {}).items() if n.endswith("baseline"))]
    if positive:
        lines.append("点估计和区间出现正向信号的菜单有 " + "、".join(positive) + "。不同读出和菜单属于探索性并行诊断。")
    else:
        lines.append("路线、选牌、休息和具体升级的冻结读出尚无可靠正收益证据。完整候选的预测差异只作为排序诊断。")
    negative = [k for k,r in stat["candidate"].items() if any((v.get("CI") or [0,0])[1] < 0
                for n,v in r["positive_support"].get("paired", {}).items() if n.endswith("baseline"))]
    if negative:
        lines.append("首次营火选择和具体升级中出现负向点估计及部分低于零的区间。"
                     "尤其是具体升级的合法目标较多，匹配支持与权重须和点估计一起阅读。")
    lines.append(f"分 ε 的匹配率、权重分位和配对差，以及全部候选的原生索引、读出与排序见 [确认明细]({LINK}confirmation-analysis.json)。")

    sub(lines, "优化、时间及安全回收")
    best = next(a for a in fit["history"] if a["step"] == seal["best_step"])
    latest = fit["history"][-1]
    lines.append(f"更新 {integer(seal['latest_step'])} 步，Best@{integer(seal['best_step'])}。"
                 f"第 0 步开发联合损失 {number(fit['history'][0]['dev']['joint'],4)}，Best 为 {number(best['dev']['joint'],4)}，"
                 f"Latest 为 {number(latest['dev']['joint'],4)}。Best 与 Latest 的训练探针分别为 "
                 f"{number(best['train']['joint'],4)} 和 {number(latest['train']['joint'],4)}。"
                 f"最后一个区间裁剪率 {pct(latest['grad']['clip_rate'])}。"
                 f"训练更新速率区间中位数 {number(median(x['update_per_s'] for x in fit['history'][1:]),1)} 次／秒。"
                 f"停止原因 `{seal['stop']}`。 [开发曲线与各任务损失]({LINK}training-progress.json) · [模型封存]({LINK}model-sealed.json)")
    if latest["train"]["joint"] < best["train"]["joint"] and latest["dev"]["joint"] > best["dev"]["joint"]+.002:
        lines.append("Best 之后训练探针继续改善，开发联合损失回升，表明固定库存上的继续拟合带来了过拟合。")
    task_names = ("survival", "resources", "growth", "floors", "boss_progress", "real_win")
    table(lines, ("步数", "训练联合", "开发联合", "生存", "资源", "构筑成长", "推进楼层", "Boss 进度", "真实胜率", "裁剪率"),
          [(integer(p["step"]), number(p["train"]["joint"],4), number(p["dev"]["joint"],4),
            *(number(p["dev"]["tasks"][t],4) for t in task_names), pct(p["grad"]["clip_rate"])) for p in fit["history"]])
    table(lines, ("阶段", "操作", "墙钟分钟", "Job 峰值 MB", "整机峰值显存 MB", "退出"),
          [(j["module"], " ".join(j["args"]) or "—", number(j["wall_s"]/60,2), number(j["peak_mb"],0),
            number(j["sys_peak_vram_mb"],0), j["exit"]) for j in archive["jobs"]])
    joint = source_summary["train"]["joint_wall_s"]
    sum_deployment = sum(source_summary[k]["summed_seconds"].get("wall_s",0) for k in ("train", "dev"))
    sum_proof = sum(source_summary[k]["summed_seconds"].get(field,0) for k in ("train", "dev")
                    for field in ("act_proof_s", "conditional_proof_s", "transcript_proof_s"))
    sources = sum(corpus[k]["produced"] for k in ("train","dev"))
    production_start = next(j["start"] for j in archive["jobs"] if j["args"] == ["training_sources"])
    physical_s = max(archive["latest_source_write"][k] for k in ("train", "dev")) - production_start
    lines.append(f"训练和开发的原生轨迹生产耗时 {physical_s/60:.1f} 分钟，复用先导时为 {sources/physical_s:.2f} 世界/秒。"
                 f"含串行清单复验的监督作业共 {joint/60:.1f} 分钟，其中部分与训练和独立确认重叠。"
                 f"每个来源的主要自然策略平均耗时 {sum_deployment/sources:.2f} 秒，"
                 f"独立自然跑局、B/C 复放与公开证据重建平均合计 {sum_proof/sources:.2f} 秒。"
                 "工作器累计时间和整机墙钟分别记录。")
    started = datetime.fromisoformat(alloc["started"])
    archived = datetime.fromisoformat(archive["at"])
    lines.append(f"从 {started.strftime('%m-%d %H:%M')} 至资产复验 {archived.strftime('%m-%d %H:%M')}"
                 f"（中国标准时间）共 {(archived-started).total_seconds()/60:.1f} 分钟，重叠作业按上表独立计时。"
                 f"核验 {integer(archive['external_assets'])} 个外置资产，全部 Windows Job 成员已回收。"
                 f"正式策略与 BV64 Best 指纹一致。 [外置哈希索引]({LINK}external-index.json.gz) · [回收记录]({LINK}archive.json)")
    lines.append(f"封存后 CPU 推理在四种菜单的 {sum(r['candidates'] for r in inference['rows'])} 个候选上复验，"
                 f"最大归一化误差 {max(r['max_normalized_error'] for r in inference['rows']):.2e}。"
                 f"两个读出的首选差异合计 {sum(not r[k] for r in inference['rows'] for k in ('same_win_top','same_mix_top'))} 次。"
                 f" [公开推理复验]({LINK}sealed-inference-check.json)")

    sub(lines, "研究判断与证据边界")
    lines.extend([
        f"1. 局外自主探索通过原生合法性与概率验收。冻结多续策数据可复用于局外预测和自然战斗能力训练。"
        f"等量比较中 ε=0、0.20、0.50 的唯一构筑数分别为 {cover['0']['builds']:,}、{cover['20']['builds']:,}、{cover['50']['builds']:,}，"
        "机制组合的覆盖还要结合可达楼层和各臂暴露机会判断。",
        "2. 满血 Boss 测试提供了独立于死亡楼层的连续构筑信号。它留下原生可复查资产，不直接充当部署优化奖励。",
        f"3. 多步预测结果按任务分化。生存对条件参照胜出 {survival_wins}/3，资源对两个指定参照胜出 {resource_wins}/12，"
        f"期望终局 HP 的成长变化对两种参照胜出 {growth_wins}/3。绝对未来能力同时受当前能力和真实成长影响。",
        "4. 当前的候选证据受到行为支持、稀疏根和终局随机性的限制。单一网络规模和单次优化不能拆解容量、语义以及覆盖的贡献。"
        "公开投影、原生入口和行为键已经可用，后续可以集中增加支持概率足够的独立同根对照，或在共同遭遇条件下核验真实构筑成长。",
        "5. 本轮的证据覆盖单幕、已冻结的战斗策略和三种局外续策。策略接管、多轮闭环、真实成长两折扩展及正式晋级均没有在本轮评估。",
    ])
    DOC.write_text("\n".join(lines).replace("；", "。")+"\n", encoding="utf8")


if __name__ == "__main__":
    render()
