from report_search import *

def ci(row,scale=1,digits=2):
    if row["mean"] is None or None in row["ci95"]:return "无有效分母"
    a,b=row["ci95"];return f'{scale*row["mean"]:+.{digits}f} [{scale*a:+.{digits}f}, {scale*b:+.{digits}f}]'

def generate():
    seal=read(OUT/"final-seal.json");key=seal["challenger"];b=read(OUT/"final-battle-metrics.json")
    n=read(OUT/"final-battle-native.json");w=read(OUT/"final-runs-metrics.json");decision=read(OUT/"iteration-decision.json")
    compute=read(OUT/"compute-summary.json");q=compute["quiet"];root="../experiments/m1-rep-12b-night/"
    cohort=read(OUT/"final-battle-worlds.json")
    arms=sorted(set(seal["battle"]),key=seal["battle"].index)
    g1=read(OUT/"g1-experience-totals.json")["splits"]["train"]["counts"]
    final=w["pairs"][key+"-B"];single=b["pairs"][key+"-B"]["all"]
    cfg=seal["configs"][key]
    actor_name=Path(cfg["actor"]["path"]).stem
    old=read(OUT/"protocol.json")["frozen"]["old_value"]
    critic_name="REP-12A 旧大规模评价器" if cfg["value"]["sha256"]==old["sha256"] else Path(cfg["value"]["path"]).stem
    search_name="带前缀缓存的组合搜索" if "/rep12b-cached-v1/" in cfg["binary"]["path"] else "首代组合搜索执行器"
    lines=["# REP-12B 夜间研究　组合搜索、自主学习与独立确认","",
        f"铁甲战士 A10 第一幕。第一代共生产 **{g1['fights']:,} 场**搜索增强训练战斗。最终封存的挑战者为 **{key}**。相对 12A.1 开放搜索，独立同根单场结算 HP 差为 **{ci(single['hp'],digits=3)}**，完整第一幕通过率差为 **{ci(final['clear'],100)} 个百分点**。单场与整幕均按来源世界整簇配对重抽 3,000 次。",
        "",f"{key} 使用 {actor_name}、{critic_name} 和{search_name}，每次查询使用中预算公式。Actor 与评价器是否更新，及前缀缓存的贡献，分别由共同开发入口的模块消融衡量。",
        "","[组合 Actor、搜索工程与成本曲线](m1-rep-12b-results.md) · [第一代生产、学习与消融](m1-rep-12b1-results.md) · [正式模型与预算封存]("+root+"final-seal.json)","",
        "## 单场战斗独立确认","",
        f"登记 {cohort['registered']:,} 个全新自然世界，用冻结贪心策略恢复战斗入口。其中 {cohort['contributing']:,} 个世界贡献 {cohort['fights']:,} 场已决战斗；其余 {cohort['registered']-cohort['contributing']} 个世界缺少已决入口，未进入单场聚类统计。各臂从相同 HP、构筑和药水带真实推进。A 为 U5313，B 为 12A.1 默认开放搜索加旧大规模评价器，M 为首代中预算组合，{key} 为夜间预选策略。每条实际战斗轨迹都由独立原生程序从共同入口强制重放，共核验 {n['unique_tapes']:,} 条不同物理轨迹和 {n['native_actions']:,} 个物理动作。[逐世界纳入核对]({root}final-battle-worlds.json)","",
        "| 策略 | 胜 / 死 | 胜率 | 死亡率 | 净战损 | 结算 HP | 药水总数 | 转移/场 | 墙钟秒 | CPU 秒 |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for a in arms:
        t=b["arms"][a]["all"];c=t["count"];cl=b["clock"][a]
        lines.append(f"| {a} | {c['wins']:,} / {c['deaths']:,} | {t['win']:.2%} | {t['death']:.2%} | {t['loss']:.3f} | {t['hp']:.3f} | {c['potions']:,} | {t['steps']:.1f} | {cl['seconds']:,.1f} | {cl['job_cpu_s']:,.1f} |")
    lines+=["","| 同根比较 | 结算 HP 差与 95% 区间 | 胜率差，百分点 | 平均饮药差 | 救回 | 新增死亡 |","|---|---:|---:|---:|---:|---:|"]
    for k,p in b["pairs"].items():
        r=p["all"];lines.append(f"| {k} | {ci(r['hp'],digits=3)} | {ci(r['win'],100)} | {ci(r['potions'],digits=3)} | {r['rescues']} | {r['extra_deaths']} |")
    lines+=["","| 挑战者相对开放搜索 | 场数 | 结算 HP 差与 95% 区间 | 救回 / 新增死亡 |","|---|---:|---:|---:|"]
    for g,name in [("room/ordinary","普通"),("room/Elite","精英"),("room/Boss","Boss"),("empty","入场空药带"),("no_drink","双方均未饮药")]:
        if g not in b["pairs"][key+"-B"]:continue
        r=b["pairs"][key+"-B"][g];lines.append(f"| {name} | {r['hp']['n']:,} | {ci(r['hp'],digits=3)} | {r['rescues']} / {r['extra_deaths']} |")
    lines+=["","入场空药带是干预前子组，双方未饮药是结果相关子组。净战损允许战后治疗为负。[单场完整分层]("+root+"final-battle-metrics.json) · [全轨迹原生核验]("+root+"final-battle-native.json)","",
        "## 第一幕完整自然跑局","",
        f"每臂使用相同的 {w['arms']['A']['n']:,} 个全新世界，从开局起执行本臂策略，固定 B-XL@32000 和 REP-5 局外合同。世界内的战斗入口、选牌、遭遇路径和资源随真实历史演化。每个完整物理动作带都由冻结原生程序从种子重新执行，再核对实际战斗动作与每场结算。","",
        "| 策略 | 通过 / 世界 | 第一幕通过率 | Boss 到达率 | 到达后击破率 | 进 Boss HP | 精英击破/世界 | 累计净战损 | 饮药/世界 | 转移/世界 | 墙钟秒 | CPU 秒 |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k in seal["run"]:
        r=w["arms"][k];v=lambda m:r[m+"_estimate"]["mean"]
        cl=w["clock"][k];cpu=sum(p["job_cpu_s"] for p in cl["phases"])
        conditional="无观测" if v("conditional_boss") is None else format(v("conditional_boss"),".2%")
        entry="无观测" if v("entry_hp") is None else format(v("entry_hp"),".2f")
        lines.append(f"| {k} | {r['clear']:,} / {r['n']:,} | {v('clear'):.2%} | {v('reached'):.2%} | {conditional} | {entry} | {v('elites'):.3f} | {v('loss'):.2f} | {v('potions'):.3f} | {v('transitions'):,.1f} | {cl['seconds']:,.1f} | {cpu:,.1f} |")
    lines+=["","整幕墙钟与 CPU 秒都包含模拟、评分、独立动作带重放与分片写入。单场表按策略记录生成和评分，独立回放另记在计算账本。"]
    lines+=["","| 同世界比较 | 通过率差，百分点 | Boss 到达率差，百分点 | 条件击破率差，百分点 | 进 Boss HP 差 | 累计净战损差 | 平均饮药差 |","|---|---:|---:|---:|---:|---:|---:|"]
    for k,r in w["pairs"].items():
        lines.append("| "+" | ".join([k,*[ci(r[m],100 if m in ("clear","reached","conditional_boss") else 1) for m in ("clear","reached","conditional_boss","entry_hp","loss","potions")]])+" |")
    lines+=["","| 策略 | 全部跑局终止状态 | 战内饮药/世界 | 战外饮药/世界 | 全部丢弃药水/世界 |","|---|---|---:|---:|---:|"]
    for k in seal["run"]:
        arm=w["arms"][k];summary="，".join(f"{s} {n:,}" for s,n in arm["statuses"].items())
        lines.append(f"| {k} | {summary} | {arm['combat_potions_estimate']['mean']:.3f} | {arm['outside_potions_estimate']['mean']:.3f} | {arm['discarded_potions_estimate']['mean']:.3f} |")
    if any(arm["resolved_estimate"]["mean"]<1 for arm in w["arms"].values()):
        finished=read(OUT/"final-world-completion.json");sensitivity=finished["pairs"][key+"-B"]
        lower,upper=sensitivity["possible_difference"];common=sensitivity["complete_worlds"]
        lines+=["",f"部分世界在模拟器导航或步数边界停止。主表以全部共同世界为分母，记录实际观察到的通过。将每个未决结局分别取最好和最坏情形，{key} 相对 B 的通过率差可处于 [{100*lower:+.2f}, {100*upper:+.2f}] 个百分点，这是未决结局的界限。三臂都已决的 {common['n']:,} 个共同世界上，配对通过率差为 {ci(common,100)} 个百分点。这一子组取决于实际结果。[未决世界与敏感性核对]({root}final-world-completion.json)"]
    lines+=["","Boss 入场 HP 和条件击破率分别以本策略实际进入 Boss 的世界为分母，每次重抽重新计算各自分母。累计净战损为已决战斗入场与结算 HP 差之和。各臂药水消耗、丢弃和精英击破差单列。[整幕指标与全部配对区间]("+root+"final-runs-metrics.json)","",
        "## 第二阶段决策与保留策略",""]
    z=read(OUT/"modules-metrics.json");cache=z["pairs"]["K-M"]["all"];rk=z["arms"]["K"]["all"];rm=z["arms"]["M"]["all"]
    lines+=[f"在同一根、同一物理动作前缀上缓存确定性转移，保持预先给定的原生转移预算和独立的逻辑展开上限。开发集 K 相对 M 的结算 HP 差为 {ci(cache['hp'],digits=3)}。每百次实际转移的不同 C 由 {rm['c_per_100']:.2f} 变为 {rk['c_per_100']:.2f}，可部署完整路线由 {rm['deployable_per_100']:.2f} 变为 {rk['deployable_per_100']:.2f}。缓存命中 {rk['count']['cache_hits']:,} 次。[缓存、模块与实际成本]("+root+"modules-metrics.json)",""]
    frozen=read(OUT/"policies/K.json");learned=read(OUT/"policies/K1.json")
    changed="、".join(label for field,label in (("actor","Actor"),("value","评价器")) if frozen[field]!=learned[field])
    if changed:
        diff=z["pairs"]["K1-K"]["all"]
        lines+=[f"在完全相同的缓存搜索上，只替换{changed}，K1 相对 K 的开发结算 HP 差为 {ci(diff['hp'],digits=3)}。独立面板中的 K1 与首代 M 同时涉及缓存和学习模块，学习贡献使用这组同搜索消融判断。",""]
    if (OUT/"generation-two-choice.json").exists():
        second=read(OUT/"generation-two-choice.json");lines.append(f"第一代明确改善后，另行冻结生产策略，完成一次第二代自然经验、Actor 和评价器更新。第二代相对其生产父代的共同开发 HP 差为 {ci(second['vs_parent']['hp'],digits=3)}，最后预选 {key}。[第二代策略选择]("+root+"generation-two-choice.json)")
    else:
        lines.append(f"本轮完成了前缀缓存与模块消融，第二批独立生产及第二轮权重更新未完成。第一次选择时剩余 {decision['remaining_seconds']/60:.0f} 分钟，按安静模式下实测吞吐估计，单场与整幕确认连同归档需预留 {decision['measured_budget']['reserve_seconds']/60:.0f} 分钟。第一代对同搜索实现的明确学习增益判定为{'通过' if decision['clear_learning_gain'] else '未通过'}。[迭代决策账本]("+root+"iteration-decision.json)")
    if (OUT/"fixed-data-choice.json").exists():
        ext=read(OUT/"fixed-data-choice.json")
        lines+=["",f"在同一批 65,536 场训练战斗上，{ext['family']} 恢复第 4,096 步的优化器和抽样器，继续到第 8,192 步。复核自然误差和候选排序后，原预选策略为 {ext['original']}，复核后的预选策略为 {ext['selected_after']}。[延长训练账本]({root}fixed-data-choice.json)"]
    elif "estimated_extension_seconds" in decision:
        lines+=["",f"额外 4,096 次同数据优化及开发核验的估计成本为 {decision['estimated_extension_seconds']/60:.0f} 分钟。封存的延长训练规则同时检查误差趋势、实际能力和 4,096 个共同整幕世界的剩余预算。[同数据里程碑规则]({root}fixed-data-extension-contract.json)"]
    if (LOG/"witness-optional-iteration.json").exists():
        err=read(LOG/"witness-optional-iteration.json")
        lines+=["",f"可选阶段 {err['action']} 中断，保留此前已验收的 {err['retained']} 进入独立确认。中断原因及子任务收据已纳入失败和计算账本。"]
    if final["clear"]["ci95"][0]>0 and single["hp"]["ci95"][0]>0:
        recommendation=f"将 {key} 保留为本域确认基线，保留 B 作成本对照"
    elif final["clear"]["ci95"][0]>0:
        recommendation=f"保留 B 为共同正式对照，保留 {key} 为已有独立整幕通过率收益的挑战者"
    elif single["hp"]["ci95"][0]>0:
        recommendation=f"保留 B 为完整第一幕正式搜索基线，保留 {key} 为已有独立单场 HP 收益的挑战者"
    else:
        recommendation=f"保留 12A.1 开放搜索＋旧大规模评价器为正式搜索基线，保留 {key} 为研究挑战者"
    cost_ratio=w["arms"][key]["transitions_estimate"]["mean"]/w["arms"]["B"]["transitions_estimate"]["mean"]
    cpu_per_world={a:sum(p["job_cpu_s"] for p in w["clock"][a]["phases"])/w["raw_completed"][a] for a in (key,"B")}
    cpu_ratio=cpu_per_world[key]/cpu_per_world["B"]
    resource_delta=final["potions"]["mean"]
    traffic=b["arms"][key]["all"]["count"]
    selected_value=read(OUT/"g1-initial-value-selection.json");critic=selected_value["selected"]
    ranking=selected_value["models"][critic]["ranking"]
    lines+=["",f"建议{recommendation}。U5313 继续作为低计算贪心基准。单场价值只覆盖本场结算，长期资源取舍需结合上表的完整自然跑局。","",
        f"按完整跑局计，挑战者平均模拟转移为 B 的 {cost_ratio:.2f} 倍，每个已提交世界的实测 CPU 秒为 B 的 {cpu_ratio:.2f} 倍，每世界饮药差为 {resource_delta:+.3f} 瓶。两臂共用局外决策合同，差值包含战斗结果改变后续资源和路径的影响。","",
        "## 仍然存在的瓶颈","",
        f"独立单场面板中，{key} 有 {traffic['zero_turn']:,}/{traffic['turns']:,} 个实际回合未产生完整候选。记录到 {traffic['chance']:,} 次未知随机事件停止和 {traffic['budget']:,} 个预算前沿；两项按分支累计，同一回合可多次发生。{traffic['no_ref']:,}/{traffic['queries']:,} 次查询缺少可评分的参考终点。","",
        f"第一代预选评价器 {critic} 在有实际后续结算差的开发候选对上，排序方向命中率为 {ranking['rank_correct']:.2%}；每个菜单选择的方案平均比该菜单最高实测结算低 {ranking['regret']:.3f} HP。该诊断每条路线使用一次冻结续策结算，无法单独分出随机续策波动和价值误差。","",
        "## 预算、安静运行与复现","",
        "研究基点为 `research/m1-rep-9d2a@0b9ead6`。用户将总墙钟从 480 分钟调整为 600 分钟。起算为北京时间 12 月 3 日 23:21，重型任务门限为 12 月 4 日 08:36，硬截止为 09:21。收到低占用要求后关闭原任务树，从已提交分片恢复。后续计算任务树共用整机 8% CPU 硬上限，仅使用两个能效核心，以空闲优先级运行。Python 工作器显式请求 EcoQoS。GPU 优化批次限速，随温度、功耗和传感器可用性继续降低速率。",""]
    if q["gpu_power_w"]:
        p=q["gpu_power_w"];t=q["gpu_temp_c"];lines.append(f"安静阶段有 {q['samples']:,} 次资源采样，其中 {p['n']:,} 次取得 GPU 功耗。中位数 {p['median']:.1f} W，95 分位 {p['p95']:.1f} W，最高 {p['max']:.1f} W。GPU 温度中位数 {t['median']:.0f} ℃，最高 {t['max']:.0f} ℃。这些值属于整块显卡，未测风扇转速或声压。")
    if (OUT/"quiet-controller-v1-recovery.json").exists():
        cpu=q.get("recovered_job_cpu_pct")
        msg=f"Windows 共享冲突曾中断资源快照写入，两次有效采样间最大间隔 {q['max_sensor_gap_s']/60:.1f} 分钟。监督器排空旧任务树，从已提交的经验与优化器状态恢复。恢复后另有独立宿主监视分派心跳并约束整个任务树的寿命。"
        if cpu:msg+=f"恢复后整棵任务树的实测 CPU 占整机容量中位数为 {cpu['median']:.2f}%，95 分位为 {cpu['p95']:.2f}%。"
        lines+=["",msg+"[恢复见证]("+root+"quiet-controller-v1-recovery.json)"]
    shutdown=OUT/"shutdown-proof.json"
    if shutdown.exists():
        stop=read(shutdown);ended=stop["host_final"]["epoch"]
        elapsed=(ended-compute["start"])/60
        finished=datetime.fromtimestamp(ended).isoformat(sep=" ",timespec="seconds")
        lines+=["",f"独立宿主于北京时间 {finished} 排空任务树，距研究起点 {elapsed:.1f} 分钟。逐一复查两个监督器记录的工作器根进程，存活数为零。[最终停机核验]({root}{shutdown.name})"]
    if seal.get("public_runtime",{}).get("enabled"):
        filename=seal["public_runtime"]["route_gate"];gate=read(OUT/filename)
        num=gate.get("paired_full_run_comparisons",gate.get("counts",{}).get("worlds",0))
        lines+=["",f"正式确认在所有有评价器的臂上复用公开特征行，保持网络输入顺序、批形状和所有权重。该实现通过 {num} 次完整开发跑局逐动作、候选和评分核对。正式预算仍按原生模拟转移计。[低开销推理核验]("+root+filename+")"]
    gate=seal.get("challenger_native_gate")
    if gate:
        physical=read(OUT/gate["physical"])["counts"];priv=gate.get("privacy") or gate["shared_combo_privacy"]
        hidden=read(OUT/priv)["counts"]
        lines+=["",f"正式挑战者的封存材料包含 {physical['unique_replays']:,} 条不同候选末端的原生重放，以及 {hidden['rng']:,} 个入口的隐藏状态扰动。执行比较核对物理前缀、真实 C 或终局；扰动比较核对公开菜单和选择。[候选原生重放]({root}{gate['physical']}) · [信息公平性验证]({root}{priv})"]
    hold=OUT/"g1-holdout.json"
    if hold.exists():
        h=read(hold);lines+=["",f"补充的 P 续策独立标量确认含 {h['source_worlds']} 个世界、{h['fights']:,} 场、{h['C']:,} 个实际 C。第一代预选价值网相对冻结旧网的 MAE 差为 {ci(h['paired_abs_error'],digits=3)} HP。[独立价值账本]("+root+hold.name+") · [独立世界原生重放]("+root+"g1-hold-physical.json)"]
    lines+=["","工作器以 Windows Job Object 管理整棵子进程树，启用独立绝对时钟守卫，分片以收据提交，权重连同优化器和抽样器原子保存。并行作业的耗时有重叠。首阶段性能测量发生在低负载切换之前，跨设置的秒数受资源分配和并行作业影响。","",
        "[模型、原生构建及冻结资产]("+root+"model-index.json) · [完整经验与日志文件索引]("+root+"asset-index.json.gz) · [计算及资源账本]("+root+"compute-ledger.json.gz) · [故障与恢复]("+root+"failures.json) · [时限修订]("+root+"budget-amendment.json)","",
        f"资产索引中的路径相对于本地 `sts2-assets`。复核冻结源码时，字节级快照保留原始行尾和 SHA-256，可在独立检出目录重建。[冻结源码原始字节]({root}sealed-source-bytes.json.gz)"]
    (REPO/"docs/m1-rep-12b-night-results.md").write_text("\n".join(lines)+"\n",encoding="utf8")

if __name__=="__main__":generate()
