from report_search import *

def report():
    root="../experiments/m1-rep-12b-night/"
    source=read(OUT/"g1-experience-totals.json")
    values=read(OUT/"g1-initial-value-selection.json");rank=read(OUT/"g1-rank-certificate.json")
    modules=read(OUT/"factorial-metrics.json");actor=read(OUT/"actor1-curve.json")
    lines=["# REP-12B.1　搜索增强自然经验与第一轮学习","",
        "第一代生产策略 P 使用冻结的首代组合 Actor、中预算组合搜索、旧大规模 C 评价器，以及依据公开状态轮换的约束解除提案。铁甲战士 A10 第一幕由该策略从自然世界入口实际推进。局外选牌使用 B-XL@32000，其余决策沿用 REP-5。生产及开发世界分别分配连续且互斥的种子区间。[生产身份]("+root+"g1-producer.json)","",
        "## 经验账本","",
        "| 分区 | 世界 | 已决战斗 | 实际 C | 动作标签 | 菜单 | 模拟转移 | 使用药水 |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k,row in source["splits"].items():
        c=row["counts"];lines.append("| "+" | ".join([k,*[f'{c[v]:,}' for v in ("worlds","fights","C","decisions","queries","transitions","potions")]])+" |")
    train=source["splits"]["train"]["counts"]
    statuses="、".join(f"{k.removeprefix('status/')} {n:,}" for k,n in train.items() if k.startswith("status/"))
    lines+=["",f"训练世界的原生终止状态为 {statuses}。每个世界仅贡献实际已结算战斗的 MC 标签。"]
    physical=OUT/"g1-train-physical.json"
    if physical.exists():
        proof=read(physical)["counts"];lines+=["",f"另从种子逐动作重放 {proof['worlds']:,} 个训练世界，独立核对 {proof['actions']:,} 个原生动作和 {proof['settlements']:,} 场结算。战内饮药 {proof['combat_drinks']:,} 次，战外饮药 {proof['outside_drinks']:,} 次。逐世界账本另列战内外丢弃。[独立生产重放与资源账本]("+root+physical.name+")"]
        unfinished=proof["combat_drinks"]-train["potions"]
        if unfinished:
            lines+=["",f"物理动作带比已决训练战斗表多记 {unfinished:,} 次战内饮药，来自尚未结算的战斗。该部分只进入资源账本。"]
    lines+=["",f"训练记录含 {train['negative_labels']:,} 个治疗后净战损为负的实际 C 标签。每个已提交分片包含完整物理动作、局外选牌、结算和永久资源变化、实例绑定标签、生成提案、约束解除、候选及评分。逐世界核对动作前缀与实际执行路线，按 SHA-256 校验三个配套文件。未执行候选保存在菜单账本，训练标签仅来自实际到达的边界。[经验索引]("+root+"g1-experience-index.json.gz) · [汇总]("+root+"g1-experience-totals.json)","",
        "## 标量净战损学习","",
        "主评价器沿用 REP-12A 旧网络结构，从头用剩余净战损 MC 和 MSE 训练。标签为实际 C 的 HP 减该场结算 HP，死亡时结算为零，治疗带来的负值保留。搜索按当前 HP 减预测剩余战损给候选排序。辅助实验共享实体编码，分别为 P 与历史 U5313 续策设置输出头，训练步按 3∶1 交替，部署时只读取 P 头。抽样为各续策内部对实际 C 均匀采样。","",
        "| 训练 | 新续策世界 | 自然战斗 | C | 优化步 | 新续策呈现数 | 历史呈现数 | 最佳开发步 | 最佳 RMSE | 优化秒 |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for tag in ["v1-small","v1-mid","v1-auxprefix","v1-main","v1-aux"]:
        path=OUT/(tag+"-curve.json")
        if not path.exists():continue
        z=read(path);b=min(z["rows"],key=lambda r:r["dev"]["rmse"])
        lines.append(f"| [{tag}]({root}{path.name}) | {z['train_worlds']:,} | {z['fights']:,} | {z['C']:,} | {z['rows'][-1]['step']:,} | {z['main_exposures']:,} | {z['old_exposures']:,} | {b['step']:,} | {b['dev']['rmse']:.3f} | {z['train_seconds']:,.0f} |")
    lines+=["",f"评价用 {values['natural_C']:,} 个 P 开发边界。备选价值检验另取 {rank['worlds']} 个开发世界、{rank['menus']} 个同根菜单及 {rank['alternatives']:,} 条不同终点路线，从真实前缀强制执行到候选 C，再让冻结 P 实际打至终局。这些分叉只用于开发诊断。按普通、精英和 Boss 平衡抽取，每个菜单最多五个不同公开终点。胜负和终局 HP 的随机性保留在实际续策结算中。","",
        "| 模型 | 自然 MAE | 自然 RMSE | 偏差 | 候选价值差 MAE | 非平局方向命中 | 首选相对最佳实测 HP 损失 |","|---|---:|---:|---:|---:|---:|---:|"]
    for name,r in values["models"].items():
        v=r["natural"]["all"];k=r["ranking"]
        lines.append(f"| {name} | {v['mae']:.3f} | {v['rmse']:.3f} | {v['bias']:+.3f} | {k['gap_mae']:.3f} | {k['rank_correct']:.2%} | {k['regret']:.3f} |")
    lines+=["","候选价值差误差和方向命中率先在每个菜单内按候选对计算，再对菜单等权平均。方向指标排除实测结算平局；预测平局计半分。"]
    contract=OUT/"quiet-training-contract.json"
    if contract.exists():lines+=["","两条正式挑战路线先在完全相同的 16,384 场新续策样本规模训练，再分别从各自开发最佳权重转入 65,536 场规模。两个阶段使用预登记的独立优化器里程碑。辅助路线继承两个续策头，各阶段曝光数在上表分别列出。[安静模式训练合同]("+root+contract.name+")"]
    parity=OUT/"value-training-rows-parity.json"
    if parity.exists() and read(parity)["enabled"]:
        proof=read(parity);old,new=proof["cpu_seconds"]
        lines+=["",f"全量训练复用重复的公开实体特征。在训练、开发各 384 场的交错测量中，特征表、每个 C 的输入、MC 标签和来源完全一致，编码 CPU 时间从 {old:.2f} 秒降至 {new:.2f} 秒。[训练输入一致性]({root}{parity.name})"]
    selected=values["selected"];pair=values["models"][selected]["change_vs_frozen"]
    lines+=["",f"开发选点为 **{selected}**。相对冻结旧网，绝对误差差为 {interval(pair['natural_mae'])}，候选价值差 MAE 差为 {interval(pair['gap_mae'])}，首选损失差为 {interval(pair['regret'])} HP。区间按来源世界重抽。[分层、排序及世界聚类区间]("+root+"g1-initial-value-selection.json)","",
        "旧网来自 U5313 续策的 262,144 场、862,588 个自然 C，部署第 20,736 步。新网使用 P 续策，训练规模、优化步数与数据分布都发生变化。两者在同一 P 开发集的差异衡量部署预测能力，单独归因于经验生产策略还需要同规模同训练合同的对照。[旧网规模与选点](m1-rep-12a-results.md)","",
        "## 执行方案监督学习与模块消融",""]
    b=min(actor["rows"],key=lambda r:r["dev"]["loss"]);d=b["dev"]
    presentations=actor["batch"]*actor["rows"][-1]["step"]
    lines+=[f"全量 Actor 数据装载 {actor['load_seconds']:.1f} 秒，优化与定期验证合计 {actor['train_seconds']:.1f} 秒。共呈现 {presentations:,} 个决策样本，优化阶段含验证的吞吐为 {presentations/actor['train_seconds']:,.0f} 个决策/秒。",""]
    lines+=[f"Actor1 从首代开发最佳权重开始，在 P 的自然执行前缀集训练，再扩至全量。全量阶段用 {actor['train']['fights']:,} 场、{actor['train']['decisions']:,} 个决策，优化 {actor['rows'][-1]['step']:,} 次。开发最佳为第 {b['step']:,} 步。使用、条件目标及先后准确率分别为 {d['use_acc']:.2%}、{d['target_acc']:.2%}、{d['order_acc']:.2%}，手牌集合完全命中率 {d['hand_set_exact']:.2%}。[Actor 前缀曲线]("+root+"actor-prefix-curve.json) · [全量曲线]("+root+"actor1-curve.json)","",
        "| 组合 | Actor | 评价器 | 结算 HP | 死亡率 | 可部署候选/百转移 | 转移/场 | 相对双冻结 HP 差与 95% 区间 |","|---|---|---|---:|---:|---:|---:|---:|"]
    for k,a,v in [("M","冻结","冻结"),("F10","更新","冻结"),("F01","冻结","更新"),("F11","更新","更新")]:
        r=modules["arms"][k]["all"];diff=interval(modules["pairs"][k+"-M"]["all"]["hp"]) if k!="M" else "参照"
        lines.append(f"| {k} | {a} | {v} | {r['hp']:.3f} | {r['death']:.2%} | {r['deployable_per_100']:.2f} | {r['steps']:.1f} | {diff} |")
    lines+=["","四臂复用相同 256 个世界的 1,914 个自然入口、相同原生组合执行器和中预算公式。M 复用首阶段面板，各臂的实际转移量随公开不确定性和轨迹而变。开发消融用来选预备挑战者，独立能力判断见[夜间报告](m1-rep-12b-night-results.md)。[模块消融原始统计]("+root+"factorial-metrics.json)"]
    cv=OUT/"g1-actor-actor-coverage-actor1-best.json"
    shared=OUT/"actor-common-development.json"
    if shared.exists():
        h=read(shared)["models"];lines+=["","在相同的 P 开发标签上，使用、条件目标和先后损失之和分别为 "+"、".join(f"{k} {r['loss']:.4f}" for k,r in h.items())+"。[同分布 Actor 各头误差]("+root+shared.name+")"]
    if cv.exists():
        z=read(cv);lines+=["",f"在相同的 {z['rows']:,} 个 P 开发决策上，预算前同时命中集合、已知目标且允许真实顺序的比例分别为 "+ "、".join(f"{k} {r['counts']['set_target_order']/z['rows']:.2%}" for k,r in z["models"].items())+"。[提案覆盖]("+root+cv.name+")"]
    for tag,label in [("v1-main","仅新续策评价器"),("v1-aux","双续策头评价器"),("actor1","更新后的组合 Actor")]:
        if (OUT/(tag+"-curve.svg")).exists():lines+=["",f"![{label}训练与开发曲线]({root}{tag}-curve.svg)"]
    (REPO/"docs/m1-rep-12b1-results.md").write_text("\n".join(lines)+"\n",encoding="utf8")

if __name__=="__main__":report()
