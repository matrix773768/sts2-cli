"""Render reports from completed experimental ledgers and their declared scopes."""
from collections import Counter
from datetime import datetime
from statistics import fmean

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
                      f"第三阶段生产整段耗时 {seconds/60:.1f} 分钟，整段净速度 {verified/max(1,seconds):.2f} 条/秒。"
                      f"已登记 {len(prod.get('waves',[]))} 个波次，其中 {prod.get('pending_entrances',0):,} 个固定入口待处理。"
                      "只有匹配候选起点参与监督，沿途 C 原始证据保留在分片中。")
        failures={k:v for k,v in statuses.items() if k.startswith("unverified")}
        if failures or prod.get("fatal"):
            report.append("生产失败分类与未决项保留在核验账本，已接受标签使用真实结算。")
    if fit:
        report.extend(["",f"三个训练臂共享 {fit['roots']:,} 个分组状态和同一批次序，使用 {fit['device'].upper()} "
                       f"进行 FP32 学习。学习与诊断时长 {fit.get('elapsed',0)/60:.1f} 分钟。",
                       "",
                       "| 检查点 | 目标 | 开发 C RMSE | 开发 CC RMSE | 近分方向判对 | 候选改选对 anchor [95%] |",
                       "|---|---|---:|---:|---:|---:|"])
        labels=("J","B",branch.get("path","组合"))
        for model,seq in {"J-B 初始化":[dict(dose=0,development=fit["baseline"]["dev"])],**fit["arms"]}.items():
            for q in seq:
                if q["dose"] not in (0,4,8) and q is not seq[-1]:
                    continue
                for tag,v in zip(labels,q["development"],strict=True):
                    report.append(f"| {model}/{q['dose']} | {tag} | {v['absolute_rmse']:.3f} | {v['cc_rmse']:.3f} | "
                                  f"{v['near_agree']}/{v['near_count']} | {interval(v['held_gain'])} |")
    report.extend(["","## 单一网络 O96 独立原生实战",""])
    final_points=battle.get("final",{})
    report.extend(["| 模型 | 面板 | 样本 | 绝对净战损 HP/场 | 减损 [95%] | 胜率 | 救回/新增 | 耗药 | 动作带改选 |",
                   "|---|---|---:|---:|---:|---:|---:|---:|---:|"])
    for label,row in final_points.items():
        if isinstance(row,str):
            report.append(f"| {label} | 冻结 J-B | — | — | 0 | — | — | — | — |")
            continue
        for panel,info in row["panels"].items():
            rooms=("Hard","Elite","Boss") if panel=="Hard" else ("Natural","Ordinary")
            for group in rooms:
                entry=info["summary"].get(group)
                if entry is None:
                    continue
                k=entry["counts"]
                report.append(f"| {label}/{row['policy']['dose']} | {group} | {entry['n']} | {entry['loss']:.3f} | "
                              f"{interval(dict(mean=entry['gain'],ci95=entry['ci95']))} | {100*entry['win']:.2f}% | "
                              f"{k['rescue']}/{k['added']} | {entry['potions']:.3f} | {k['changed']} |")
    direct=battle.get("direct",{})
    for name,r in direct.items():
        x=r["panels"]["Hard"]["Hard"]
        report.extend(["",f"直接配对 {name} 在 Hard 的减损为 "
                       f"{interval(dict(mean=x['gain'],ci95=x['ci95']))} HP/场，剂量 {r['dose'][0]} 对 {r['dose'][1]}。"])
    if battle.get("blocked"):
        report.extend(["","有实战护栏触发或未决记录，受影响模型列在评测账本。"])
    if not final_points:
        report.extend(["","当前未取得完整单网络开发复核。"])
    report.extend(["","## 迁移判断",""])
    latest=final_points.get(f"{branch.get('path','')}-latest")
    if isinstance(latest,dict) and subgroup(latest,"Hard","Hard"):
        h=subgroup(latest,"Hard","Hard")
        nat=subgroup(latest,"Natural","Natural")
        net=interval(dict(mean=h["gain"],ci95=h["ci95"]))
        compare={k:v["panels"]["Hard"]["Hard"] for k,v in direct.items() if k.endswith("-latest")}
        wins=bool(compare) and all(v["ci95"][0]>0 for v in compare.values())
        report.extend([f"综合标签臂 latest 对原 J-B 的实际 Hard 减损为 **{net} HP/场**。"
                       "比较匹配的 J、B 标签臂需要读直接配对区间，而不是将高预算教师的收益转写为网络收益。",""])
        if wins and h["ci95"][0]>0 and nat:
            report.append("本轮有单网络收益证据。后续优先验证新增来源与标签规模，沿用开发护栏，并继续测量入口和逐 C 目标的差异。")
        else:
            report.append("现有完整比较尚未显示综合标签臂对两个匹配对照都取得可靠实战收益。"
                          "保留教师收益与独立标签，优先核对同根价值差、开发泛化及当前搜索能否兑现标签所含的续策收益。")
    else:
        report.append("此轮当前证据界定教师或标签行为，单网络迁移需以实际开发战斗佐证。")
    report.extend(["",f"报告时点 {t}，从启动约 {wall:.1f} 分钟，已完成收据的 Windows Job 活动工作器数为 "
                   f"{sum(q['active_after'] for q in jobs.values())}。",
                   "",
                   "[3A 诊断](m1-rep-15-portfolio-3a-results.md) · "
                   "[训练与评测索引](../experiments/m1-rep-15-portfolio-3-night/README.md) · "
                   "[封存收据](../experiments/m1-rep-15-portfolio-3-night/archive.json)"])
    return write("m1-rep-15-portfolio-3-night-results.md","\n".join(report))
