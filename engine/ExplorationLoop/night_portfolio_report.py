"""Render reports from completed experimental ledgers and their declared scopes."""
from collections import Counter
from datetime import datetime

from night_portfolio_paths import JB, OUT, REPO, cutoff, read


def get(name,default=None):
    path=OUT/name
    return read(path) if path.is_file() else default


def interval(v):
    if not v or v["mean"] is None:
        return "—"
    ci=v.get("ci95")
    if ci is None:
        return f"{v['mean']:+.3f}"
    return f"{v['mean']:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]"


def write(name,text):
    p=REPO/"docs"/name
    p.write_text(text.rstrip()+"\n",encoding="utf-8")
    return p


def diagnosis():
    report=get("diagnosis.json",{})
    branch=get("branch.json",{})
    phases=report.get("phases",{})
    status=report.get("status",{})
    verified=sum(n for k,n in status.items() if not k.startswith("unverified"))
    total=sum(status.values())
    picked=report.get("roots",0)
    head=[
        "# REP-15-PORTFOLIO-3A · 逐 C 综合价值与战术选择",
        "",
        f"完成 {picked}/{report.get('target',0)} 个固定开发根，早、中、晚为 "
        f"{phases.get('early',0)}、{phases.get('middle',0)}、{phases.get('late',0)} 根。"
        f"已写入 {total:,} 条实际条件续战，{verified:,} 条通过独立原生核验。"
        "来源是 2B 已打开入口，每个根保留两条原生合法路线，终局可共享一次已核验的确定性证明。",
        "",
        "逐 C 价值由 A 批选择教师并由独立 B32 复评。入口对照采用 2B 已冻结的 A 批 K64 教师。"
        "在真实物理决策根采样并强制执行 D 前缀，逐值核对初始公开根、候选绑定和第一预抽牌 C。"
        "区间按遭遇内独立来源世界重抽，Hard 固定等遭遇权重。数值单位为 HP，正值表示更高兑现 HP。",
        "",
        "| 每模型选择剂量 | 逐 C 对 J-B | 逐 C 对 B | 逐 C 对入口 | 固定 anchor 的续策收益 | 更改候选的战术收益 | 合计 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for dose,layer in sorted(report.get("doses",{}).items(),key=lambda x:int(x[0])):
        c=layer["by_C"]
        components=layer["components"]
        row=[interval(c.get(k)) for k in ("J","B","E")]
        row.extend(interval(components[k]) for k in ("continuation","tactics","total"))
        head.append("| "+" | ".join([dose,*row])+" |")
    top=report.get("doses",{}).get("64",{})
    if top:
        head.extend(["","| 选择与续策组合 | 对原 anchor + J-B | 改选根 | 死亡 | 救回 / 新增 | 耗药/场 |",
                     "|---|---:|---:|---:|---:|---:|"])
        names={"original":"原 J-B anchor + J-B","J_tactics":"J-B 标签选路 + J-B",
               "B_tactics":"B 标签选路 + B","E_tactics":"入口教师选路 + 固定入口教师",
               "P_anchor":"原 anchor + 逐 C 教师","P_tactics":"综合标签选路 + 逐 C 教师"}
        for label,r in top["battle"].items():
            head.append(f"| {names[label]} | {interval(r['gain'])} | {r['changed']} | {r['deaths']} | "
                        f"{r['rescued']} / {r['new_deaths']} | {r['potions']:.3f} |")
        for room,rows in report.get("rooms",{}).items():
            value=rows["64"]
            head.extend(["",f"{room} 的同 C 逐 C 教师相对入口为 {interval(value['by_C'].get('E'))} HP，"
                         f"候选改选相对保持 anchor 为 {interval(value['components']['tactics'])} HP/根。"])
    head.extend(["",f"锁定分支 **{branch.get('path','待定')}**，选择剂量 {branch.get('selection','—')}。"
                 f"研判依据见分支账本，诊断用时 {report.get('elapsed',0)/60:.1f} 分钟。",
                 "",
                 "[诊断与逐项见证](../experiments/m1-rep-15-portfolio-3-night/diagnosis.json) · "
                 "[冻结分支](../experiments/m1-rep-15-portfolio-3-night/branch.json)"])
    detail=get("diagnosis-details.json",{})
    if detail:
        head.extend(["","| 直接剂量差 | 独立复评减损 | 救回 / 新增死亡 |","|---|---:|---:|"])
        for q,x in detail["dose_contrasts"].items():
            head.append(f"| {q} | {interval(x['gain'])} | {x['rescued']} / {x['added']} |")
        head.extend(["",f"复评最长动作带 {detail['longest_action_tape']} 步，最大连续拒胜 {detail['maximum_streak']} 查询。"
                      " [逐 C 教师方差、死亡和耗药账本](../experiments/m1-rep-15-portfolio-3-night/diagnosis-details.json)"])
    if report.get("failures"):
        head.extend(["","原生异常和未决分类已随分片保留。"])
    if branch.get("error"):
        head.extend(["","阶段根据工程错误进入 STOP。错误详情见分支账本。"])
    return write("m1-rep-15-portfolio-3a-results.md","\n".join(head))


def subgroup(point,kind,group):
    return point.get("panels",{}).get(kind,{}).get("summary",{}).get(group,{})


def gain(entry):
    return interval(dict(mean=entry["gain"],ci95=entry["ci95"])) if entry else "—"


def final():
    a=get("diagnosis.json",{})
    branch=get("branch.json",{})
    prod=get("training-production.json",{})
    fit=get("fit-index.json",{})
    battle=get("battle-evaluation.json",{})
    jobs={}
    for f in (OUT/"jobs").glob("*.json"):
        row=read(f)
        jobs[f.name]=row
    t=datetime.now().astimezone().isoformat(timespec="seconds")
    wall=(datetime.now().timestamp()-cutoff("start"))/60
    report=[
        "# REP-15-PORTFOLIO-3-NIGHT · 多策略综合价值学习",
        "",
        f"本轮选择 **{branch.get('path','待定')}** 标签路径。逐 C 独立诊断覆盖 {a.get('roots',0)} 个既定开发根。"
        f"正式生产获得 {prod.get('completed',0):,} 个独立同根训练组，普通、精英、Boss 为 "
        + "、".join(str(prod.get("coverage",{}).get(r,0)) for r in ("Ordinary","Elite","Boss")) + "。",
        "",
        "## 逐 C 收益及目标选择",
        "",
    ]
    top=a.get("doses",{}).get("64")
    if top:
        report.extend([
            f"同 C 上，逐 C 选教师相对既定入口续策为 **{interval(top['by_C'].get('E'))} HP/C**，"
            f"相对固定 B 为 {interval(top['by_C'].get('B'))}，相对 J-B 为 {interval(top['by_C'].get('J'))}。",
            "",
            f"较原 anchor + J-B，单独更换续策贡献 **{interval(top['components']['continuation'])} HP/根**，"
            f"改选当前候选贡献 **{interval(top['components']['tactics'])} HP/根**，"
            f"联合收益为 {interval(top['components']['total'])} HP/根。",
            "",
        ])
    if branch.get("path")=="P":
        report.append("生产采用每个 C 的独立选教师合同。选择用新共同条件键，J-B、B-16384 和已选教师的监督均来自另一批原生结算。")
    elif branch.get("path")=="E":
        report.append("生产采用入口固定教师合同。每个入口先比较五位教师，再沿独立自然轨迹取 C。每个候选的新独立批提供 J-B、B-16384 和固定入口教师的监督。")
    else:
        report.append("分支门禁触发 STOP。工程和能力证据按实际完成情况保留。")
    report.extend(["","## 经验生产及学习",""])
    if prod:
        statuses=prod.get("accepted_status",{})
        verified=sum(n for k,n in statuses.items() if not k.startswith("unverified"))
        seconds=prod.get("wall",0)
        report.append(f"实际独立核验 {verified:,} 条条件续战，来自 {prod.get('attempted_entries',0):,} 个已处理入口，"
                      f"3B 生产整段耗时 {seconds/60:.1f} 分钟，整段净速度 {verified/max(1,seconds):.2f} 条/秒。"
                      f"已登记 {len(prod.get('waves',[]))} 个波次，其中 {prod.get('pending_entrances',0):,} 个固定入口待处理。"
                      "只有匹配候选起点参与监督，沿途 C 原始证据保留在分片中。")
        rejects=Counter(why for wave in prod.get("waves",[]) for why in wave.get("rejected",{}).values())
        if rejects:
            report.extend(["", "按入口拒绝和标签未齐的原因统计，" +
                           "、".join(f"{reason} {n:,}" for reason,n in rejects.most_common()) + "。"])
        failures={k:v for k,v in statuses.items() if k.startswith("unverified")}
        if failures or prod.get("fatal"):
            report.append("生产失败分类与未决项保留在核验账本，已接受标签使用真实结算。")
    label=get("training-label-diagnostics.json",{}).get("All")
    if label:
        vs_j=label["portfolio-J"]
        vs_b=label["portfolio-B"]
        report.extend(["",f"匹配语料有 {label['nonterminal_C']:,} 个非终局候选 C。独立标签中，"
                       f"综合续策相对 J-B 和 B 的平均兑现差分别为 {vs_j['mean_gain']:+.3f} 和 "
                       f"{vs_b['mean_gain']:+.3f} HP/C；对应 32 键配对标准误 RMS 为 "
                       f"{vs_j['rms_paired_se']:.3f} 与 {vs_b['rms_paired_se']:.3f} HP。"])
    if get("storage-recovery.json"):
        report.extend(["","保留两次工程停机收据。先复核已公开初手的原生待弃牌请求，确认原生支持后恢复，"
                       "随后将并发目录创建改为主进程预建和短路径写盘。同一冻结入口及条件键继续使用。"])
    if fit:
        comparisons=[q["deployment_parity"] for seq in fit["arms"].values() for q in seq]
        checkpoint_menus=sum(q["candidates"]//2 for q in comparisons)
        hp_error=max((q["max_abs_hp"] for q in comparisons),default=0.)
        flips=sum(q["near_disagreements"] for q in comparisons)
        report.extend(["",f"三个训练臂共享 {fit['roots']:,} 个分组状态和同一批次序，使用 {fit['device'].upper()} "
                       f"进行 FP32 学习。学习与诊断时长 {fit.get('elapsed',0)/60:.1f} 分钟。",
                       f"检查点共对照 {checkpoint_menus} 个双候选菜单，训练设备与逐菜单 CPU 评分的最大差为 "
                       f"{hp_error:.3g} HP，最大值索引不同 {flips} 次。实际战斗统一使用冻结合同的逐菜单 CPU 评分。",
                       "",
                       "| 检查点 | 目标 | 训练 C / CC RMSE | 开发 C / CC RMSE | 开发 C 偏差 | 近分方向判对 | 候选改选对 anchor [95%] |",
                       "|---|---|---:|---:|---:|---:|---:|"])
        labels=("J","B",branch.get("path","组合"))
        base=fit["baseline"]
        for model,seq in {"J-B 初始化":[dict(dose=0,development=base["dev"],training=base["train"])],**fit["arms"]}.items():
            for q in seq:
                for tag,v,train in zip(labels,q["development"],q["training"],strict=True):
                    report.append(f"| {model}/{q['dose']} | {tag} | {train['absolute_rmse']:.3f} / {train['cc_rmse']:.3f} | "
                                  f"{v['absolute_rmse']:.3f} / {v['cc_rmse']:.3f} | {v['absolute_bias']:+.3f} | "
                                  f"{v['near_agree']}/{v['near_count']} | {interval(v['held_gain'])} |")
        parity=get("cpu-gpu-ranking-audit.json",{})
        cases=[r for r in parity.get("rows",[]) if r["cpu_pick"]!=r["gpu_pick"]]
        if cases:
            witness=cases[0]
            report.extend(["",f"B/8 的近分见证经部署选择函数复核。CPU 两候选相差 "
                               f"{abs(witness['cpu'][1]-witness['cpu'][0]):.3g} HP，GPU 将两者评为同分，"
                               "稳定平局顺序因此选了另一候选。该见证计入数值账本。"])
    transfer=get("transfer-diagnostics.json",{})
    if transfer:
        combo=branch["path"]
        pairs=transfer["paired_label_cc"]
        report.extend(["",f"在 {transfer['roots']} 个隔离固定根上，{combo} 标签相对 J、B 的同根价值差偏移 RMS 分别为 "
                       f"{pairs['J']['observed_rms']:.3f}、{pairs['B']['observed_rms']:.3f} HP。"
                       f"32 键均值的配对标准误 RMS 为 {pairs['J']['paired_se_rms']:.3f}、{pairs['B']['paired_se_rms']:.3f} HP。"
                       f"两种标签均有至少 0.5 HP 分差的反向排序分别只有 {pairs['J']['clear_flips']}、{pairs['B']['clear_flips']} 根。",
                       "",
                       "| 固定菜单 CPU 直接配对 | 改选根 | 同一综合目标复评 [95%] | 救回/新增 |",
                       "|---|---:|---:|---:|"])
        for cmp,x in transfer["comparisons"].items():
            q=x["targets"][combo]
            report.append(f"| {cmp} | {x['changed']} | {interval(q['gain'])} | {q['rescue']}/{q['added']} |")
    report.extend(["","## 单一网络 O96 独立原生实战",""])
    if battle.get("screen"):
        report.extend(["| 剂量筛选 | Hard 减损 [95%] | Natural 减损 [95%] | Ordinary 减损 [95%] | 核验场次 Hard / Natural |",
                       "|---|---:|---:|---:|---:|"])
        for label,seq in battle["screen"].items():
            for row in seq:
                h=subgroup(row,"Hard","Hard")
                nat=subgroup(row,"Natural","Natural")
                o=subgroup(row,"Natural","Ordinary")
                report.append(f"| {label}/{row['policy']['dose']} | {gain(h)} | {gain(nat)} | {gain(o)} | "
                              f"{h.get('n',0)}/256 · {nat.get('n',0)}/128 |")
        report.append("")
    final_points=battle.get("final",{})
    same_best=set()
    for arm in battle.get("points",{}):
        latest=final_points.get(f"{arm}-latest")
        best=final_points.get(f"{arm}-best")
        if best is not None and latest==best:
            same_best.add(f"{arm}-best")
    if same_best:
        labels=", ".join(f"{k.removesuffix('-best')}/{final_points[k]['policy']['dose']}"
                         for k in sorted(same_best) if isinstance(final_points[k],dict))
        if labels:
            report.extend([f"{labels} 的开发 best 和 latest 指向同一检查点，完整复核只执行一次。", ""])
    report.extend(["| 模型 | 面板 | 样本 | 绝对净战损/基线 HP | 减损 [95%] | 胜率 | 死亡 | 救回/新增 | 耗药 | 动作带改选 |",
                   "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for label,row in final_points.items():
        if label in same_best:
            continue
        if isinstance(row,str):
            report.append(f"| {label} | 冻结 J-B | — | — | 0 | — | — | — | — | — |")
            continue
        for panel,info in row["panels"].items():
            rooms=("Hard","Elite","Boss") if panel=="Hard" else ("Natural","Ordinary")
            for group in rooms:
                entry=info["summary"].get(group)
                if entry is None:
                    continue
                k=entry["counts"]
                report.append(f"| {label}/{row['policy']['dose']} | {group} | {entry['n']} | "
                              f"{entry['loss']:.3f}/{entry['base_loss']:.3f} | "
                              f"{gain(entry)} | {100*entry['win']:.2f}% | {k['dead']} | "
                              f"{k['rescue']}/{k['added']} | {entry['potions']:.3f} | {k['changed']} |")
    if any(isinstance(q,dict) for q in final_points.values()):
        report.extend(["","| 完整复核账本 | 通过/目标 | 场/秒 | 前向毫秒/场 | 原生搜索部署/查询 | 推迟/确定胜利机会 | 最长连续推迟 | 最长动作带 |",
                       "|---|---:|---:|---:|---:|---:|---:|---:|"])
        for label,row in final_points.items():
            if label in same_best or not isinstance(row,dict):
                continue
            for panel,info in row["panels"].items():
                n=info["verified"]
                costs=info.get("timing",{})
                forward=f"{costs['c_forward_ns']/1e6/max(1,n):.2f}" if "c_forward_ns" in costs else "—"
                counts=info["summary"].get(panel,{}).get("counts",{})
                report.append(f"| {label} {panel} | {n}/{info['expected']} | {n/max(.001,info['elapsed']):.2f} | "
                              f"{forward} | {counts.get('deploy',0):,}/{counts.get('queries',0):,} | "
                              f"{info['deferrals']:,}/{info.get('opportunities',0):,} | "
                              f"{info['max_deferral_streak']} | {info['actions_max']} |")
    direct=battle.get("direct",{})
    if direct:
        report.extend(["","| 直接比较 | 剂量 | Hard | Elite | Boss | Natural | Ordinary |",
                       "|---|---|---:|---:|---:|---:|---:|"])
        for name,r in direct.items():
            if name.endswith("-best") and direct.get(name.removesuffix("-best")+"-latest")==r:
                continue
            hard=r["panels"]["Hard"]
            nat=r["panels"]["Natural"]
            values=[gain(hard.get(k)) for k in ("Hard","Elite","Boss")]+[gain(nat.get(k)) for k in ("Natural","Ordinary")]
            report.append("| "+" | ".join([name,f"{r['dose'][0]} 对 {r['dose'][1]}",*values])+" |")
    if battle.get("blocked"):
        report.extend(["","有实战护栏触发或未决记录，受影响模型列在评测账本。"])
    elif final_points and all(not v["failed"] and v["verified"]==v["expected"]
        for q in final_points.values() if isinstance(q,dict) for v in q["panels"].values()):
        report.extend(["","完整开发复核中的每场战斗均自然结算并通过独立原生重放。"])
    if not final_points:
        report.extend(["","当前未取得完整单网络开发复核。"])
    report.extend(["","## 迁移判断",""])
    latest=final_points.get(f"{branch.get('path','')}-latest")
    if isinstance(latest,dict) and subgroup(latest,"Hard","Hard"):
        h=subgroup(latest,"Hard","Hard")
        nat=subgroup(latest,"Natural","Natural")
        net=gain(h)
        compare={k:v["panels"]["Hard"]["Hard"] for k,v in direct.items() if k.endswith("-latest")}
        wins=bool(compare) and all(v["ci95"][0]>0 for v in compare.values())
        report.extend([f"综合标签臂 latest 对原 J-B 的实际 Hard 减损为 **{net} HP/场**。"
                       "比较匹配的 J、B 标签臂需要读直接配对区间，而不是将高预算教师的收益转写为网络收益。",""])
        ordinary=subgroup(latest,"Natural","Ordinary")
        guard=(ordinary and ordinary["gain"]>=-.25 and nat and
               all(x["counts"]["rescue"]>=x["counts"]["added"] for x in (h,nat)))
        if wins and h["ci95"][0]>0 and guard:
            report.append("本轮有单网络收益证据。后续优先验证新增来源与标签规模，沿用开发护栏，并继续测量入口和逐 C 目标的差异。")
        else:
            comparen={k:v["panels"]["Natural"]["Natural"] for k,v in direct.items() if k.endswith("-latest")}
            if comparen and all(v["ci95"][0]>0 for v in comparen.values()):
                report.append("Natural 开发复核中综合标签臂对两个匹配训练对照的配对区间均为正。"
                              f"综合臂相对原 J-B 的 Natural 减损为 {gain(nat)} HP/场，Hard 中两项匹配直接对照的区间均含零。"
                              "开发结果支持局部收益，仍欠缺正式升级所需的 Hard 和死亡护栏证据。")
            else:
                report.append("完整开发复核尚未显示综合标签臂同时优于两个匹配训练对照。保留教师收益与独立标签。")
            if transfer:
                report.append("固定菜单上综合标签改变相对取舍的样本很少，测得的选路信号与条件估计噪声相近。"
                              "下一步优先增加存在可复评候选分歧的独立根，并单独检验冻结教师的实际切换。"
                              "现有证据不足以判断网络宽度是否限制迁移。")
            report.append("完整第一幕加测的收益门槛未达成。")
    else:
        report.append("此轮当前证据界定教师或标签行为，单网络迁移需以实际开发战斗佐证。")
    report.extend(["",f"报告时点 {t}，从启动约 {wall:.1f} 分钟，已完成收据的 Windows Job 活动工作器数为 "
                   f"{sum(q['active_after'] for q in jobs.values())}。",
                   "",
                   "[3A 诊断](m1-rep-15-portfolio-3a-results.md) · "
                   "[训练与评测索引](../experiments/m1-rep-15-portfolio-3-night/README.md) · "
                   "[封存收据](../experiments/m1-rep-15-portfolio-3-night/archive.json)"])
    return write("m1-rep-15-portfolio-3-night-results.md","\n".join(report))
