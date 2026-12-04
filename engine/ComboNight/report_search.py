"""Render the measured development cost curve and engineering acceptance into the REP-12B report."""
from identity import *

def interval(x):
    a,b=x["ci95"];return f'{x["mean"]:+.3f} [{a:+.3f}, {b:+.3f}]'

def report():
    results=read(OUT/"costs-metrics.json");curve=read(OUT/"actor0-curve.json");best=min(curve["rows"],key=lambda r:r["dev"]["loss"])
    d=best["dev"];a=curve["train"];root="../experiments/m1-rep-12b-night/"
    lines=["# REP-12B　组合 Actor 与回合内组合搜索","",
      "研究基点为 `research/m1-rep-9d2a@0b9ead6`。以下是开发入口上的工程与能力对照。最终单场确认和完整第一幕跑局见[夜间报告](m1-rep-12b-night-results.md)。","",
      "## 组合 Actor","",
      f"从冻结 U5313 的 REP-12A 自然轨迹恢复 {curve['worlds'][0]:,} 个训练世界、{a['fights']:,} 场已决战斗和 {a['decisions']:,} 个物理决策。每个决策对其中 {a['instances']:,} 次累计可见牌实例曝光建立监督。共 {a['used']:,} 个使用正例、{a['target']:,} 个有效条件目标标签、{a['pairs']:,} 个联合使用顺序对。开发集另有 {curve['worlds'][1]:,} 个世界、{curve['dev']['fights']:,} 场与 {curve['dev']['decisions']:,} 个决策。","",
      "原生重放按真实牌实例和敌人实例绑定首个使用位置及目标。尚未公开的牌不进入输入。跨后续揭晓的实际使用属于监督标签。条件目标要求当时已知的敌人，顺序损失只取共同使用的实例对。输入包含公开牌实体、敌方实体和全局机制量，模型以浅层编码、目标点积及反对称顺序头给出三类分数。","",
      f"网络共 {curve['parameters']:,} 个参数。批量 {curve['batch']}，优化 {curve['rows'][-1]['step']:,} 次，选择开发总损失最低的第 {best['step']:,} 步。使用 BCE {d['use_bce']:.4f}，条件目标交叉熵 {d['target_ce']:.4f}，顺序 BCE {d['order_bce']:.4f}。三个掩码下准确率分别为 {d['use_acc']:.2%}、{d['target_acc']:.2%}、{d['order_acc']:.2%}，手牌使用集合完全命中率为 {d['hand_set_exact']:.2%}。训练优化阶段 {curve['train_seconds']:.1f} 秒，{curve['rows'][-1]['step']*curve['batch']/curve['train_seconds']:,.0f} 次决策呈现/秒。该训练发生在新增安静要求之前。[学习曲线]("+root+"actor0-curve.json)","",
      "## 组合生成和原生执行","",
      "Actor 对无序手牌子集打分，搜索为各牌分配目标，以高置信度成对分数构建近似偏序。原生执行器每步重新绑定牌和敌人，检查当前可执行动作，必要时解除最弱的冲突边。集合外的原生操作和待选操作也有执行入口。低评分牌、备选目标及逆序均有约束解除机会。","",
      "每次查询在看见候选价值之前，按使用、目标和顺序分数的不确定性确定转移预算。低、中、高分别为 8–20、16–44、32–88 次原生转移。严格重复的完整物理路线合并。相同公开投影下物理路线不同的候选分别保留。真正未知的抽牌或随机事件终止该次假设推进，保留合法前缀。需要揭晓时实际执行一次再规划。缺少可比较参考 C 时保留菜单与评分，执行参考动作或预先约定的高置信揭晓动作。","",
      "评分时保留全部候选的预测。若有尚可继续的 C 或存活终局，实际部署沿用历史合同，在这些候选中取最高分；全部为确定死亡时，仍在完整菜单中选择。相同最高分按菜单顺序处理。","",
      "## 共同开发入口上的成本与实战","",
      "256 个来源世界，1,914 场同根铁甲战士 A10 第一幕战斗。各搜索臂沿用旧大规模 C 评价器，胜负、结算 HP 和药水取自实际执行。每百次转移的 C 按回合内不同公开边界计数；可部署候选按可比较菜单上的不同完整路线计数。端到端秒为该臂面板执行墙钟。","",
      "| 策略 | 结算 HP | 净战损 | 死亡率 | 完整候选/回合 | C/百转移 | 可部署/百转移 | 转移/战斗 | 秒 |",
      "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    names={"A":"U5313","O":"12A 原搜索","B":"12A.1 开放","L":"组合低","M":"组合中","H":"组合高"}
    for k,n in names.items():
        r=results["arms"][k]["all"];rate=lambda v:"—" if v is None else f"{v:.2f}"
        lines.append(f"| {n} | {r['hp']:.3f} | {r['loss']:.3f} | {r['death']:.2%} | {r['candidates_per_turn']:.2f} | {rate(r['c_per_100'])} | {rate(r['deployable_per_100'])} | {r['steps']:.2f} | {results['clock'][k]['seconds']:.1f} |")
    lines+=["","| 同根比较 | 结算 HP 差与世界聚类 95% 区间 | 救回 | 新增死亡 |","|---|---:|---:|---:|"]
    for p in ["O-A","B-A","L-B","M-A","M-B","H-B"]:
        r=results["pairs"][p]["all"];lines.append(f"| {p} | {interval(r['hp'])} | {r['rescues']} | {r['extra_deaths']} |")
    lines+=["","| 策略 | 查询 | 随机停止次数 | 其中未知抽牌 | 实际揭晓动作 | 回退查询 | 预算前沿 | 实际改选 |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k in ["O","B","L","M","H"]:
        c=results["arms"][k]["all"]["count"];lines.append("| "+" | ".join([names[k],*[f'{c.get(v,0):,}' for v in ("queries","chance","unknown_draw","selected_reveal","fallback","budget","changed")]])+" |")
    lines+=["","中预算组合优于贪心，落后同评价器的 12A.1 开放搜索。高预算缩小了结算 HP 差，同时提高了计算量。各方法的实际转移和端到端时间不同，能力差包括搜索方法及计算量两种影响。[分层、成本与同根账本]("+root+"costs-metrics.json)","",
        "## 工程验收与生产选择",""]
    g=read(OUT/"gate-replay.json");p=read(OUT/"producer-gate-replay.json");lh=read(OUT/"budget-gate-replay.json");q=read(OUT/"privacy-P.json")["counts"]
    lines+=[f"中预算门限重放 {g['counts']['unique_replays']:,} 条不同完整路径，独立低高预算重放 {lh['counts']['unique_replays']:,} 条。带公开状态约束解除轮换的生产器 P 独立重放 {p['counts']['unique_replays']:,} 条。重放逐条核对原生动作序列及其公开边界或实际终局。{q['rng']} 个入口经过隐藏随机状态与搜索盐扰动，其中 {q['order']} 个入口有可交换的未公开抽牌顺序。公开模型输入、菜单及选择均一致。另有 8 个完整贪心世界核对局外策略、轨迹及结算。","",
        "P 达到预登记工程及严重退化门限后封存。研究生产继续使用 P，部署基线仍以独立确认结果为准。[生产策略身份及入选数据]("+root+"g1-producer.json) · [原生重放]("+root+"producer-gate-replay.json) · [信息公平性见证]("+root+"privacy-P.json)"]
    p=OUT/"teacher-actor-coverage-actor0-best.json"
    if p.exists():
        z=read(p);c=z["models"]["actor0-best"]["counts"];lines+=["",f"另在 {z['worlds']} 个开发世界抽取 {z['rows']:,} 个真实决策。预算裁剪前，生成菜单包含实际手牌使用集合的比例为 {c['set_hit']/c['rows']:.2%}，同时匹配已知目标和顺序约束的比例为 {c['set_target_order']/c['rows']:.2%}。这项指标衡量提案覆盖，实际部署覆盖见上表。[提案诊断]("+root+p.name+")"]
    if (OUT/"search-cost.svg").exists():lines+=["","![共同开发入口的模拟转移与结算 HP]("+root+"search-cost.svg)"]
    if (OUT/"legacy-parity.json").exists():
        parity=read(OUT/"legacy-parity.json")
        lines+=["",f"另以冻结 REP-12A 原始可执行文件复核 {parity['worlds']} 个开发世界的 {parity['counts']['fights']} 场战斗。原搜索分派的实际动作、部署方案和结算一致。[原搜索身份核对]("+root+"legacy-parity.json)"]
    (REPO/"docs/m1-rep-12b-results.md").write_text("\n".join(lines)+"\n",encoding="utf8")

if __name__=="__main__":report()
