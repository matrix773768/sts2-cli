"""Mechanism findings from the selected original worlds."""
from review_paths import ARMS,NEW,OLD
from review_text import action,join,table,tr

LABELS=("Boss 救回","Boss 新增死亡","精英明显改善","精英明显恶化","双方失败")


def same_root_stats(data):
    out=[]
    for arm in ARMS:
        w=data["full"][arm]["run"]
        log=w["search_log"]
        scored=[m for m in log if "score_only" in m]
        blocked=sum(any(p["reference"] for p in m["prefixes"]) for m in scored)
        steps=sum(m["stats"]["steps"] for m in log)
        capped=sum(m["stats"]["steps"]==96 for m in log)
        out.append([f"［{data['case']['case']}］",tr("encounters",data["case"]["enc"]),arm,
                    w["steps"],len(log),steps,capped,len(scored),blocked])
    return out


def diagnosis(cases):
    scenes=[s for d in cases for s in d["scenes"]]
    blocked=[s for s in scenes if "score_only" in s["search"] and any(z["reference"] for z in s["search"]["prefixes"])]
    comparable=[s for s in scenes if s["search"]["has_reference"] and "scoring" in s["search"]]
    flips=sum(s["search"]["scoring"]["choice"][OLD]!=s["search"]["scoring"]["choice"][NEW] for s in comparable)
    out=["# REP-12J-REVIEW · 病例选择与机制诊断","",
         "[返回盲读目录](README.md)","",
         "五场来自 12J 两条已完成的 Hard 独立确认账本。对全部 512 个共同入口按世界与入场步配对，"
         "病例只用于事后诊断。强制让五个病例来自不同遭遇会偏向机制覆盖，表中的病例差值不能用来估计群体效果。","",
         "按 Boss 救回、Boss 新增死亡、精英明显改善、精英明显恶化、双方失败的次序选择。精英门槛为结算差至少 10 HP。"
         "各类优先未选遭遇，再取最大绝对结算差，最后按世界和入口步升序打破平局。"
         "双方失败还要求实际动作带不同，且已独立核验的非终局 C 中我方仍活着、敌方剩余总 HP 在 1 至 15 之间，"
         "优先未选遭遇及更低敌方 HP。该筛法只标记可研究现场。",""]
    summary=[]
    for d in cases:
        case=d["case"]
        [a,b]=[d["full"][arm]["verified"]["fight"] for arm in ARMS]
        e=tr("encounters",case["enc"])
        summary.append([LABELS[case["selection"]],case["candidates"],f"[{e}](case-{case['case']}/replay.md)",
                        case["key"][0],f"{a['entry']-a['hp']} / {b['entry']-b['hp']}",f"{b['hp']-a['hp']:+d}",
                        f"{'胜' if a['win'] else '负'} / {'胜' if b['win'] else '负'}",
                        f"{a['potions']} / {b['potions']}",case["first"]])
    out+=table(["选择组","合格入口","遭遇","世界","净战损 O96 / J-B（HP）","J-B 减损（HP）","胜负 O96 / J-B",
                "耗药 O96 / J-B","首次分歧步"],summary)
    out += ["## A · 参考路线与随机屏障","",
            f"在 {len(scenes)} 个关键现场中，{len(blocked)} 个明确记录了 U5313 参考被随机屏障截断，"
            "同时搜索已经拿到至少两个完整候选。两套 C 分数均已返回，冻结部署合同实际走 U5313 首动作。"
            "完整候选存在、参考能否部署和候选质量是三件可分别查验的事。",""]
    for d in cases:
        case=d["case"]
        for s in d["scenes"]:
            if s not in blocked:
                continue
            m=s["search"]
            q=next(p for p in m["prefixes"] if p["reference"])
            path=q["prefix"]+[q["reveal_action"]]
            t=next(t for t in s["traces"] if t["path"]==path)
            a=action(t["steps"][-1]["board"],t["steps"][-1]["action"])
            choices=m["scoring"]["choice"]
            stats=m["stats"]
            deploy=join(f"{arm} 第 {v['step']} 步实际执行 #{v['native']}" for arm,v in s["actual"].items())
            out += [f"- [{tr('encounters',case['enc'])} {s['scene']}](case-{case['case']}/replay.md#{s['scene'].lower()})"
                    f"　参考在{a}处停止。{m['count']} 个完整候选，{stats['steps']}/96 次转移，"
                    f"旧 C 首选 {choices[OLD]}、J-B 首选 {choices[NEW]}。{deploy}。"]
    out += ["","墨影幻灵的战斗专注是未知抽牌屏障，珊瑚群的地狱之刃是非抽牌随机屏障。"
            "异蛙寄生虫一例，两臂原世界都以御血术除掉仅余 6 HP 的主体，随后同一实际揭晓出现四个扭动虫。"
            "本根完整集合包括直接终局死亡，以及防御后过轮到我方 5 HP / 主体 6 HP 的 C。"
            "后者可作为人工续战问题，不能从该 C 分数判断是否救得回来。未部署分支的核验只采用至首个 C 或终局的证据。","","## B · 同根排序与未来可得性","",
            f"有完整参考且发出评分的 {len(comparable)} 个关键现场中，{flips} 个两套 C 的部署首选不同。"
            "其中有的实际首动作仍相同，直到执行先前承诺的后续动作才发生分歧。"
            "这些是按机制挑选的现场，比例不适用于 Hard 面板。","",
            "- [墨影幻灵 S02](case-01/replay.md#s02) 的首次物理分歧发生在已承诺路线内部。"
            "候选 36 和 39 只在先打哪张同名打击的槽位上不同，两个终点均为我方 73 HP、敌方 132 HP，"
            "公开抽牌口径也相同。两套分数各自的胜出优势低于 0.00001 HP。"
            "直到后来的 [S04](case-01/replay.md#s04) 才见到大幅不同的攻防选择，"
            "旧 C 首选 C 为我 47 / 敌 90 HP，J-B 首选为我 37 / 敌 70 HP。整场救回不能归给第一次槽位分歧。",
            "- [瀑布巨兽 S01](case-02/replay.md#s01) 中两组完整路线均到敌方 149 HP，"
            "旧 C 候选 0 到我方 50 HP，J-B 候选 14 到我方 40 HP。"
            "两臂同一步已喝同款癫狂之触，原生探针给这两个候选相同的下一轮公开抽牌分组。"
            "最终倒计时阶段，两臂面对不同轮次的临终反击及不同手牌。O96 用两张跃跃欲试把最终格挡做到 32，"
            "以 29 HP 承受 47 点攻击后获胜。在这个根，20 条完整路线都结算为 20 HP。"
            "J-B 到另一根时以 31 HP 面对 44 点攻击，实际只有 5 格挡。该根 31 次转移内遇到 16 条屏障，"
            "参考的防御、打击、结束回合路线在最后一步受阻，两个评分器都没有完整候选可评。"
            "首次分差不足以归因到药水时机或网络结构。"
            "[O96 临终回合](case-02/replay.md#s03) · [J-B 临终回合](case-02/replay.md#s04)",
            "- [骇鳗 S01](case-03/replay.md#s01) 实际候选中，旧 C 走我 75 / 敌 72 HP，J-B 走我 66 / 敌 76 HP，"
            "但 J-B 最终结算为 63 HP，O96 为 31 HP。下一轮两组都确定抽到 3 张防御、1 张燃烧、1 张进阶之灾。"
            "两组一轮内的可得卡牌集合相同，尖叫阈值的触发时机则不同。O96 当轮把骇鳗打到 72 HP 引发眩晕。"
            "J-B 让它留在 76 HP，到第 4 轮才用痛击触发眩晕。该第 4 轮根的 38 个完整候选中，"
            "两套评分均选出实际部署的同一候选。 [J-B 触发尖叫的回合](case-03/replay.md#s02)",
            "- [鬼祟珊瑚群 S01](case-04/replay.md#s01) 先出现伤害与格挡摘要相同的改选。"
            "到 [S03](case-04/replay.md#s03)，旧 C 首选我 49 / 敌 34 HP，J-B 首选我 54 / 敌 42 HP，"
            "公开未知中段的牌组相同，但所用动作、未用牌和进入弃牌的卡不同。保留牌、洗牌和回合伤害都须随路径重算。",
            "","实现上，现有 C 网络先编码每个实体，引入同组聚合，再将玩家侧归约到 40 维；随后各敌方实体"
            "与同一个 40 维玩家摘要交互。两套权重使用同一架构。本组观察到同一候选上的估值分歧与长程攻防取舍，"
            "尚无法判定这种归约是否丢掉了对决定有用的卡牌组合信息。候选的公开可得性和分数都已保留，"
            "这些实录没有提供所有同根完整候选的配对续战标签。","",
            "多轮牌池计数假设没有干预，并显式标出需要进入洗牌的部分。候选 C 的原生下一轮探针另计保留、"
            "手牌上限和可能的弃牌洗入，个别类型受冻结探针的报告上限约束。"
            "例如战斗专注既可多抽，也可禁止同回合再抽，头槌能把具体弃牌放到已知顶，"
            "劫掠会根据揭晓牌类型继续抽。这些机制会改变可得性，不能把实际揭晓的顺序拿回去给策略用。","",
            "## 计算与原生核验",""]
    out+=table(["编号","遭遇","实跑策略","实跑步数","根数","搜索转移","达 96 上限根",
                "候选只评分根","其中参考受随机屏障阻断"],
                [r for d in cases for r in same_root_stats(d)])
    out += ["本次保留十份按原物理世界恢复的回放。在共同输入上复核每步公开帧、完整菜单及动作，"
            "独立强制重放核对原生 C、HP、胜负及耗药，原策略 C 查询评分摘要与 12J 对应归档匹配。"
            "关键根的完整菜单在有、无原生公开抽牌诊断探针时一致；探针数据从未传给评分器。","",
            "冻结日志对达到预算上限的未完成前沿只记录计数。实际战斗的最后一帧以原生结算为准，"
            "战斗完成时没有另存敌方离场前中间快照。未重新训练、重选模型或评估新确认世界。","",
            "[选择账本（含结果）](selection.json) · [复盘归档与指纹](archive.json) · "
            "[12J 研究合同](../../../docs/m1-rep-12j-research-contract.md) · "
            "[12J 结果](../../../docs/m1-rep-12j-hard-learn-results.md) · "
            "[12H 原生现场](../../m1-rep-12h-night/physical-decision-review.md)"]
    return [s.replace("；","。") for s in out]
