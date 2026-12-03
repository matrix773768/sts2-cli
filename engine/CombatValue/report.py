"""Render the final Chinese report from sealed training and common-world ledgers."""

from statistics_value import *
from datetime import datetime, timezone, timedelta
from encode import REPO


def main():
    sizes = SIZES
    sealed = read(OUT / "sealed.json")
    offline = read(OUT / "offline-strata.json")
    live = read(OUT / "search-stats.json")
    inv = read(OUT / "inventory.json")
    curves = {n: read(OUT / f"curve-{n}.json") for n in sizes}
    cand = read(OUT / "candidate-audit.json")
    cases = read(OUT / "case-review.json")["turns"]
    links = "../experiments/m1-rep-12a/"
    buf = []

    def para(s):
        buf.append(s)

    def table(head, rows):
        buf.append(
            "\n".join(
                "| " + " | ".join(str(x) for x in row) + " |"
                for row in [head, ["---"] * len(head), *rows]
            )
        )

    def link(label, file):
        return f"[{label}]({links}{file})"

    def interval(d):
        a, b = d["ci95"]
        return f"{d['mean']:+.3f} [{a:+.3f}, {b:+.3f}]"

    para("# REP-12A　自然战斗规模、C 边界净战损与同预算搜索")
    para(
        "**扩大自然经验改善了终局战损预测。** 4,096 → 262,144 场训练战斗，独立全战未喝药水样本的 MAE 从 5.49 降至 4.41 HP，RMSE 从 8.49 降至 6.88 HP。逐 C 配对、按来源世界聚类的 MAE 差为 −1.086 HP，95% 区间 [−1.313, −0.855]。"
    )
    para(
        "**搜索兑现了一部分 HP 收益，胜率提升尚未得到确认。** 在预定主面板，大模型搜索相对 U5313 平均多结算 0.378 HP，相对同预算小模型多 0.017 HP，后一个区间跨零。第二面板的大模型相对小模型增益为 0.204 HP。合并 2,095 场后，大模型较小模型多 0.112 HP、少胜 4 场。该结论限于冻结入口、空药带和下述简单回合搜索。"
    )
    para("## 冻结身份与自然经验")
    para(
        "沿用研究分支 `research/m1-rep-9d2a`，在 REP-11D 归档提交 `9dd6fa98a3dbd6ce8cfb8e1fab0224c1fe60adc0` 的干净工作树上启动。战斗使用冻结 U5313 贪心。铁甲战士 A10、第一幕、无辅助。选牌使用 REP-11C B-XL@32000，其他局外动作沿用 REP-5。原 live4 的接管条件与不可投影菜单回退随部署一并冻结。训练世界记录到 12,719 次不可投影事件，事件数不等同于实际改选数。8 个试采世界在原生 live4 与插桩副本间的动作指纹、步数、实际选牌及全局结算一致。"
        + link("冻结资产与原程序对照", "acceptance-full.json")
    )
    table(
        ["经验用途", "来源世界", "已决战斗", "实际 C", "未喝药水战斗"],
        [
            [label, f"{d['worlds']:,}", f"{d['fights']:,}", f"{d['C']:,}", f"{d['zero_drinks']:,}"]
            for label, d in [
                ("训练库存", inv["train"]),
                ("开发", inv["dev"]),
                ("离线独立确认", inv["confirm"]),
                ("修复后实战确认", read(OUT / "search2-inventory.json")["confirm2"]),
            ]
        ],
    )
    para(
        "世界按互斥种子区间分配。同世界全部战斗和分叉继承其分区。训练库存中 3 个世界触及截断，末场未决的 1,872 个 C 排除出监督集。每场保存种子、入口动作偏移、全世界物理动作序列、逐动作牌位及目标绑定、永久牌组、公开各牌区、逐敌人机制、结算 HP、胜负和药水消耗。独立物理前缀重放另外保存牌组、金币、最大 HP、遗物、药带及容量的变化。已决战斗逐一匹配真实结算，C 的步骤和 HP 逐条匹配。"
        + link("分片与资源变化索引", "experience-index.json.gz")
        + " · "
        + link("实战世界索引", "search2-experience-index.json.gz")
        + " · "
        + link("核验回执", "verification.json")
    )
    para("## C 定义、模型与训练")
    para(
        "在敌方行动、回合末结算和原生意图更新完成后，进入 PlayerTurnStart、玩家开始回合重置与触发之前捕获 C。即使下一回合触发立即结束战斗，同一物理步中也可先出现合法 C、随后发生终局。敌方行动期直接结束的战斗使用原生终局。L 的标签为当前 HP 减去本场真实结算 HP，含已兑现的战后治疗，死亡结算为 0。训练库存中 452,884 个 C 的标签为负。"
    )
    para(
        "154,673 参数，身份、牌区和公开机制描述共享散列 embedding，与费用、升级、伤害、格挡、能力层数等数值并行。手牌、弃牌、消耗、打出区、公开置顶／置底、无序未知抽牌多重集以及永久牌组均逐张编码。各侧实体先与本侧池化表示交互。逐敌人再读取敌群表示与玩家能力，最终预测单一 HP 标量。模型按 C 均匀抽样、单一共同初始化、FP32、MSE、batch 128、AdamW 学习率 0.001、权重衰减 0.01、梯度范数上限 10。部署只向模型传入公开战斗板面与永久牌组。"
    )
    para(
        "在公开牌堆足以完成常规五抽、没有白名单外触发的简单情形，提供置顶实例和未知中段每个实例的入手边际概率。其他情形使用未知标记。重放验证 26,592 个训练 C 的五抽合同，记录到的抽牌数全部相符。原始牌区始终保留。226 个开发板面通过训练编码与部署打分交叉核对，最大差 0.000008 HP。训练前试跑暴露出接近十亿 HP 的机制敌人，正式各臂使用同一分段对数输入压缩。标签维持原始 HP。身份散列可能发生碰撞。复杂抽牌、额外未来意图和未展开的机制都限制了表达能力。"
    )
    para(
        "嵌套规模按世界、战斗顺序截取，末尾世界可只纳入前几场。每 128 次更新测固定开发面板，以最低 RMSE 封存权重。至少训练 2,048 步且达到约 3 次 C 库存呈现后，连续 1,024 步未刷新最佳值即停止，最高 24,576 步。四臂均触发开发早停。表中的重复量是累计呈现数除以库存 C 数。不同 C 的实际访问次数不相等。"
        + link("正式合同", "final-contract.json")
        + " · "
        + link("封存权重", "sealed.json")
    )
    table(
        [
            "训练战斗",
            "来源世界",
            "库存 C",
            "更新／最佳步",
            "实际呈现",
            "不同 C 已见",
            "平均呈现次数",
        ],
        [
            [
                f"{n:,}",
                f"{curves[n]['worlds']:,}",
                f"{curves[n]['C']:,}",
                f"{(last:=curves[n]['rows'][-1])['step']:,} / {sealed['models'][str(n)]['step']:,}",
                f"{last['presentations']:,}",
                f"{last['distinct_c_seen']:,}",
                f"{last['presentations']/curves[n]['C']:.2f}",
            ]
            for n in sizes
        ],
    )
    para(
        "开发 RMSE（HP）。前三列分别固定为 65,536、131,072、262,144 次 C 呈现，最后一列使用各臂开发最佳权重。固定短预算下，规模排序不单调。开发早停后的四档 RMSE 则随规模逐档下降。"
    )
    table(
        ["训练战斗", "512 步", "1,024 步", "2,048 步", "开发最佳"],
        [
            [
                f"{n:,}",
                *[
                    f"{next(r for r in curves[n]['rows'] if r['step']==step)['dev']['rmse']:.3f}"
                    for step in (512, 1024, 2048)
                ],
                f"{sealed['models'][str(n)]['dev']['rmse']:.3f}",
            ]
            for n in sizes
        ],
    )
    para(f"![各臂训练与开发 RMSE]({links}learning-curves.svg)")
    para(
        "训练 RMSE 按当前 128 步的实际 minibatch 损失汇总，开发 RMSE 使用固定 12,008 个 C。正式四臂共 41,600 次更新。原始数值试跑及显式抽牌特征修正前的三次试跑另计 18,304 次更新，均未参加确认。逐窗口曲线及探索性权重在归档中独立标识。"
    )
    para("## 独立离线确认")
    para(
        "主口径为全场未喝药水的 2,061 场战斗，共 7,071 个 C。偏差为预测战损减实际战损。所有 C 等权。以世界为簇进行 3,000 次配对 bootstrap。以下区间覆盖世界抽样波动，训练初始化仅有一个。"
    )
    table(
        ["训练战斗", "无耗药 MAE", "无耗药 RMSE", "无耗药偏差", "全量 MAE", "全量 RMSE"],
        [
            [
                f"{n:,}",
                *[
                    f"{offline['potions/unused']['models'][str(n)][k]:.3f}"
                    for k in ("mae", "rmse", "bias")
                ],
                *[f"{offline['all']['models'][str(n)][k]:.3f}" for k in ("mae", "rmse")],
            ]
            for n in sizes
        ],
    )
    para(
        "进一步要求入口药带为空且全战未喝药水，6,976 个 C 的小／大模型 RMSE 为 8.503／6.868。下表给出全量确认中不同局面的 RMSE。逐遭遇、升级数、能力牌数及所有分层的 MAE、RMSE、偏差见完整账本。"
        + link("离线分层", "offline-strata.json")
        + " · "
        + link("预测文件及哈希", "archive.json")
    )
    strata = [
        ("普通（弱怪＋普通）", "room/ordinary"),
        ("精英", "room/Elite"),
        ("Boss", "room/Boss"),
        ("HP ≤25", "hp/<=25"),
        ("HP 26–50", "hp/26-50"),
        ("HP ≥51", "hp/51+"),
        ("起始回合 2–3", "turn/2-3"),
        ("起始回合 4–6", "turn/4-6"),
        ("起始回合 ≥7", "turn/7+"),
        ("构筑 ≤12 张", "deck/<=12"),
        ("构筑 13–16 张", "deck/13-16"),
        ("构筑 ≥17 张", "deck/17+"),
        ("无能力牌", "power_cards/0"),
        ("至少两张能力牌", "power_cards/2"),
    ]
    table(
        ["分层", "C 数", "4,096", "16,384", "65,536", "262,144"],
        [
            [
                label,
                f"{offline[k]['n']:,}",
                *[f"{offline[k]['models'][str(n)]['rmse']:.2f}" for n in sizes],
            ]
            for label, k in strata
        ],
    )
    para("## 搜索验收与同根实战")
    para(
        "在存活、空药带、无待选且有手牌的决策点，按 U5313 对当前真实合法动作的排名固定尝试前四项，每项最多八个动作，后续使用 U5313 贪心补全。仅处理受支持的简单出牌及结束回合。触及抽牌或随机数、遇到未知动作、无法证明等价时按合同停下。参考方案不完整则实走一个 U5313 动作，揭晓后重新规划。严格相等的完整机制状态才合并。公开投影相同但内部转移状态无法证为相等的菜单整体退出。搜索副本替换战斗随机流及未知牌序，候选执行开始前设置抽牌和随机访问屏障。评分 W=当前 HP−预测 L。真实终局使用结算 HP。两种评价器共用同一生成代码与上限。"
    )
    para(
        "首次三臂面板在大模型臂触发 C 一致性断言。首差为击杀触发的遗物抽牌走了较低层路径，导致候选与实战的未知牌堆、弃牌内容不同。该面板的 A、B 账本及失败见证保留，全部三臂对照作废。修复把抽牌拦截下移到取牌入口，并检查每一步的公开抽牌信念。封存的四个权重保持不变。修复后在 256 个开发世界的 1,045 场战斗检验原贪心、不同候选排名和两个独立搜索随机种子，逐已执行方案严格匹配 C 或终局。原失败批次也通过。随后另取 512 个独立新世界，第一批 256 个为主面板，第二批 256 个为复验。"
        + link("重新确认合同", "search-revalidation-contract.json")
        + " · "
        + link("验收账本", "search2-acceptance.json")
    )
    para(
        "同根实战仅取入口药带为空的自然战斗。A 使用原 U5313，B 使用 4,096 场模型引导搜索，C 使用 262,144 场模型引导搜索。下表合并两个面板。战损为入口 HP 减结算 HP。"
    )
    table(
        ["臂", "胜／战斗", "胜率", "死亡率", "平均战损", "平均结算 HP", "并行墙钟 s"],
        [
            [
                label,
                f"{(a:=live['pooled']['arms'][key])['wins']:,} / {a['fights']:,}",
                f"{a['win_rate']:.2%}",
                f"{1-a['win_rate']:.2%}",
                f"{a['loss_hp']:.3f}",
                f"{a['hp']:.3f}",
                f"{live['wall_seconds'][key]:.2f}",
            ]
            for key, label in [("0", "A　贪心"), ("4096", "B　小模型"), ("262144", "C　大模型")]
        ],
    )
    para("同根结算 HP 配对差（正值即少损失 HP），括号内为按世界聚类的 95% 区间。")
    table(
        ["面板", "场数", "B−A", "C−A", "C−B"],
        [
            [
                name,
                f"{live[k]['arms']['0']['fights']:,}",
                *[
                    interval(live[k]["pairs"][p]["hp"])
                    for p in ("4096-0", "262144-0", "262144-4096")
                ],
            ]
            for name, k in [
                ("主面板", "primary"),
                ("复验", "replication"),
                ("合并", "pooled"),
                ("三臂均零耗药", "no_drinks_all_arms"),
            ]
        ],
    )
    para(
        "主面板 C 比 B 少胜 6 场（947／953）。复验多胜 2 场（998／996）。合并 C 相对 A 救回 9 场、额外死亡 11 场，胜率差 −0.10 个百分点，95% 区间 [−0.51, +0.33]。相对 B，C 在 72 场提高结算 HP，63 场降低，1,960 场相同。零耗药交集按事后实际使用划分，单列作敏感性检查。"
    )
    table(
        [
            "搜索臂",
            "查询次数",
            "0／1／2／3／4 候选的查询数",
            "可比较菜单",
            "改选数／频率",
            "模拟动作",
            "生成／评分累计秒",
        ],
        [
            [
                tag,
                f"{(a:=live['pooled']['arms'][key])['attempted_menus']:,}",
                " / ".join(f"{a['menu_counts'].get(str(i),0):,}" for i in range(5)),
                f"{a['competitive']:,}",
                f"{a['changed']:,} / {a['changed']/a['competitive']:.1%}",
                f"{a['counters'][1]:,}",
                f"{a['gen_seconds']:.1f} / {a['infer_seconds']:.1f}",
            ]
            for key, tag in [("4096", "B"), ("262144", "C")]
        ],
    )
    para(
        f"两臂在相同公开动作前缀上共有 {live['common_menus']['n']:,} 个可比较菜单，首选不同 {live['common_menus']['changed']:,} 次。所有 {cand['unique_menus']:,} 个不同前缀菜单里的 {cand['candidate_replays']:,} 个候选都从实际世界重新合法执行，候选 C 或终局与实走逐一相同。随后统一用 U5313 续战。在有非平手结算的 {cand['informative']:,} 个共同菜单上，每菜单等权的候选对排序正确率为小模型 {cand['small_rank_accuracy']:.1%}、大模型 {cand['large_rank_accuracy']:.1%}。每条候选只有一次真实续战，这项诊断衡量对该次结算的排序，不能直接识别期望值最优方案。"
        + link("逐候选重放和排序", "candidate-audit.json")
        + " · "
        + link("配对与成本", "search-stats.json")
    )
    para("## 首胜第 7 层异蛙寄生虫")
    para(
        "恢复 REP-10A.1 世界 4015134112，入口 81/92 HP。原有 35 个物理动作精确重放，胜利结算 18 HP。分叉均从原始对应回合前缀建立，指定动作后续走 U5313。此世界仅作机制诊断。"
    )
    para(
        "**第 1 回合。** 原轨迹先痛击后挑衅，敌方在 C 为 60 HP。先挑衅后痛击为 56 HP。两条路线玩家均为 81 HP、敌方均有 2 层易伤。四种规模均把后者排在前面。这两条改用 U5313 续战时都死亡。"
    )
    para(
        "**第 4 回合。** 先用啄击击破母体、再以升级打击分配 9 点伤害，随后防御并结束回合。四个 C 的玩家 HP 均为 60。表中目标编号沿用原生敌位。"
    )
    table(
        [
            "打击目标",
            "四只幼体在 C 的 HP",
            "4,096 排名",
            "16,384 排名",
            "65,536 排名",
            "262,144 排名",
            "U5313 续战结算",
        ],
        [
            [
                m["plan"][1][1],
                " / ".join(str(e["hp"]) for e in m["enemies"][1:]),
                *[m["rank"][str(n)] for n in sizes],
                m["settled_reference"],
            ]
            for m in cases["4"]["rows"]
        ],
    )
    para(
        "前三档首选目标 3，大模型改选目标 1。本例统一续战中目标 3 结算 27 HP，目标 1 结算 13 HP。规模增长也会使个别病例排序变差。"
    )
    para(
        "**第 5 回合。** 目标分配与卡序产生 62 个不同公开 C。前两档首选痛击 3 → 究极打击 3（续战 16 HP）。65,536 档首选究极打击 2 → 打击 4 → 防御（23 HP）。最大档首选痛击 4 → 究极打击 2（18 HP）。原轨迹是究极打击 2 → 痛击 4。全部 68 条诊断路线均保存完整 C、原始前缀、各档 W、并列排名及单次续战结算。"
        + link("历史病例账本", "case-review.json")
    )
    para("## 归档与适用范围")
    para(
        "经验与检查点存放在相邻的 `sts2-assets`，Git 内保留可验证的相对路径、大小和 SHA-256。模型索引含正式选点、探索性权重及冻结源策略，确认账本保留逐 C 预测、所有候选菜单、真实动作和每场结算。源代码位于 [CombatValue](../engine/CombatValue)。"
        + link("资产总索引", "archive.json")
        + " · "
        + link("计算与时间账本", "compute.json")
    )
    t = read(OUT / "compute.json")
    para(
        f"按 20:00 的保守预算起点计，到归档用时 {t['elapsed_minutes_to_archive']:.1f} 分钟，模型封存时距 90 分钟上限还有 {t['minutes_remaining_at_model_seal']:.1f} 分钟。修复后的搜索读取同一组封存权重。以研究仓库为工作目录，运行 `python -X utf8 engine/CombatValue/archive.py --check` 可按 SHA-256 核验外置分片、账本和模型。"
    )
    para(
        "实战样本衡量第一幕固定入口的单场能力。最大模型在预期结算 HP 上有小幅优势，主面板未单独分辨出相对小模型的增益，且死亡数未改善。完整跑局胜率、药水长期价值、新 Actor 和跨回合预演都留待另行研究。"
    )
    (REPO / "docs/m1-rep-12a-results.md").write_text("\n\n".join(buf) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
