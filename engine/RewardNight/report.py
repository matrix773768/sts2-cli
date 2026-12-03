"""Render the study report from the reconciled receipts and exact model identities."""
from datetime import timezone,timedelta
from night_inputs import *

def fmt_hp(pair):
    return f'{pair["wins"]}/{pair["n"]}' if pair["n"] else "0/0"
def local(t):
    return datetime.fromtimestamp(t,timezone(timedelta(hours=8))).strftime("%m-%d %H:%M:%S")
def main():
    q=read(OUT/"compute.json"); seal=read(LOG/"sealed.json")
    initial=read(LOG/"initial.json"); first=read(LOG/"pilot.json"); rest=read(LOG/"restored.json")
    proof=read(LOG/"reward-proof.json"); accepted=read(LOG/"accepted.json")
    dev=zipped(LOG/"development-curve.json.gz");curve=zipped(LOG/"training-curve.json.gz")
    fin=q["final"];stages=q["stages"]; rc=seal["supervisor"]["exit"];start=deadline("start")
    end=seal["supervisor"]["stopped"]
    audit=read(OUT/"independent-evaluation.json")
    run=read(LOG/"makeup-lock.json")
    done=read(LOG/"makeup-complete.json")
    labels={"latest8213":"Latest 8213","9c1-best":"REP-9C.1 Best（第 10 遍）",
            "selected-full-best":f"REP-10A 完整跑局开发 Best（更新 {run['lock']['best_update']:,}）",
            "10a-latest":f"REP-10A Latest（更新 {seal['update']:,}）"}
    formal=audit["formal_victories"]
    md=["# REP-10A　修复 Boss 奖励、后期课程 PPO 与独立整局确认","",
        f"四个冻结模型各执行 13,312 局 A10 NoSL 自然开局。共 {audit['formal_model_runs']:,} 局，原生终局为 `Victory` 的有 {len(formal)} 局。","",
        "## 正式独立确认与追加复验","",
        "| 冻结模型 | 主确认通关 / 1,024 | 主确认平均层 | 追加通关 / 12,288 | 追加平均层 | 合计通关 / 13,312 | 合计平均层 |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for tag,label in labels.items():
        result=audit["models"][tag]
        md.append("| "+label+" | "+" | ".join(
            f"{result[key]['wins']} | {result[key]['mean_floor']:.4f}" for key in ("primary","replication","combined"))+" |")
    p0,p1=audit["worlds"]["primary"]
    r0,r1=audit["worlds"]["replication"]
    md.extend(["",f"主确认使用共同种子 {p0}–{p1}，追加复验使用 {r0}–{r1}，分 12 批执行。每个世界从原生零层自然 HP 起步，战内贪心、战外冻结 REP-5，全程无干预。平均推进层数按所有已分配开局的最后原生楼层计算，死亡、未处理菜单及截断局均保留在分母。合计按逐局层数加总后除以 13,312。四个模型的逐组整数层数总和、终局分类及正式胜局证据见[独立评测核对表](../experiments/m1-rep-10a/independent-evaluation.json)。","",
        "### 正式胜局复放",""])
    if formal:
        md.extend(["下列每一局均在独立原生进程中从同一种子复放，核对完整动作序列、Boss1–4 击破和无干预终局。","",
            "| 面板 | 模型 | 种子 | 合法动作数 | 物理动作指纹 |","|---|---|---:|---:|---|"])
        for win in formal:
            panel="主确认" if win["panel"]=="primary" else "追加复验"
            md.append(f"| {panel} | {labels[win['model']]} | {win['seed']} | {win['steps']} | `{win['actions_hash']}` |")
    else:
        md.append("两组逐局原生记录均为零胜，本次正式评测需复放的胜局为 0 场。")
    donor=audit["donor_first"]
    md.extend(["","### 训练供体首胜","",
        f"供体检查点为更新 {donor['update']:,}，使用预定温度 1.5 采样。种子 `{donor['seed']}` 在自然 A10 NoSL 开局上执行 {donor['steps']} 个合法动作，依次击破 Boss1–4 并取得原生 `Victory`，干预账本为空。独立复放的完整动作序列一致，指纹为 `{donor['actions_hash']}`。此局只计入供体首胜。[首胜复放包](../experiments/m1-rep-10a/first-clear.json.gz) · [胜局证据索引](../experiments/m1-rep-10a/verified-victories.json)","",
        "## 夜训与补跑时间","",
        f"沿用原分支及冻结提交 `{CFG['base'][:12]}`。以下为北京时间。原八小时窗口从 {local(start)} 至 {local(deadline('deadline'))}，计划训练截止 {local(deadline('train_stop'))}。启动验收于 {local(accepted['passed_at'])} 通过。训练监督器实际在 {local(end)} 退出，退出码 {rc}。共提交 {q['updates']:,} 次 PPO 更新、{q['frames']:,} 个有效决策。最后一次更新账本记录墙钟 {curve[-1]['wall']:,.1f} 秒，现有记录无法确定间隔成因。原窗口到期时独立评测及归档尚未完成。","",
        f"此次仅补跑冻结模型评测。{local(run['started'])} 锁定四个原生权重和两组预留世界，{local(done['finished'])} 完成执行。前后核验 Latest 训练检查点 SHA-256 一致。","",
        "## 主确认的自然战斗与 Boss 结果","",
        "另用 1,024 个独立自然供体产生 H0 战斗入口，四个模型复用相同入口。完整跑局 Best 依据固定开发面板的通关数、平均层数、过 Boss 数依次选定。","",
        "| 策略 | 完整通关 | 平均层 | 最远层 | 普通及精英胜场 | 普通及精英平均结算 HP | Boss1 | Boss2 | Boss3 | Boss4 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for name,row in fin.items():
        g=row["ordinary"]
        md.append(f"| {name} | {row['wins']}/{row['n']} | {row['floor']:.3f} | {row['max_floor']} | {fmt_hp(g)} | {g['hp']/max(1,g['n']):.2f} | "+" | ".join(fmt_hp(row["bosses"][str(i)]) for i in range(1,5))+" |")
    md+=["","Boss 列是自然 H0 入口的胜场和分母。0/0 表示供体未产生相应入口。整局到达和击破次数另列如下。","",
         "| 策略 | Boss1 击破/到达 | Boss2 | Boss3 | Boss4 | 完整跑局终局及未决数 |","|---|---:|---:|---:|---:|---|"]
    for name,row in fin.items():
        md.append("| "+name+" | "+" | ".join(f"{a}/{b}" for a,b in (row["run_bosses"][str(i)] for i in range(1,5)))+" | "+", ".join(f"{k} {v}" for k,v in row["status"].items())+" |")
    md+=["","按共同世界配对，以下为相对 9C.1 Best 的平均推进层数差和世界重采样 95% 区间。",""]
    for name in ("selected-full-best","10a-latest"):
        v,l,h=q["paired_floor_delta_ci"][name+" minus 9c1-best"];md.append(f"- {name} 为 {v:+.3f} 层，区间 [{l:+.3f}, {h:+.3f}]。")
    if (LOG/"interruption-1767/incident.json").is_file():
        ci=read(OUT/"recovery.json")
        md+=["",f"第 1,768 次更新在原生导出替换 capacity.json 时遇到 WinError 5。保留第 1,767 次完整检查点以及失败批次已经预约的曝光。用真实 Windows 文件占用复现并验证有限次数退避，在同一检查点恢复后重新采集。第一次监督器退出时触发的比较整体隔离，未读取其模型比较成绩用于研究决策。最终独立供体种子为 {ci['confirmation_donors'][0]}–{ci['confirmation_donors'][1]}，完整开局为 {ci['confirmation_full'][0]}–{ci['confirmation_full'][1]}。选点规则沿用启动合同。[恢复及新世界预约](../experiments/m1-rep-10a/recovery.json)"]
    if (OUT/"full-replication-results.json").exists():
        rep=read(OUT/"full-replication-results.json")
        md+=["","### 追加完整跑局复验","",f"按实测吞吐在训练期间另行预约 {rep['planned']:,} 个共同新世界。沿用主确认的四个候选、贪心战斗策略和冻结局外策略，依次执行预定批次，保留全部结局。[事前预约](../experiments/m1-rep-10a/full-replication.json) · [配对结果](../experiments/m1-rep-10a/full-replication-results.json)","",
            "| 策略 | 完整胜局 / 全部开局 | 平均层 | 最远层 | Boss4 击破 / 到达 |","|---|---:|---:|---:|---:|"]
        for k,v in rep["policies"].items():
            floor=f"{v['mean_floor']:.3f}" if v["n"] else "—"
            md.append(f"| {k} | {v['wins']} / {v['n']:,} | {floor} | {v['max_floor'] if v['n'] else '—'} | {v['boss_pass'][3]} / {v['boss_seen'][3]} |")
        md.extend(["","追加面板相对 REP-9C.1 Best 的同世界平均层数差，以及按世界重采样的 95% 区间。",""])
        for tag,(delta,lo,hi) in rep["paired_floor_vs_9c1"].items():
            md.append(f"- {labels[tag]} 为 {delta:+.3f} 层，区间 [{lo:+.3f}, {hi:+.3f}]。")
    md+=["","## 启动与奖励验收","",
         f"主初始化为 9C.1 `new-10`，权重 SHA-256 为 `{initial['weights']}`。迁移保留直接数值投影、14 路机制预测、价值网络及原 R3 架构。Adam 建立时状态数为 0，原分组学习率为 {initial['groups']}。前 8 次更新乘 0.25，第 9–16 次乘 0.5。其后使用原学习率。归一化尺度用基线初值，优势在新鲜批次内计算。","",
         f"原生与 CUDA 在 {initial['parity']['states']} 个菜单、{initial['parity']['actions']} 个候选上比较。logit、已选动作 log 概率、价值、机制输出最大绝对误差依次为 "+", ".join(f"{v:.3g}" for v in initial["parity"]["logit_logp_value_predictions"])+f"。真实更新均检查已选动作及价值，已提交更新的全程最大误差 {q['max_parity']:.3g}，冻结门限 4e−5。","",
         f"生产采集器 SHA-256 为 `{proof['native']['sha256']}`。{q['reward_pairs']} 组旧版和 rep9b-linear-v1 配对均使用 sample=true、eval=false 并读取 rollout.bin。逐步奖励只有终局支付。普通战斗和胜局在配对中相同，Test Subject 的 111、212、313 三个血池按已击破的阶段和当前剩余量计，Waterfall Giant 击破原血条后的败局增加 0.5。每个训练 episode 在 GAE 前核验末步奖励，再按原 REP-7B.1 合同计算优势；累计治疗及重复阶段没有独立正奖励。","",
         f"首次 PPO 实测 KL {first['stat']['ppo']['metrics']['kl']:.5f}，Critic MSE {first['stat']['ppo']['metrics']['mse']:.4f}，恢复后为 {rest['update']['ppo']['metrics']['kl']:.5f}、{rest['update']['ppo']['metrics']['mse']:.4f}。真实批次验证合法物理菜单，原生隐藏信息扰动检查 {proof['hidden_checks']} 例。初次检查点完整恢复模型、Adam、随机状态和尺度并再次更新。异常写入临时文件时已提交检查点仍可恢复，Windows Job Object 已实测强制终止其受控进程。","",
         "## 课程、曝光及计算","",
         "| 课程 | 目标有效帧 | 实际抽取 | 有效帧 | 实际占比 | H0 / H75 / H100 抽取 |","|---|---:|---:|---:|---:|---:|"]
    for stage,share in CFG["frame_shares"].items():
        rr={k:v for k,v in stages.items() if k.startswith(stage+"/")};counts=[sum(v["draws"] for k,v in rr.items() if "/H"+str(h)+"/" in k) for h in (0,75,100)]
        n=sum(v["effective"] for v in rr.values());md.append(f"| {stage} | {share:.0%} | {sum(counts):,} | {n:,} | {n/q['frames']:.1%} | "+" / ".join(map(str,counts))+" |")
    md+=["","Boss 层内的 H0/H75/H100 抽取概率全程按启动合同行事，阶段配额会随库存和实测战斗长度调整。H0 保留供体入口的原 HP，前缀干预身份沿祖先继承。直接来源、合法续局、干预后代分别统计。",""]
    for origin,label in [("direct","直接来源"),("legal-continuation","合法续局"),("assisted-descendant","干预后代")]:
        rs=[v for k,v in stages.items() if k.endswith("/"+origin)]
        md.append(f"- {label}抽取 {sum(v['draws'] for v in rs):,} 场，进入 PPO {sum(v['effective'] for v in rs):,} 帧。")
    d=q["donors"];e=q["exposure"]
    md+=["",f"REP-9B 训练专用原生入口配合新增供体。新增 {d['worlds']:,} 个世界，共出现 {d['builds']:,} 个构筑、{d['families']:,} 个有可用入口的祖先族。自然供体协议 {d['protocol'].get('natural_protocol',0):,} 局，辅助协议 {d['protocol'].get('assisted_protocol',0):,} 局，其中实际有前缀干预 {d['protocol'].get('worlds_with_intervention',0):,} 局。供体生产累计 {d['seconds']/3600:.2f} worker 批次墙钟小时，含与训练重叠的时间。第一个 64 更新窗口耗尽当窗可抽取的 Boss3、Boss4 和第三幕普通根，随后增设分区内独立后期供体流。新增供体的世界和构筑按原身份计数。","",
         f"按世界、构筑、祖先族、物理根排列，每 64 次更新的限额为 {CFG['limits_window']}，实测峰值 {e['window']}。整夜绝对限额为 {CFG['limits_all_night']}，实测峰值 {e['all']}。共持久预约 {e['reservations']:,} 场，提交批次覆盖 {q['worlds']:,} 个世界；按抽取数加权的有效世界数为 {q['world_ess']:,.1f}，最大世界份额 {q['max_share']:.3%}。按有效帧计算分别为 {q['frame_ess']:,.1f}、{q['frame_max_share']:.3%}。库存、相邻窗口、按来源和 HP 的实际分布可在外置账本复查。","",
         f"FP32、每批 4,096 个有效决策、最多 2 个 epoch、minibatch 768、GAE λ=0.95。每批从当前权重重新采集，历史搜索标签仅用于机制辅助损失。训练批次内部吞吐 {q['frames']/q['compute']['update_seconds']:,.0f} 帧/秒。自启动验收到训练停止，折入供体、周期评测和保存，正式段吞吐 {(q['frames']-8192)/max(1,end-accepted['passed_at']):,.0f} 帧/秒。峰值 PyTorch CUDA 分配 {q['compute']['gpu_peak']/2**20:.0f} MiB，学习进程记录的峰值常驻内存 {q['compute']['learner_rss_peak']/2**30:.2f} GiB，原生采集进程单独运行。","",
         "## 开发曲线、选点和复核","",
         "固定开发面板每 64 次更新评测自然 H0、独立留出的课程根 H0/H75/H100 及 64 个完整开局。高 HP 结果单独用于迁移诊断。开发指标仅负责选点；独立自然结果见首表。","",
         "| Best 规则 | 更新 | 依优先顺序的开发指标 |","|---|---:|---|"]
    for k,b in seal["bests"].items():md.append(f"| {k} | {b['u']:,} | "+", ".join(f"{v:.4g}" for v in b["rank"])+" |")
    md+=["","下表仅使用开发阶段留出的晚期课程根。同根依次执行 H0、H75、H100，H0 仍继承前缀身份。每格给出胜场/分母、Test Subject 第三形态或 Queen 后期动作的到达次数、平均最后观测轮数。","",
         "| 检查点 | 阶段 | H0 | H75 | H100 |","|---|---|---|---|---|"]
    for u in sorted({0,seal["bests"]["full"]["u"],dev[-1][0]}):
        episodes=zipped(LOG/"dev"/f"{u}.json.gz")["episodes"]["migration"]
        for s in (2,3,4):
            group=[r for r in episodes if r["boss_stage"]==s]
            cells=[]
            for h in (0,75,100):
                g=[r for r in group if r["hp_arm"]==h]
                cells.append(f'{sum(r["status"]=="BattleVictory" for r in g)}/{len(g)}，{sum(r["milestone"] for r in g)}，{sum(r["turn"] for r in g)/len(g):.1f}' if g else "0/0")
            md.append(f"| {u} | Boss{s} | "+" | ".join(cells)+" |")
    ranges={k:[min(r["ppo"]["metrics"][k] for r in curve),max(r["ppo"]["metrics"][k] for r in curve)] for k in ("kl","mse","grad_norm","future_mse")}
    md+=["","已提交更新中，"+ "，".join(f"{k} 范围 {a:.4g}–{b:.4g}" for k,(a,b) in ranges.items())+
         f"。GAE 原始优势范围为 {min(r['gae_range'][0] for r in curve):.4g} 至 {max(r['gae_range'][1] for r in curve):.4g}。"]
    md+=["","自然 Best 依次比较普通及精英胜率和结算 HP；后期 Best 比较天然 H0 Boss2–4 胜场、指定后期机制节点及结算 HP。完整跑局 Best 的选点规则见上。得分相同保留先到检查点。","",
         "![PPO 及开发曲线](../experiments/m1-rep-10a/training-curves.svg)","",
         "每次更新的分层采集、入批数、Actor 和 Critic 指标、梯度和权重链都保存在外置分片。检查点含完整优化器及随机状态。独立确认记录保留全部已分配起点。","",
         "[实验合同](../experiments/m1-rep-10a/contract.json) · [检查点索引](../experiments/m1-rep-10a/checkpoints.json) · [计算及确认账本](../experiments/m1-rep-10a/compute.json) · [外置分片索引](../experiments/m1-rep-10a/asset-index.json) · [执行源码](../engine/RewardNight/night.py)",""]
    (REPO/"docs/m1-rep-10a-results.md").write_text("\n".join(md),encoding="utf8")
if __name__=="__main__":main()
