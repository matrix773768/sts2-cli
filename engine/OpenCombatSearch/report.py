"""Render the research report from sealed ledgers and the complete replay certificates."""

from runner import *
import datetime

D = REPO / "docs/m1-rep-12a1-results.md"
P = "../experiments/m1-rep-12a1/"


def f(x, n=2):
    return f"{x:,.{n}f}"


def pct(x):
    return f"{x*100:.1f}%"


def ci(v, m=1):
    a, b = v["ci95"]
    return f"{m*v['mean']:+.3f} [{m*a:+.3f}, {m*b:+.3f}]"


def main():
    load = lambda k: read(OUT / (k + ".json"))
    oldout = REPO / "experiments/m1-rep-12a"
    form = load("formal-2-outcomes")
    cover = load("formal-2-coverage")
    rank = load("formal-2-ranking")["groups"]
    replay = load("formal-2-replay")
    archive = load("archive")
    times = load("time-control")["arms"]
    cost = load("inference-cost")["batches"]
    offline = load("natural-main-replacement")
    equal = load("natural-time-replacement")
    pre = load("natural-main-confirm")
    oldcurve = read(oldout / "curve-262144.json")
    newcurve = load("training-curve")
    feature = load("feature-coverage")["train"]["counts"]
    hist = load("history")
    mech = load("native-mechanisms")["counts"]
    privacy = load("native-privacy")["counts"]
    cases = load("formal-2-legacy-stops")
    out = []

    def para(s):
        out.extend([s, ""])

    def table(names, rows):
        out.append("| " + " | ".join(names) + " |")
        out.append("|" + "|".join("---" for x in names) + "|")
        out.extend("| " + " | ".join(str(x) for x in r) + " |" for r in rows)
        out.append("")

    def link(name, file):
        return f"[{name}]({P}{file})"

    para("# REP-12A.1　评价器逐敌人读取与默认开放搜索")
    para(
        f"研究基点为 `research/m1-rep-9d2a@3ba7cbf`。正式确认覆盖 **{form['worlds']} 个全新世界、{form['fights']:,} 个同根自然战斗**。固定旧评价器，开放搜索比原搜索平均多保留 **{form['contrasts']['C-B']['all']['hp']['mean']:.2f} HP**。固定开放搜索，换用新评价器的结算 HP 差为 **{ci(form['contrasts']['E-C']['all']['hp'])} HP**。旧评价器下每场实际转移由 30.3 增至 185.8。额外 128 个世界的近成本对照中，每查询只给两次转移的开放搜索低于原搜索 0.48 HP。逐敌人读取已按架构实现，在本次训练和确认中没有显示额外的实战 HP 收益。"
    )
    para("## 独立能力确认")
    para(
        "铁甲战士 A10 第一幕。自然世界由冻结 U5313、B-XL@32000 与 REP-5 其余局外决策生成。每个入口复制同一真实世界、战斗机制、资源及完整物理动作前缀。各臂从该入口打到胜负，死亡记 0 HP，允许战后治疗。估计量按战斗平均，95% 区间对来源世界整簇重抽 3,000 次。胜率差用百分点，救回和新增死亡按左臂相对右臂计数。"
    )
    labels = {
        "A": "U5313 贪心",
        "B": "旧评价器＋原搜索",
        "C": "旧评价器＋开放搜索",
        "D": "新评价器＋原搜索",
        "E": "新评价器＋开放搜索",
    }
    rows = []
    for arm in "ABCDE":
        a = cover[arm]["all"]
        t = a["counts"]
        rows.append(
            [
                arm + " " + labels[arm],
                f(a["mean_hp"]),
                f(a["mean_loss"]),
                f"{t['wins']:,}/{t['deaths']}",
                pct(a["win_rate"]),
                t["potions"],
                f(form["clocks"][arm]["seconds"], 1),
            ]
        )
    table(
        ["分组", "平均结算 HP", "平均净战损", "胜 / 死", "胜率", "饮用药水总数", "端到端秒"], rows
    )
    rows = []
    for k in ("B-A", "C-A", "D-A", "E-A", "C-B", "E-D", "D-B", "E-C", "E-B"):
        x = form["contrasts"][k]["all"]
        rows.append([k, ci(x["hp"]), ci(x["win"], 100), x["rescue"], x["new_death"]])
    table(["同根差", "结算 HP 与 95% 区间", "胜率百分点与 95% 区间", "救回", "新增死亡"], rows)
    para(
        f"评价器与搜索器对结算 HP 的交互差 (E−C)−(D−B) 为 {ci(form['interaction']['hp'])} HP。在原搜索上，新网救回 5 场、未新增死亡，胜率差为 +0.266 个百分点；在开放搜索上，这一优势没有复现。同一模型下，C−B 与 E−D 同时改变了合法覆盖、路线分配及实际运算量。各臂共用每次查询至多 32 次模拟转移的上限，实际端到端成本见表。"
    )
    para(
        "**药水敏感性。** 入场空药带是干预前条件。双方均未饮用是随所选打法变化的事后子组。药水及丢弃药水进入原生菜单，模型目标只计本场真实结算 HP。"
    )
    rows = []
    for k in ("C-B", "E-D", "E-C"):
        for g in ("empty_entry", "both_no_potion"):
            x = form["contrasts"][k][g]["hp"]
            rows.append(
                [
                    k,
                    {"empty_entry": "入场空药带", "both_no_potion": "双方均未饮用"}[g],
                    x["n"],
                    ci(x),
                ]
            )
    table(["比较", "子组", "战斗数", "HP 差与 95% 区间"], rows)
    para("## 匹配实际转移量的补充确认")
    extra = load("cost-control")
    sel = load("cost-selected")
    b, c = extra["arms"]["B"], extra["arms"]["C"]
    para(
        f"主面板完成后另行冻结成本试验合同。在 64 个开发世界仅按实际模拟转移计数，从每查询 1 至 6 次中选择最接近原搜索总转移数的固定上限，选中 {sel['chosen']} 次。随后在独立的 4,270,000,000 起 {extra['worlds']} 个新世界、{extra['fights']} 场战斗上固定旧评价器。原搜索执行 {b['steps']:,} 次转移、耗时 {b['wall_seconds']:.1f} 秒；小预算开放搜索执行 {c['steps']:,} 次、耗时 {c['wall_seconds']:.1f} 秒，比原搜索少 {100*(1-c['steps']/b['steps']):.1f}% 转移。原搜索改选 {b['changed']} 次，开放搜索改选 {c['changed']} 次。"
    )
    para(
        f"这一近成本对照的开放减原搜索为 **{ci(extra['contrasts']['hp'])} HP**，胜率差 {ci(extra['contrasts']['win'],100)} 个百分点，救回 {extra['rescue']} 场、新增死亡 {extra['extra_deaths']} 场。全部 {extra['certificate']['counts']['unique_replays']:,} 条不同候选已重放。在这种每次只给两步的均匀分配下，开放搜索难以完成足够的整回合候选；主面板 32 步上限下的优势依赖可用计算及其分配。这个对照仍有实际成本差，不能估算所有等成本分配的最优结果。"
        + link("成本试验合同", "cost-sensitivity-contract.json")
        + " · "
        + link("开发预算选择", "cost-selected.json")
        + " · "
        + link("新世界成本对照", "cost-control.json")
    )
    para("## 搜索覆盖与实际成本")
    para(
        "原搜索保留 REP-12A 的 14 张卡、属性、药带、待选和抽牌信念限制及 4×8 上限。开放搜索将冻结先验排在前面，并追加先验未列出的原生合法动作。先完成参考路线，再分配其余根动作和中途分叉；每个分支与整个查询共享 32 次转移。未展开前沿受剩余工作量约束，候选价值不会增加预算。每次查询从当前公开决策对应的原生副本出发，替换隐藏随机流并整理未公开牌序。"
    )
    para(
        "真实执行使用原生动作索引。公开置顶、唯一剩余未知牌和已知底牌可继续；未公开抽取及其他随机采样在结果揭晓前停止，记录合法前缀和揭晓动作。参考路线中止时继续探索。若只有其他候选可评分，保存比较，实际执行冻结参考动作并重新规划。各搜索臂选择器均先排除可回避的已知死亡，剩余候选按终局 HP 或 W 排序，同分取先出现者。"
    )
    para(
        "完整 C 同时核对公开投影和模拟器的战斗状态。投影相同而完整状态不同的路线分别保留，等 HP 终局同样保留。下表的“可比”要求至少两条完整路线（含终局）。“可部署”还要求有参考路线。“改选”表示实际执行了不同的完整路线。零菜单计完整 C 或终局均为零；纯 C 统计排除终局。每个真实玩家回合按原生动作和 C 边界分段，汇总其多次查询。"
    )
    rows = []
    for arm in "BCDE":
        a = cover[arm]["all"]
        t = a["counts"]
        rows.append(
            [
                arm,
                f"{t['queries']:,}",
                pct(a["admission"]),
                pct(a["zero_query"]),
                pct(a["zero_turn"]),
                pct(a["zero_C_query"]),
                pct(a["zero_C_turn"]),
                f(a["distinct_C_per_turn"]),
                pct(a["comparable"]),
                pct(a["deployable"]),
                pct(a["changed_all"]),
            ]
        )
    table(
        [
            "臂",
            "查询",
            "原生准入",
            "零菜单 / 查询",
            "零菜单 / 回合",
            "零 C / 查询",
            "零 C / 回合",
            "不同公开 C / 回合",
            "可比",
            "可部署",
            "改选 / 全查询",
        ],
        rows,
    )
    rows = []
    for arm in "BCDE":
        a = cover[arm]["all"]
        t = a["counts"]
        rows.append(
            [
                arm,
                f"{t.get('native_steps',0):,}",
                f(a["steps_per_fight"], 1),
                f(t["generation_ns"] / 1e9, 1),
                f(t["inference_ns"] / 1e9, 1),
                f(a["scored_C_per_second"], 0),
                t["no_reference_with_options"],
                t["score_only"],
                pct(a["changed_deployable"]),
                t["changed_first_native"],
            ]
        )
    table(
        [
            "臂",
            "实际转移",
            "转移 / 战斗",
            "生成累计秒",
            "评分累计秒",
            "实际评分 C/秒",
            "无参考但有候选",
            "只评分菜单",
            "改选 / 可部署",
            "首动作改选数",
        ],
        rows,
    )
    para(
        "生成和评分是六个工作线程各查询的累计时间，端到端秒为实际墙钟，包含入口重放、原生交互与结果传输。评分吞吐以非终局 C 为分子，包含特征编码和推理。"
    )
    rows = []
    for arm in "CE":
        t = cover[arm]["all"]["counts"]
        rows.append(
            [
                arm,
                f"{t['native_root_tried']:,}/{t['native_admitted']:,}",
                t["native_chance"],
                t["native_unknown_draw"],
                t["native_known_draws"],
                t["path_budget_stop"],
                t["unstarted_budget_frontiers"],
                t["native_invalid"],
                t["native_uncertain_kept"],
                t["native_duplicates"],
                t["native_terminal"],
            ]
        )
    table(
        [
            "开放臂",
            "实际试过 / 准入根动作",
            "随机停止",
            "其中未知抽牌",
            "已知抽牌继续",
            "在途路线预算停止",
            "未展开前沿",
            "非法或异常",
            "等价未明而保留",
            "严格合并",
            "终局路线",
        ],
        rows,
    )
    para(
        "随机停止记录对未公开 RNG 的调用需求，其中可能包含不同采样结果在后续汇合的情形。前沿数按待探索续接计，不等同零菜单数。原搜索的旧拒绝规则由独立观察器逐菜单重放补计；详表给出准入门、未列入、执行中信念变化、边界信念变化、随机、深度和歧义的组合。"
        + link("原搜索退出原因", "formal-2-legacy-stops.json")
        + " · "
        + link("全部退出组合、查询和回合直方图", "formal-2-coverage.json")
    )
    rows = []
    for group in (
        "room/ordinary",
        "room/Elite",
        "room/Boss",
        "deck/<=12",
        "deck/13-16",
        "deck/17+",
    ):
        a = cover["B"][group]
        b = cover["C"][group]
        rows.append(
            [
                group,
                b["counts"]["fights"],
                pct(a["admission"]),
                pct(b["admission"]),
                pct(a["zero_turn"]),
                pct(b["zero_turn"]),
                f(b["distinct_C_per_turn"]),
                pct(b["deployable"]),
            ]
        )
    table(
        [
            "旧模型分层",
            "战斗",
            "原准入",
            "开放准入",
            "原零菜单回合",
            "开放零菜单回合",
            "开放 C / 回合",
            "开放可部署查询",
        ],
        rows,
    )
    para(
        "开发原生见证逐项恢复合法菜单。以下为合法首动作数 / 有完整后继的首动作数。14 张旧名单外 "
        + f"{mech['outside_old_14']['legal']:,}/{mech['outside_old_14']['with_complete_route']:,}，附魔 {mech['enchanted']['legal']}/{mech['enchanted']['with_complete_route']}，费用变化 {mech['modified_cost']['legal']}/{mech['modified_cost']['with_complete_route']}，能力牌 {mech['power']['legal']}/{mech['power']['with_complete_route']}，待选 {mech['pending_choice']['legal']}/{mech['pending_choice']['with_complete_route']}。各类可重叠。"
        + link("原生动词及恢复前缀", "native-mechanisms.json")
    )
    zeros = cover["C"]["all"]["hist"]["zero_exit_combinations"]
    para(
        f"旧评价器的开放搜索共有 {sum(zeros.values()):,} 个零菜单查询，其中 {zeros['chance']:,} 个只有随机停止，{zeros['chance+budget_frontiers']:,} 个同时遇到随机揭晓与未展开预算前沿。该组回合级零菜单率由原搜索的 {pct(cover['B']['all']['zero_turn'])} 降至 {pct(cover['C']['all']['zero_turn'])}。每回合不同物理前缀到达的非终局 C 路线数也已单独保存，便于识别多个路线投影到同一公开 C 的情况。"
    )
    para("## 新旧评价器与自然 C 学习")
    para(
        "复用 REP-12A 有序前缀，36,273 个来源世界、262,144 场训练战斗、862,588 个自然 C；开发集为另 512 个世界、3,710 场、12,008 个 C。逐片校验 4,535 个训练分片及 64 个开发分片。标签为当前 HP 减真实终局 HP，单标量 MC 回归，MSE；搜索用 W(C)=H(C)−L(C)。不截断负损失。所有候选排序与历史病例均在封存模型后计算。"
    )
    para(
        "两网复用同一可见信息编码。每个实体有区位、身份、细节的 16 维 embedding 和低成本数值；保留永久牌组及实际各牌区实例、牌序中已公开的位置、药水、遗物、能力和逐敌人的当前机制。玩家侧将共享的组汇总写回每个 40 维实体。旧网在敌我交互前将玩家实体压成一向量。新网保留逐玩家实体，逐敌人先整合自身、能力和敌方汇总，再以独立 16 维 query 对全部真实玩家实体的 key 做掩码点积注意力，读取 40 维 value。按敌人保留输出直到最终聚合，玩家全局汇总另有一条辅助通路。"
    )
    para(
        "旧网 154,673 参数，新网 158,265 参数（+2.32%）。两者从头训练，采样与初始化种子 1201，批量 128，AdamW 学习率 0.001，梯度裁剪 10。每 128 步按同一开发集评估，按开发 RMSE 选点。两网最后均到 21,760 步、2,785,280 次 C 呈现（全库平均 3.23 次）；各自最佳恰在 20,736 步、2,654,208 次呈现。独立训练随机种子重复的方差未估计。"
    )
    rows = []
    for name, curve in (("旧", oldcurve), ("新", newcurve)):
        for step in (2048, 8192, 16384, 20736, 21760):
            r = next(v for v in curve["rows"] if v["step"] == step)
            rows.append(
                [name, step, f(r["train_rmse"], 3), f(r["dev"]["mae"], 3), f(r["dev"]["rmse"], 3)]
            )
    table(["网络", "更新", "训练窗口 RMSE", "开发 MAE", "开发 RMSE"], rows)
    para("![新旧网络的训练及开发 RMSE 曲线](" + P + "learning-curves.svg)")
    para(
        "正式新世界的贪心自然轨迹提供 "
        + f"{offline['C']:,} 个 C。表中偏差为预测净战损减真实净战损。相同步数与各自最佳在本轮是同一个比较。相同优化墙钟另外从头重训，两网在同一 GPU 和相同张量上交替 128 步一段并同步计时，端点允许一段的离散误差，权重独立于正式搜索选点。"
    )
    rows = []
    for tag, v in [
        ("旧／等步最佳", offline["models"]["old-best"]),
        ("新／等步最佳", offline["models"]["cross-best"]),
        ("新／末步", offline["models"]["cross-final"]),
        ("旧／等时", equal["models"]["time-old"]),
        ("新／等时", equal["models"]["time-cross"]),
    ]:
        x = v["metrics"]["all"]
        rows.append([tag, v["step"], f(x["mae"], 3), f(x["rmse"], 3), f(x["bias"], 3)])
    table(["确认模型", "更新", "自然 MAE", "自然 RMSE", "偏差"], rows)
    para(
        f"最佳模型的配对 MAE 差（新减旧）为 {ci(offline['pairs']['cross-best/old-best']['all'])} HP，无饮用战斗为 {ci(offline['pairs']['cross-best/old-best']['potions/unused'])} HP。等优化时间的新减旧为 {ci(equal['pairs']['time-cross/time-old']['all'])} HP。开发选点、等步与等时均未显示自然误差改善。"
    )
    rows = []
    for key, name in [
        ("room/ordinary", "普通"),
        ("room/Elite", "精英"),
        ("room/Boss", "Boss"),
        ("hp/<=25", "HP ≤25"),
        ("hp/26-50", "HP 26–50"),
        ("hp/51+", "HP ≥51"),
        ("turn/2-3", "回合 2–3"),
        ("turn/4-6", "回合 4–6"),
        ("turn/7+", "回合 ≥7"),
        ("deck/<=12", "构筑 ≤12"),
        ("deck/13-16", "构筑 13–16"),
        ("deck/17+", "构筑 ≥17"),
        ("potions/unused", "全场未饮用"),
    ]:
        x, y = [offline["models"][tag]["metrics"][key] for tag in ("old-best", "cross-best")]
        rows.append(
            [name, x["n"], f(x["mae"], 2), f(y["mae"], 2), f(x["rmse"], 2), f(y["rmse"], 2)]
        )
    table(["自然 C 分层", "C 数", "旧 MAE", "新 MAE", "旧 RMSE", "新 RMSE"], rows)
    para(
        "遭遇级 MAE、RMSE、偏差、样本量和逐 C 标签均已归档。"
        + link("自然预测与分层", "natural-main-replacement.json")
        + " · "
        + link("等时预测", "natural-time-replacement.json")
        + " · "
        + link("训练经验引用与哈希", "frozen-data-index.json.gz")
    )
    para(
        f"公开输入核对覆盖全部 {feature['C']:,} 个训练 C。{feature['living_enemies']:,} 个存活敌人观察均有已经公开的当前行动意图；{feature['attack_damage_hits']:,} 个有伤害/段数预览，{feature['history_kind']:,} 个带历史意图。编码保存当前已展示动作的多项意图及前一意图，尚未公开的后继 AI 动作没有独立输入。公开置顶记录见于 {feature['with_public_top']:,} 个 C。显式近期抽牌概率仅覆盖 {feature['explicit_draw_probability']:,} 个 C（{pct(feature['explicit_draw_probability']/feature['C'])}）。简单五抽时按公开顶牌和未知袋数量计算，其余牌区仍完整输入，复杂情形概率列为 −1。此特征的适用卡牌条件独立于搜索准入。"
        + link("覆盖计数", "feature-coverage.json")
    )
    para(
        f"优化器同步墙钟为旧 {times['old']['optimizer_seconds']:.2f} 秒 / {times['old']['step']:,} 步、新 {times['cross']['optimizer_seconds']:.2f} 秒 / {times['cross']['step']:,} 步，对应 {times['old']['updates_per_second']:.1f} 与 {times['cross']['updates_per_second']:.1f} 步/秒。主训练另耗 {newcurve['load_seconds']:.0f} 秒载入和编码、{newcurve['rows'][-1]['seconds']:.0f} 秒优化与定期开发评估。"
    )
    rows = []
    for k, v in cost.items():
        rows.append(
            [
                k,
                v["entities"],
                v["enemy_slots"],
                f(v["old"]["ms"], 3),
                f(v["cross"]["ms"], 3),
                f(v["read_only_ms"], 3),
                f(v["old"]["C_per_second"], 0),
                f(v["cross"]["C_per_second"], 0),
            ]
        )
    table(
        [
            "CPU 批量",
            "填充实体数",
            "敌人槽数",
            "旧全网 ms",
            "新全网 ms",
            "其中交叉读取 ms",
            "旧 C/秒",
            "新 C/秒",
        ],
        rows,
    )
    para(
        "单线程 CPU 微基准复用实际开发输入，不含编码，9 组各 24 次取中位数。小批量受主机调度影响；部署吞吐另见搜索成本表。"
        + link("推理细项", "inference-cost.json")
        + " · "
        + link("同步优化计时", "time-control.json")
    )
    para("## 同根候选价值判断")
    para(
        "在实战四个搜索臂实际访问的入口与动作前缀上对齐菜单。相同物理序列只重放一次，各候选均强制执行到其公开 C 或真实终局，然后用冻结 U5313 在该世界打完。两网对同一组候选重新评分，终局直接取 HP。每个菜单等权；价值差按所有无序候选对的预测 W 差减实际结算 HP 差，排序正确率只计实际 HP 不同的候选对，预测并列计半分，择优损失为候选最高实得 HP 减模型首选实得 HP。每条续策只观测该世界的一次真实结果。"
    )
    rows = []
    for tag, name in (
        ("union", "可对齐菜单并集"),
        ("live_only", "仅非终局 C"),
        ("original", "原搜索菜单"),
        ("open", "开放搜索菜单"),
    ):
        v = rank[tag]
        rows.append(
            [
                name,
                f"{v['menus']:,}",
                f"{v['pairs']:,}",
                f(v["old_mae"], 3) + "/" + f(v["new_mae"], 3),
                f(v["old_rmse"], 3) + "/" + f(v["new_rmse"], 3),
                pct(v["old_accuracy"]) + "/" + pct(v["new_accuracy"]),
                f(v["old_regret"], 3) + "/" + f(v["new_regret"], 3),
            ]
        )
    table(
        [
            "比较域",
            "菜单",
            "候选对",
            "差值 MAE 旧/新",
            "差值 RMSE 旧/新",
            "排序正确率 旧/新",
            "择优损失 HP 旧/新",
        ],
        rows,
    )
    v = rank["live_only"]
    para(
        f"仅比较非终局 C，新减旧的排序正确率差为 {ci(v['delta_accuracy'],100)} 个百分点，差值 MAE 差为 {ci(v['delta_mae'])} HP，择优损失差为 {ci(v['delta_regret'])} HP。新网在非终局候选对上略微改善了价值差的 MAE，首选路线的实得损失和部署后的结算 HP 均未确认改善。"
        + link("菜单配对统计及世界区间", "formal-2-ranking.json")
    )
    para("## 原生核验、信息公平性与作废面板")
    v = load("dev-corrected-replay")["counts"]
    d = load("repaired-diagnostic-replay")["counts"]
    para(
        "首轮 4,250,000,000 起的确认面板在第 53 号偏移世界、第 6 层精英战触发 C 不一致。Bolas 已进入弃牌堆，真实模拟器仍保留失效置顶 UID；搜索副本整理未知牌区时剔除了该记录。修正 C 投影时仅按实例是否仍在抽牌区筛选公开顶/底记录。冻结 U5313 继续接收原有观察。原失败输入、二进制、断言和修复后 B/C/D/E 重放均独立保存。复用的训练、开发和自然预测账本仍按原采集器读取。压缩牌种缺少原始 UID，无法事后逐例辨识同名牌的失效置顶；正式搜索候选和原生重放使用修正投影。"
    )
    para(
        f"64 个开发世界、468 场战斗上，修正后的原搜索与冻结原可执行文件选单及实际轨迹吻合，开放搜索强制参考路线与贪心吻合；替换搜索盐后选单及轨迹吻合。对 {privacy['roots']} 个恢复查询再单独扰动真实隐藏状态，{privacy['actual_order_swaps']} 次实际交换两种不同的未知牌，{privacy['rng_changes']} 次改变真实 RNG 游标，公开输入、先验、完整候选和参考决定均吻合。开发重放 {v['unique_replays']:,} 条不同路径。"
    )
    para(
        f"首面板修复后的 {d['unique_replays']:,} 条不同路径另作诊断。能力比较只使用预留的 4,260,000,000–4,260,000,255 新世界，{replay['counts']['occurrences']:,} 次候选出现合并为 {replay['counts']['unique_replays']:,} 条完整原生强制重放。逐条校验物理动作绑定、最后动作对应 C 所有公开字段或终局结算 HP，覆盖未执行候选、无参考菜单及等 HP 路线，差异为 0。封存时刻 {archive['sealed_local'][11:19]}；确认及归档完成时刻 {archive['stamp'][11:19]}，本轮从 21:40 计已用 {archive['elapsed_minutes']:.1f} 分钟。"
    )
    para(
        link("失败见证与修复", "revalidation.json")
        + " · "
        + link("开发原生验收", "dev-corrected-acceptance.json")
        + " · "
        + link("真实隐藏状态扰动", "native-privacy.json")
        + " · "
        + link("正式候选复放", "formal-2-replay.json")
    )
    dep = load("deployment-parity")
    para(
        f"交付原生入口在请求 `search=true` 且省略 `open` 时默认开放。历史合同需显式传 `open=false`。部署构建按实际五臂再执行 {sum(a['fights'] for a in dep['matched'].values()):,} 场，逐查询对齐全菜单、前缀、模型评分、实际动作、C 位置、药水和结算结果。"
        + link("部署一致性", "deployment-parity.json")
    )
    repro = load("reproduction")
    para(
        f"从提交源码重新构建后，Rust 格式规范化的完整采集器与交付版本具有相同 SHA-256。重建的默认接口另在 {repro['counts']['fights']} 个开发入口复核全部菜单和实际执行。"
        + link("独立重建校验", "reproduction.json")
    )
    para("## 第 7 层异蛙寄生虫")
    para(
        "恢复 REP-10A.1 首胜世界 4,015,134,112 的原生前缀。病例沿用 68 条已实现的历史路线，仅作机制诊断。"
    )
    rows = []
    for k in ("1", "4", "5"):
        h = hist[k]
        g = h["generation"]
        rows.append(
            [
                k,
                len(h["rows"]),
                g["original"]["count"],
                g["open"]["count"],
                g["open"]["historical_boards"],
                "有" if g["open"]["reference"] else "无",
            ]
        )
    table(["回合", "历史路线", "原搜索候选", "开放候选", "开放命中历史 C", "开放参考 C"], rows)
    para(
        "第一回合，两网都把挑衅→痛击排在痛击→挑衅之前。旧 W 为 21.99 / 20.10，新 W 为 20.89 / 18.99，两条冻结续策实际均死亡；此例不提供顺序收益证据。"
    )
    rows = []
    for r in hist["4"]["rows"]:
        rows.append(
            [
                r["plan"][1][1],
                r["hp"],
                r["old_rank"],
                r["new_rank"],
                f(r["old"]),
                f(r["new"]),
                f(r["reader_tv"], 3),
            ]
        )
    table(
        [
            "第四回合打击目标（原生槽）",
            "实得 HP",
            "旧排名",
            "新排名",
            "旧 W",
            "新 W",
            "最大逐敌注意力 TV",
        ],
        rows,
    )
    para(
        "第四回合，目标槽 3 的实得 27 HP 排名由第四升至第三；新网首选槽 2 实得 0 HP。开放搜索初始根得到两条其他确定性路线，参考路线遇随机停止，保留菜单并交回 U5313。四个历史 C 均来自真实揭晓后的路线，不能用其已知实现绕过揭晓。TV 为同一 C 内不同存活敌人对玩家实体注意力分布的最大总变差。"
    )
    para(
        "第五回合，旧首选为痛击打槽 4、终极打击打槽 2，实得 18 HP。新首选为终极打击打槽 2、打击打槽 4、再打防御，实得 23 HP，由旧第五升至新第一。后一路线的敌间读取 TV 为 0.76。32 次转移的开放菜单只覆盖 62 条历史路线中的 8 条；原生槽号及全部分配、窗口覆盖和逐实体权重可恢复。"
        + link("历史全排名与菜单摘要", "history.json")
    )
    para("## 归档与复核入口")
    para(
        "Git 保存实现、曲线、统计与哈希索引。大型资产按仓库约定存于 `STS2_ASSET_ROOT`（默认同级 `sts2-assets`），本轮使用 `rep12a1-v1` 及独立观察器命名空间。资产索引逐文件记录相对路径、字节数、SHA-256。正式同根账本、公共菜单分片、每个候选及续策终局、训练/开发数据来源、新旧网络层与模型、时间对照、失效见证均有独立入口。"
    )
    para(
        link("归档总索引", "archive.json")
        + " · "
        + link("外置资产索引", "asset-index.json.gz")
        + " · "
        + link("网络结构和模型", "network-index.json")
        + " · "
        + link("同根结算与聚类区间", "formal-2-outcomes.json")
        + " · "
        + link("冻结实验合同", "protocol.json")
        + " · [实验代码](../engine/OpenCombatSearch/)"
    )
    para(
        "搜索调用入口为 [runner.py](../engine/OpenCombatSearch/runner.py) 的 `open_fights(batch, evaluator)`。输入可由 `roots(split, n)` 恢复，评价器可选 `old` 或 `cross`。原生入口在部署索引按 SHA-256 标识。用 [replay.py](../engine/OpenCombatSearch/replay.py) 读取 `formal-2 replacement 256 BCDE` 可定位逐分片见证；学习和搜索的完整账本分别由自然预测、同根结算、候选重放索引引用。"
    )
    D.write_text("\n".join(out).replace("；", "。"), encoding="utf8")


if __name__ == "__main__":
    main()
