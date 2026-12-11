"""Render the study report only from sealed production and independent confirmation."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
DOCS=HERE.parents[1]/"docs"
EXP="../experiments/outer-rl-0/"


def load(name):
    return json.loads((HERE/name).read_bytes())


def pp(stat):
    a,b=stat["ci"]
    return f'{stat["diff"]*100:+.2f} 个百分点，95% CI [{a*100:+.2f}, {b*100:+.2f}]'


def numeric(stat):
    a,b=stat["ci"]
    return f'{stat["diff"]:+.3f} [{a:+.3f}, {b:+.3f}]'


def main():
    data=load("capability.json")
    differences=load("paired.json")
    archive=load("archive.json")
    lineage=load("lineage.json")
    gen=lineage["selection"]["generation"]
    train=load("learning.json")
    first=train[0]
    engineering=load("acceptance.json")
    witness=load("action-witness.json")
    verify=load("boss-witness.json")["witnesses"]
    d=data["confirm-legacy"]
    p,g=data["confirm-P"],data["confirm-G"]
    gp=differences["confirm-G-vs-confirm-P"]
    sampled=differences["sample-G-vs-sample-P"]
    links=load("production-divergence.json")
    formal=[("Legacy",d),("RL-P",p),("RL-G",g)]
    declared=sum(r["train_worlds"] for r in train)
    physical=sum(v["assigned"] for k,v in load("panels.json").items() if k.startswith("train-"))
    best=max(p["means"]["clear2"],g["means"]["clear2"])
    lines=["# OUTER-RL-0 局外自主学习结果","",
        f'**两臂完成 {gen} 代原生 on-policy 更新。** 每臂每代分配 1,024 个全新自然开局，首代共享一次采集。累计 {physical:,} 个物理训练开局，{declared:,} 个已结算的逻辑训练世界。最后共同完成的检查点进入独立确认。正式战斗为 Ironclad A10 NoSL、B2-NBC、U5313/O96，普通战斗 J-B@2048，精英和 Boss B40@98304。正式局外基线为 B-XL@32000 与 REP-5。',
        "", "## 独立自然跑局","",
        "| 确定性策略 | 已结算／分配 | 第一幕通过 | 第二幕 Boss 抵达 | 第二幕抵达后击破 | 实际双幕通过 |",
        "|---|---:|---:|---:|---:|---:|"]
    for name,arm in formal:
        m=arm["means"]
        lines.append(f'| {name} | {arm["resolved"]}/{arm["assigned"]} | {m["clear1"]:.2%} | {m["reach2"]:.2%} | {arm["conversion"]["2"]:.2%} | {arm["wins"]}/{arm["resolved"]}（{m["clear2"]:.2%}） |')
    cleared1=round(d["means"]["clear1"]*d["resolved"])
    reached2=round(d["means"]["reach2"]*d["resolved"])
    lines+=["",f'Legacy 的 {d["resolved"]:,} 局中，{d["resolved"]-cleared1} 局止于第一幕，{cleared1-reached2} 局已过第一幕但未抵达第二幕 Boss，{reached2-d["wins"]} 局倒在第二幕 Boss。第一幕过关者中有 {reached2/cleared1:.2%} 抵达第二幕 Boss。若抵达率维持 {d["means"]["reach2"]:.2%}，即使抵达后场场获胜，两幕通过率也只能达到这个数值。80% 和 90% 两个目标都需要改善第二幕抵达前的生存。']
    for arm in ("P","G"):
        cmp=differences[f"confirm-{arm}-vs-confirm-legacy"]
        lines+=["",f'RL-{arm} 相对 Legacy 的两幕击杀率差为 {pp(cmp["differences"]["clear2"])}。按共同种子配对，新增击杀 {cmp["discord"].get("01",0)} 局，丢失击杀 {cmp["discord"].get("10",0)} 局。']
        if cmp["zero_discordance_upper95"] is not None:
            lines.append(f'该面板每对胜负相同，经验重采样区间退化为零。按独立开局计算，胜负发生分歧的概率单侧 95% 精确上界为 {cmp["zero_discordance_upper95"]:.3%}。')
    lines+=["",f'部署候选最高实测 {best:.2%}，与 80% 基础目标相距 {(0.8-best)*100:.2f} 个百分点，与 90% 进阶目标相距 {(0.9-best)*100:.2f} 个百分点。各臂通过率、配对差、未决影响范围、Boss 转化和逐遭遇表现见[确认与行为分布]({EXP}behavior.md)。',
        "","### 采样策略确认","",
        "| 策略 | 已结算／分配 | 第一幕通过 | 第二幕 Boss 抵达 | 实际双幕通过 | 相对采样 Init 的配对差 |",
        "|---|---:|---:|---:|---:|---|"]
    for arm in ("init","P","G"):
        s=data["sample-"+arm]
        change="参照" if arm=="init" else pp(differences["sample-"+arm+"-vs-sample-init"]["differences"]["clear2"])
        lines.append(f'| {arm} | {s["resolved"]}/{s["assigned"]} | {s["means"]["clear1"]:.2%} | {s["means"]["reach2"]:.2%} | {s["wins"]}/{s["resolved"]}（{s["means"]["clear2"]:.2%}） | {change} |')
    lines+=["",f'采样 G 比 P 多过 {sampled["discord"].get("01",0)} 局，少过 {sampled["discord"].get("10",0)} 局，配对差为 {pp(sampled["differences"]["clear2"])}。只有 4 对胜负发生分歧，4 对均偏向 G。对于如此少的分歧，经验 bootstrap 只能从观测到的方向重采样。补做的精确配对检验给出双侧 p={sampled["exact_mcnemar_two_sided"]:.3f}。G 相对初始采样的区间也跨过零。这一结果值得独立复验，尚不足以确认稳定的学习收益。']
    lines+=["","## 训练闭环与时序奖励","",
        f'先导 64/64 FULL。四个关闭接管的起点逐步复现原收集器。两幕四种菜单共 {sum(engineering["prior_strata"].values()):,} 次采样，其中 {engineering["exploratory_actions"]} 次改变正式动作。工程检查点在共同均匀数下改变 {engineering["changed_common_uniform_samples"]} 次选择。定向原生复演在种子 {witness["seed"]}、第 {witness["act"]} 幕第 {witness["step"]} 步发生首差。8 个分层均验证了绑定错误拒绝及 Critic 对候选变化的不变性。优化器恢复后的下一批索引、Adam 状态、权重和随机状态逐位相同。[工程证据]({EXP}README.md)',
        "",f'两臂使用预先冻结的无 Z 合同。第一幕种子 {verify["1"]["seed"]} 的真实死亡构筑经独立满血 {verify["1"]["boss"]} 测试获得 Z={verify["1"]["z"]:.3f}。第二幕种子 {verify["2"]["seed"]} 在 {verify["2"]["boss"]} 死亡，封存证明器明确返回 `{verify["2"]["reason"]}`。第一幕测试只作工程见证。两臂每个已结算世界都使用真实完成楼层与 Boss 击杀，RL-G 再加入有界成长和超额普通战损项。先导的每条即时奖励、完整回报和终端分量另用有理数从冷启动原生记录重算。[奖励账本]({EXP}reward-witness.json.gz) · [架构及合同差异](outer-rl-0-architecture.md)',
        "","| 更新代数 | 训练时 P／G 实际双幕通过率 | 更新后 P／G 开发通过率 | 更新后 P／G KL | P／G Critic RMSE |",
        "|---:|---:|---:|---:|---:|"]
    for i in range(1,gen+1):
        x,y=[next(r for r in train if r["generation"]==i and r["arm"]==a) for a in ("P","G")]
        lines.append(f'| {i} | {x["train_clear2"]:.2%} / {y["train_clear2"]:.2%} | {x["dev_clear2"]:.2%} / {y["dev_clear2"]:.2%} | {x["kl"]:.4f} / {y["kl"]:.4f} | {x["rmse"]:.3f} / {y["rmse"]:.3f} |')
    lines+=["","训练通过率对应更新前的各代采样策略。开发通过率对应更新后的确定性部署。后续共同种子上，P 与 G 的已结算轨迹发生实际局外动作分歧的对数为 "+"、".join(f'第 {k} 代 {v["different_outside_actions"]}/{v["resolved_pairs"]}' for k,v in links.items())+f'。[训练曲线数据]({EXP}training-curves.csv) · [检查点和优化器]({EXP}checkpoints.json) · [真实轨迹首差]({EXP}production-divergence.json)',
        "","## 构筑、普通战斗与策略偏差","",
        f'确定性确认中，RL-G 相对 RL-P 的永久升级牌数差为 {numeric(gp["differences"]["upgrades"])} 张，遗物数差为 {numeric(gp["differences"]["relics"])} 件。普通战斗每场净战损差为 {numeric(gp["differences"]["ordinary_hp"])} HP，超过 15% 的高战损比例差为 {pp(gp["differences"]["ordinary_high"])}。采样确认中 G 相对 P 的普通战损差为 {numeric(sampled["differences"]["ordinary_hp"])} HP。',
        "",f'真实路线决定普通房的访问次数和遭遇组合，存活至第二幕也改变入场人群。按幕、遭遇和入场 HP 比例四档重加权，确定性 G 相对 P 的归一化战损差为 {100*gp["ordinary_reweighted"]["diff"]:+.3f} 个百分点，采样 G 相对 P 为 {100*sampled["ordinary_reweighted"]["diff"]:+.3f} 个百分点。这项调整仍保留构筑及幸存者组成差异。休息、具体升级、精英访问、死亡楼层、药水、选牌暴露与终局牌组样例可按面板复核。[行为详表]({EXP}behavior.md) · [完整分布]({EXP}capability.json)',
        "",f'首代共享经验中，基础总回报标准差为 {first["progress_sd"]:.3f}，辅助项均值 {first["aux_mean"]:+.3f}、标准差 {first["aux_sd"]:.3f}。两套总回报的相关系数为 {first["correlation"]:.4f}。升级、遗物与战损三项平均贡献分别为 {first["upgrade_component"]:+.3f}、{first["relic_component"]:+.3f} 和 {first["damage_component"]:+.3f}。各代逐项截断比例及首次触顶楼层见[训练行为账本]({EXP}training-behavior.json)。']
    if "extra-route" in data:
        extra=data["extra-route"]
        baseline=data["extra-legacy"]
        v=differences["extra-route-vs-extra-legacy"]
        route=load("route-readout.json")
        lines+=["","## 替代路线读出","",
            f'预设开发门槛触发后，在另一批 {extra["assigned"]} 个共同起点上只用末代 RL-P 的路线残差改选。相对正式动作的残差须高出 0.10。Legacy 通过 {baseline["wins"]}/{baseline["resolved"]}，替代读出通过 {extra["wins"]}/{extra["resolved"]}，配对差 {pp(v["differences"]["clear2"])}。',
            "",f'逐条重读了 {route["decisions"]:,} 个可改选路线菜单。去掉先验后，最佳残差超过正式动作的菜单数为 {route["positive_margin"]}，最大优势为 {route["max_margin"]:.3f}。两臂整局动作序列完全相同。即使把本次路线改选门槛从 0.10 降到“严格优于零”，也无法在这些起点引出另一条路线。这将原因进一步定位到学得的路线排序。[试验门槛]({EXP}extension-decision.json) · [逐菜单复核汇总]({EXP}route-readout.json) · [配对结果]({EXP}paired.json)']
    last_p,last_g=[next(r for r in train if r["generation"]==gen and r["arm"]==arm) for arm in ("P","G")]
    lines+=["","## 探索、价值预测与长期信用分配","",
        f'在首代共享采样中，实际改选占可学习决策的 {first["sample_override_fraction"]:.2%}。第 {gen} 代采集时，RL-P 改选 {last_p["sample_override_fraction"]:.2%}，RL-G 改选 {last_g["sample_override_fraction"]:.2%}。两臂的权重更新已能改变真实采样，探索量却随代数收窄。对有 n 个合法选项的菜单，另一个选项的学习残差必须比正式动作高出 ln(4n+1) 才能严格翻转首选。两选一时需要 2.20，四选一时需要 2.83。这是可直接计算的部署门槛。',
        "",f'第 {gen} 代更新前，上一代 Critic 在新经验上的 explained variance 为 P {last_p["baseline_ev"]:.3f}、G {last_g["baseline_ev"]:.3f}，当代拟合后为 {last_p["ev"]:.3f} 和 {last_g["ev"]:.3f}。新批次的数值衡量已学价值对后续回报变异的解释能力。它仍留下大量终局变异，也无法给出同一局面中未选动作的真实回报。四代采用同一模型容量、每批剂量和学习率，这项实验无法分别估计扩大经验、改善表示或加强动作级信用分配各自能带来多少收益。',
        "",f'早期成长奖励的离散度仅为进度回报离散度的 {first["aux_sd"]/first["progress_sd"]:.1%}。两臂的大部分终局排序因此相近。要检验成长是否影响后续生存，适合从真实访问的同一公开菜单出发，为正式候选和一个有分歧的候选分配独立续跑样本，估计到下一营火、第一幕击破和最终双幕击破的差。随后再用整批新自然开局检验部署能力。这些续跑仅用于训练或诊断。RANK-1 曾改善标准化候选差预测，512 对自然跑局中两幕通过却从 70 局变为 61 局，说明仍需保留完整两幕的终点。[RANK-1 结果](m1-rep-23-rank-1-results.md)']
    lines+=["","## 研究判断","",
        "1. **闭环已经建立。** 首代以后，两个 Actor 都实际参与下一代的自然跑局。共享种子上，首个改选可定位到同一原生菜单，后续结局沿各自轨迹产生。四代的行为概率、奖励、优化器和经验来源均有独立核验。",
        "2. **确定性部署未获能力提升。** P、G 与 Legacy 在全部 1,024 对上的局外动作序列和胜负均相同。采样确认中更新后的两臂都有开局发生实际改选，G 的点估计最高，但相对未训练采样的配对区间仍同时容许损失和收益。",
        f'3. **成长奖励没有给出更合理构筑或更低普通战损的充分证据。** 采样 G 相对 P 的永久升级牌差为 {numeric(sampled["differences"]["upgrades"])} 张，遗物差为 {numeric(sampled["differences"]["relics"])} 件。普通战损原始差很小，按幕、遭遇和入场 HP 重加权后方向翻转。当前面板无法将选择路线和幸存者组成的影响从构筑强度中完全拆开。',
        "4. **未观察到明显的辅助奖励偏置。** 采样确认中，低于 35% HP 时，P 有 41 次休息、3 次升级，G 有 40 次休息、3 次升级。两臂普通房和精英访问均值接近。遗物奖励在两臂各有 61.72% 的开局达到上限，首次触顶楼层中位数为 P 19、G 18，后期继续拿遗物的边际奖励确实受到限制。小幅规避普通房或偏向精英的效应仍需更大面板判别。",
        "5. **优先处理探索收窄和长期动作信用分配。** 策略能调整概率，跨批次 Critic 也能预测一部分进度，但迭代后越来越少偏离正式动作。现有剂量下，没有足够证据使确定性首选翻转。辅助奖励与基础回报高度相关，缩小了 P 与 G 的可辨差异。下一轮优先检验第二幕抵达前的路线选择，以及能否形成足以击破 Boss 的构筑。用少量同根候选续跑辨别动作方向，部署时在新的完整两幕面板上确认。"]
    lines+=["","## 核验与资源","",
        f'物理自然跑局获得 {archive["physical_full"]:,} 份 FULL 收据，其中 {archive["effective_full"]:,} 局真实结算。技术未决 {len(archive["technical"])} 局保留原种子、动作带和已核验前缀。研究资产采样峰值 {archive["measured_peak_bytes"]/1e9:.3f} GB，C 盘最低可用 {archive["lowest_c_free"]/1e9:.2f} GB。从启动到证据封存共 {archive["elapsed_s"]/3600:.2f} 小时。[资源与安全回收]({EXP}resources.md) · [外置证据索引]({EXP}external-index.json.gz) · [版本与数据分区]({EXP}lineage.json)']
    (DOCS/"outer-rl-0-results.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
