"""Render the Chinese delivery from audited production counts."""
from datetime import datetime
from statistics import median

from prod_paths import OUT, REPO, ROOMS, read


def f(x):
    return f"{x:,}"


def n(d,key):
    return d.get(key,0)


def report():
    final = read(OUT/"formal-metrics.json")
    pilot = read(OUT/"pilot-metrics.json")
    archive = read(OUT/"archive.json")
    progress = read(OUT/"formal-progress.json")
    budget = read(OUT/"budget.json")
    start = datetime.fromisoformat(budget["start"])
    stop = datetime.fromisoformat(archive["archived_at"])
    wall = (stop-start).total_seconds()
    planned = 65536
    groups = sum(final["accepted"].values())
    natural_total = 16384 + sum(v.get("fresh",0) for v in final["cohorts"].values())
    branches = 3*groups
    later = sum(v.get("later_C",0) for v in final["cohorts"].values())
    original_c = {"Elite":32923,"Boss":57888}
    w = final["clocks"]
    t = pilot["clocks"]
    formal_jobs = [read(OUT/"jobs"/e.name) for e in (OUT/"jobs").glob("produce-*.json")]
    formal_jobs = [j for j in formal_jobs if j["args"] == ["formal"] or j["args"][:1] == ["formal"]]
    formal_wall = sum(j["stop"]-j["start"] for j in formal_jobs)
    formal_cpu = sum(j["cpu"] for j in formal_jobs)
    formal_peak = max((j["peak_mb"] for j in formal_jobs),default=0)
    wave_rates = [wave["stats"]["complete"]/wave["elapsed"] for wave in progress["waves"] if wave["elapsed"]]
    total_wave_seconds = sum(wave["elapsed"] for wave in progress["waves"])
    measured = sum(wave["stats"]["complete"] for wave in progress["waves"] if wave["elapsed"])
    assert measured <= sum(c["groups_produced"] for c in final["cohorts"].values())
    cold_rates = [i for j in formal_jobs for i in j["samples"] if i.get("ram_mb") is not None]
    min_free = min((i["ram_mb"] for i in cold_rates),default=0) / 1024
    gpu_metrics = [gpu for i in cold_rates for gpu in i.get("gpus") or []]
    gpu_peak = max((x["utilization_pct"] or 0 for x in gpu_metrics),default=0)
    source_wall = sum(i["production_s"] for i in progress["sources"])
    source_worlds = sum(i["worlds"] for i in progress["sources"])
    raw_groups = sum(v["groups_produced"] for v in final["cohorts"].values())
    all_branches = 3*raw_groups
    total_outputs = 4*groups
    target = "达到两类各 32,768 组。" if groups==planned else f"距目标还差 {f(planned-groups)} 组，按截止守卫保留已核验成果。"
    parts = [
        "# REP-12-TEMP-2A 大规模同根多候选经验生产",
        "",
        "基点 eec95fcbb6385e3577217e9cf33653b3d81997ba，研究分支 research/m1-rep-9d2a。",
        "",
        f"正式语料为 **{f(groups)} 组、{f(total_outputs)} 条四路配对续战记录**。{target}"
        f"正式入组的分支有 {f(branches)} 条。共覆盖 {f(final['worlds']['total'])} 个来源世界。"
        f"从任务启动到归档耗时 {wall/60:.1f} 分钟。续策固定为 U5313、旧 C、O96，全部标签来自真实原生终局。",
        "",
        "## 正式记录",
        "",
        "| 房间 | 完整组 | 实际部署路线引用 | 分支路线 | 起点 C | 后续分支 C | 唯一世界 | 训练组 / 留出组 | 12J / 新来源组 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in ROOMS:
        c = final["cohorts"].get(r,{})
        q = final["accepted"].get(r,0)
        parts.append(f"| {r} | {f(q)} | {f(q)} | {f(3*q)} | {f(4*q)} | {f(n(c,'later_C'))} | "
                     f"{f(n(final['worlds']['by_label'],r+'/all'))} | {f(n(c,'train_groups'))} / {f(n(c,'holdout_groups'))} | "
                     f"{f(n(c,'legacy_groups'))} / {f(n(c,'fresh_groups'))} |")
    parts.extend(["",
        f"原 12J 自然目录保留 16,384 场、{f(sum(original_c.values()))} 个 C。"
        f"连同新来源的 O96 自然入口，共保留 {f(natural_total)} 份自然记录，包括失败和未决。"
        f"正式配对引用的 {f(groups)} 个自然起点 C 仍只计一次点态监督。"
        f"正式分支净增加 {f(branches)} 个起点 C 和 {f(later)} 个后续 C。"
        f"已核验但超过房间配额的 {f(raw_groups-groups)} 组保留在原始分片，未入正式索引。",
        "",
        "## 先导",
        "",
        "先导由来源世界散列排序，按房间等额准入。384 组为先导主样本。并行波次还完成了同合同的额外组，正式阶段按原合同导入全部可用结果。",
        "",
        "| 房间 | 自然入口 | 有完整组的入口 | 先导准入组 | 原始完成组 | 起点与后续 C/组 | 分支差值均值 / 样本标准差 | 最近分数备选均值 / 标准差 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for r in ROOMS:
        c = pilot["cohorts"][r]
        a = pilot["accepted"][r]
        v = pilot["paired_hp"][r+"/all"]
        close = pilot["paired_hp"][r+"/nearest_old"]
        parts.append(f"| {r} | {c['attempted']} | {c['with_group']} | {a} | {c['groups_produced']} | "
                     f"{(c['candidate_C']+c['later_C'])/a:.2f} | {v['mean']:+.2f} / {v['sd']:.2f} HP | {close['mean']:+.2f} / {close['sd']:.2f} HP |")
    pilot_b = t["independent_audits"]
    parts.extend(["",
        f"先导对 {f(pilot_b)} 条分支做了独立原生重放。"
        f"波次墙钟 {t['production_wave_wall_s']:.2f} 秒。"
        f"单入口复原和旧菜单重建为 {t['legacy_restore_wall_ns']/120e6:.1f} 工作器毫秒，"
        f"单分支至终局为 {t['branch_wall_ns']/pilot_b/1e6:.1f} 毫秒，"
        f"独立核验 {t['independent_audit_ns']/pilot_b/1e6:.1f} 毫秒。"
        f"从物理快照复制分支平均 {t['branch_copy_ns']/pilot_b/1e3:.1f} 微秒。"
        "这些时间包含流水中各工作器等待，不能直接相加为整机墙钟。",
        "",
        "配对差按备选终局 HP 减原部署终局 HP 计算。一组共享原物理随机状态，分支间差值的标准差保留了候选差异和该物理世界的随机分量。单世界配对未单独识别同一策略的条件随机方差。",
        "",
        "## 冻结选择与核验",
        "",
        "只从实际物理轨迹上的可部署 O96 菜单取根。旧 C 以原 FP32 全菜单打分。每个实际部署 C 只作一个根组，每场每类原生入口最多 12 组。顺序按实际物理查询步，终局选项无起点 C，计入筛选原因。候选去重先保留引擎原生精确状态规则，再比较完整公开 C 与物理动作前缀。",
        "",
        "每组保留原部署、旧分最接近与资源差异最大的各一项。第四项优先公开能力、意图和机制差异。固定散列桶约八分之一取剩余候选的旧分低尾。候选选择未读取真实未来、结算标签或隐藏随机状态。资源差异只参与选样，没有写入监督。",
        "",
        "FAST-1 的研究副本记录真实 Driver。每条分支从同一物理根的复制体执行冻结搜索产生的完整确定性路线，验证实际起点 C 后再启用旧 O96 至终局。随机流随复制体保留其原生行为，分支中不同调用自然分开。独立冻结工具从战斗入口强制重放完整物理动作带并检查边界、牌区、消耗、胜负及结算。已有 12J 原自然路线复用原核验，重建只用于恢复原菜单和确认其旧评分摘要。分支内没有递归采集。",
        "",
        "| 房间 | 参加扫描 | 有完整组 | 无完整根 | 无参考菜单 | 少于四个真实 C | 去重后不足四个 | 终局部署菜单 | 分支候选 C 不一致或未决 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for r in ROOMS:
        c = final["cohorts"].get(r,{})
        m = final["menu_rejections"].get(r,{})
        parts.append(f"| {r} | {f(n(c,'attempted'))} | {f(n(c,'with_group'))} | {f(n(c,'no_eligible_root')+n(c,'no_complete_branch_group'))} | "
                     f"{f(n(m,'no_reference'))} | {f(n(m,'fewer_than_four_live'))} | {f(n(m,'fewer_than_four_distinct'))} | "
                     f"{f(n(m,'terminal_deployment'))} | {f(n(m,'branch_C_mismatch')+n(m,'unsettled_branch'))} |")
    parts.extend(["",
        "| 房间 | 近分备选 | 资源取舍 | 机制优先 | 额外资源 | 旧分低尾 | 任一机制差异 | 旧分差 ≤1.5 HP |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for r in ROOMS:
        m = final["category"].get(r,{})
        counts = [n(m,k) for k in ("nearest_old","resource_tradeoff","mechanism","extra_resource","lower_old_tail",
                                   "has_mechanism_delta","gap_le_1_5_hp")]
        parts.append(f"| {r} | " + " | ".join(map(f,counts)) + " |")
    parts.extend(["",
        "| 房间 | 能成组的自然场死亡 / 场数 | 无法成组的自然场死亡 / 场数 | 两组自然 C/场 |",
        "| --- | ---: | ---: | ---: |",
    ])
    for r in ROOMS:
        profile = final["selection_bias"]
        row1 = profile.get(r+"/group",{})
        row2 = profile.get(r+"/no-group",{})
        parts.append(f"| {r} | {f(n(row1,'death'))} / {f(n(row1,'n'))} | {f(n(row2,'death'))} / {f(n(row2,'n'))} | "
                     f"{n(row1,'C')/max(1,n(row1,'n')):.2f} / {n(row2,'C')/max(1,n(row2,'n')):.2f} |")
    parts.extend(["",
        "能成组取决于战斗长度、是否出现可部署完整路线和完整 C 数量。按房间配额停止后，剩余原 12J 自然样本仍在原自然目录。"
        "同根比较的适用总体是实际 O96 可部署菜单中的四路完整根，例行自然样本与这些根的出现率保留独立口径。",
        "",
        "## 成本",
        "",
        f"正式主作业累计墙钟 {formal_wall:.1f} 秒，包含恢复、搜索、核验、落盘与可选的新来源生产。"
        f"除先导导入外，正式实产 {f(raw_groups-sum(c['groups_produced'] for c in pilot['cohorts'].values()))} 组，"
        f"以正式主作业墙钟计为 {max(0,raw_groups-sum(c['groups_produced'] for c in pilot['cohorts'].values()))/max(formal_wall,1):.2f} 组/秒。"
        f"正式分支处理量含配额外核验为 {f(all_branches)} 条。",
        "",
        f"只计正式 O96 投产波次的墙钟为 {total_wave_seconds:.1f} 秒，平均 {measured/max(total_wave_seconds,1):.2f} 组/秒。"
        f"完整波次速率中位数 {median(wave_rates) if wave_rates else 0:.2f} 组/秒。"
        f"正式作业累计 {formal_cpu:.1f} CPU 秒，Job 峰值提交内存 {formal_peak/1024:.2f} GiB。"
        f"同期采样最低可用物理内存 {min_free:.2f} GiB，整机 GPU 利用率采样峰值 {gpu_peak:.0f}%。",
        "",
        "| 计时区段 | 累计工作器秒 |",
        "| --- | ---: |",
    ])
    for caption, key, unit in (
        ("入口与归档读取","entry_materialize_ns",1e9),
        ("12J 入口的物理恢复","legacy_restore_restore_us",1e6),
        ("12J 原菜单重建全程","legacy_restore_wall_ns",1e9),
        ("新自然战斗全程","natural_wall_ns",1e9),
        ("原生快照复制","branch_copy_ns",1e9),
        ("分支 O96 搜索生成","branch_search_ns",1e9),
        ("分支续战全程","branch_wall_ns",1e9),
        ("独立核验","independent_audit_ns",1e9),
        ("原子写盘","production_worker_write_ns",1e9)):
        parts.append(f"| {caption} | {n(w,key)/unit:.2f} |")
    parts.extend(["",
        f"新来源供给 {f(source_worlds)} 个世界，供给波次用时 {source_wall:.1f} 秒，含完整自然轨迹的独立重放。"
        f"最终档案校对了 {f(final['raw_C_checks'])} 个分支后续或新自然 C 的原始公开域。"
        f"重建核对了 {f(final['rebuilt_branch_proof_hashes'])} 条完整分支的动作与 C 流哈希，"
        f"并用 TEMP-1 编码器抽验了 {f(final['temporal_v1_samples'])} 个正式候选起点 C。",
        "",
        "## 建议采样与剩余事项",
        "",
        "保留 Elite/Boss 等权，先按来源世界限额或均匀采样，再按组抽取四个候选。点态 MC 混合自然、分支起点及分支后续 C 时，按来源与类型记账。自然起点已在自然表中，配对取数只引用它，避免再次增加同一样本的权重。旧训练世界保持训练身份，新来源散列留出的世界及所有衍生分支一起隔离。需要检查两个房间的留出覆盖再安排后续能力选择。",
        "",
        f"留出组为精英 {n(final['cohorts'].get('Elite',{}),'holdout_groups')} 组、Boss {n(final['cohorts'].get('Boss',{}),'holdout_groups')} 组。"
        "正式语料的留出覆盖与房间配额分别统计。",
        "",
        "没有进行正式训练、模型选择或新独立确认。已核验分片保留完整物理动作与公开 C。实测最大成本是旧 O96 分支搜索及其逐菜单评分。",
        f"生产 Job 的归档活动进程为 {archive['active_workers_after_production']}。归档重新纳入 {archive['deadline_recovered_shards']} 个已落盘收据。",
        "",
        "[冻结正式合同](../experiments/m1-rep-12-temp-2a/first/formal-contract.json) · "
        "[先导指标](../experiments/m1-rep-12-temp-2a/first/pilot-metrics.json) · "
        "[正式指标](../experiments/m1-rep-12-temp-2a/first/formal-metrics.json) · "
        "[分片及配对索引](../experiments/m1-rep-12-temp-2a/first/shard-index.json.gz) · "
        "[原生核验索引](../experiments/m1-rep-12-temp-2a/first/native-proof-index.json.gz) · "
        "[资产指纹与工作器收据](../experiments/m1-rep-12-temp-2a/first/archive.json) · "
        "[复现与恢复](../experiments/m1-rep-12-temp-2a/README.md)",
        "",
    ])
    destination = REPO/"docs/m1-rep-12-temp-2a-results.md"
    temp = destination.with_suffix(".partial")
    temp.write_text("\n".join(parts), encoding="utf-8", newline="\n")
    temp.replace(destination)
    print(destination)


if __name__ == "__main__":
    report()
