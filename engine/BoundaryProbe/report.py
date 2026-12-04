"""Publish only independently replayed units, with manifests for local bulk receipts."""
from paths import *
from statistics import mean
from collections import Counter
import math
DOC=REPO/"docs/m1-rep-12c-results.md"
def pct(v):return f"{100*v:.2f}%"
def ci(v,factor=1):
    return f"{v['mean']*factor:+.3f} [{v['ci95'][0]*factor:+.3f}, {v['ci95'][1]*factor:+.3f}]"
def ratio(c,k,d):return c.get(k,0)/max(1,c.get(d,0))
def plan_text(actions):
    names={"Bash":"痛击","UltimateStrike":"究极打击","DefendIronclad":"防御","StrikeIronclad":"打击","EndTurn":"结束回合"}
    return " → ".join(names.get(card,card)+(f"（敌 {target}）" if target is not None else "") for card,target in actions)
def make():
    dev=read(OUT/"dev-metrics.json");seal=read(OUT/"formal-seal.json")
    q=read(OUT/"native-gate.json");battle=read(OUT/"formal-battle-metrics.json")
    case=read(OUT/"historical-case.json");cases=read(OUT/"natural-cases.json");ranks=read(OUT/"forced-rank-diagnostic.json")
    errors=read(OUT/"realized-boundary-errors.json");runs=read(OUT/"formal-run-metrics.json") if (OUT/"formal-run-metrics.json").exists() else None
    a=seal["alpha"];pair=battle["pairs"]["B-A"]["all"];rel="../experiments/m1-rep-12c/"
    link=lambda f,label:f"[{label}]({rel}{f})"
    lines=["# REP-12C　廉价跨回合预演与边界价值修正","",
        f"在铁甲战士 A10 第一幕，开发面板预选 α={a}。在 {battle['source_worlds']} 个新世界的 {battle['matched']:,} 个共同已决战斗入口上，加入单牌预演后，结算 HP 差为 **{ci(pair['hp'])}**。"+
        (f"在 {runs['matched']:,} 个共同新世界，从开局起执行各自策略，第一幕通过率差为 **{ci(runs['pairs']['B-A']['all']['clear'],100)} 个百分点**。" if runs else "完整自然跑局见本报告的验收记录。"),
        "","## 预演合同与信息边界","",
        "冻结 REP-12A.1 默认开放搜索、U5313、262,144 场规模的旧 C 评价器、B-XL@32000 和 REP-5 局外决策。K1、组合 Actor、缓存和第一代经验按原身份保留。此次没有训练或新增训练标签。正式比较的 A、B 均使用每次查询 32 次原生搜索转移，H 使用 64 次。", "",
        "C 位于敌方回合完成、下个玩家回合启动前。对每条不同非终局候选，在独立克隆中运行原生回合开始钩子，取得抽牌数、保留手牌与公开置顶、置底和牌堆多重集。正常回合搜索先按原合同屏蔽隐藏顺序和 RNG。预演再阻断未知抽牌和原生随机调用。中止或无法定价时使用明示回退。真实胜负终局原样取真实结算 HP。","",
        "每个 C 最多选 4 种公开卡牌和 8 个单牌目标分支，另有不出牌的基准。优先公开确定可得的牌，其次按牌面伤害与格挡的较大值、数量、稳定的公开卡牌描述排序。各牌轮流分配目标预算。原生合法性决定可打性，条件试打只加入当前选定的一张牌。没有按预测值追加预算。","",
        "模型对原始 C 输出 W=当前 HP−预测剩余净战损。能够确定完成的单牌在克隆内结算到下一个 C，再调用同一冻结网络；核心层的模拟胜利使用进入跑局胜利治疗前的 HP。敌方随机揭晓或待选阻断时，根据出牌后尚存敌人的公开攻击和玩家格挡近似扣血，后续意图标为缺失，未定价的攻击退回 W。保留牌、抽牌触发、回复、能力递减和敌方行动可能使近似输入偏离真实 C。","",
        "设未知牌堆有 N 张，本轮抽 n 张，较高估值牌占 K 张，其全部缺席概率为 C(N−K,n)/C(N,n)。跨堆时再乘弃牌洗回池的缺席概率。必得牌缺席概率为零。按单牌估值从高到低累计首次覆盖的概率质量，未覆盖质量落在不出牌估值。没有模拟的牌型仅按不出牌机会处理，失败的合法分支取原始 W。相同条件的组合概率、公开攻击计算与相同后继的网络计算可以复用。","",
        "比较值为 (1−α)W+αW_probe，单位均为预计战斗结算 HP。所有近似结果沿独立评分通道传递，真实执行队列仅接受原生候选的物理动作。真实见证和重放结算独立于近似通道。"+
        link("protocol.json","概率、预算与冻结资产")+" · "+link("formal-seal.json","正式封存"),"",
        "## 工程验收与开发消融","",
        f"冻结二进制与预演开启、α=0 的实现逐场核对了 {q['fights']} 场、{q['menu_parity']} 个完整菜单，实际动作、边界、结算与候选一致。{q['hidden']['roots']} 个可比较入口逐个扰动 RNG 和未知牌序，其中 {q['hidden']['order_actually_swappable']} 个有可交换的牌。全部公开菜单、预演包、排序与实际选择一致。无放回概率另经 {read(OUT/'probability-check.json')['enumerated_cases']} 个小规模穷举例核对。"+link("native-gate.json","公平性与执行核验"),"",
        "| 开发配置 | 战斗 | 结算 HP | 死亡率 | 相对原始 HP 差与世界聚类 95% 区间 |","|---|---:|---:|---:|---:|"]
    for k,v in dev["arms"].items():
        r=v["metrics"]["all"];delta=ci(dev["pairs"][k+"-A"]["all"]["hp"]) if k!="A" else "参照"
        lines.append(f"| {k} | {r['n']} | {r['hp']:.3f} | {pct(r['death_rate'])} | {delta} |")
    lines+=["",f"开发使用 48 个世界，按已登记的实际结算 HP 规则预选正系数，同表保留 α=0 与较高常规搜索预算 H。开发选点受抽样误差影响。"+link("dev-metrics.json","开发消融与成本"),"",
        "## 独立同根战斗","",
        "| 策略 | 胜 / 死 | 结算 HP | 平均净战损 | 死亡率 | 饮药/场 |","|---|---:|---:|---:|---:|---:|"]
    for k,v in battle["arms"].items():
        r=v["metrics"]["all"];lines.append(f"| {k} | {r['wins']} / {r['deaths']} | {r['hp']:.3f} | {r['loss']:.3f} | {pct(r['death_rate'])} | {r['potions']:.3f} |")
    lines+=["","| B 相对 A | 战斗 | 结算 HP 差与 95% 区间 | 胜率差，百分点 | 救回 / 新增死亡 |","|---|---:|---:|---:|---:|"]
    for k,r in battle["pairs"]["B-A"].items():
        lines.append(f"| {k} | {r['hp']['n']} | {ci(r['hp'])} | {ci(r['win'],100)} | {r['rescues']} / {r['extra_deaths']} |")
    lines+=["",f"同根 H 相对 A 的 HP 差为 {ci(battle['pairs']['H-A']['all']['hp'])}，H 相对 B 为 {ci(battle['pairs']['H-B']['all']['hp'])}。所有实际路线在冻结原生程序强制重放。从同一来源世界整簇配对重抽 3,000 次。"+link("formal-battle-metrics.json","完整单场与成本账本"),"",
        "## 完整第一幕",""]
    if runs:
        lines+= [f"选模后封存 {seal['run_worlds']:,} 个共同世界；实际纳入连续的 {runs['matched']:,} 个世界。先导实测每对世界 {seal['measured_paired_seconds_per_world']:.2f} 秒，规模依据剩余墙钟、独立战斗及归档预留事前确定。两个策略均实际执行冻结局外合同。","",
          "| 策略 | 通过 / 世界 | 通过率 | Boss 到达 | 条件击破 | 进 Boss HP | 精英击破/世界 | 净战损/世界 | 饮药/世界 |","|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for k,v in runs["arms"].items():
            r=v["metrics"]["all"];lines.append(f"| {k} | {r['clear']} / {r['n']} | {pct(r['clear_rate'])} | {pct(r['boss_rate'])} | {pct(r['conditional'])} | {r['boss_hp']:.2f} | {r['elites']:.3f} | {r['loss']:.2f} | {r['potions']:.3f} |")
        w=runs["pairs"]["B-A"]["all"];lines+=["",f"B 相对 A 的第一幕通过率差为 {ci(w['clear'],100)} 个百分点。B 在 A 死亡的世界中通过 {w['rescues']} 个，在 A 通过的世界中新增死亡 {w['extra_deaths']} 个。Boss 到达率差为 {ci(w['reached'],100)} 个百分点，平均饮药差为 {ci(w['potions'])}。分母为全部登记并完成重放的共同世界。"+link("formal-run-metrics.json","逐臂及配对账本")]
    else:lines+=["本轮独立整幕确认未完成。"+link("formal-seal.json","预选与资源分配记录")]
    lines+=["","## 候选排序、近似偏差与覆盖","",
        f"在开发世界中，每世界最多取一个可部署且已获得预演信息的菜单，均匀取至多四个物理候选，从相同自然前缀强制执行，再用冻结 U5313 真实续行。共 {ranks['menus']} 个菜单。这些分叉只用于诊断，单次实际续行包含随机波动。","",
        "| 分数 | 有差异候选对命中 | 价值差 MAE | 菜单平均后悔 HP | 估计减实际 HP |","|---|---:|---:|---:|---:|"]
    for k,r in ranks["scores"].items():
        lines.append(f"| {k} | {pct(r['accuracy'])} | {r['gap_mae']:.3f} | {r['regret']:.3f} | {r['bias']:+.3f} |")
    formal_rank=read(OUT/"formal-rank-diagnostic.json")
    raw_rank=formal_rank["scores"]["raw"];fixed_rank=formal_rank["scores"]["corrected"]
    lines+=["",f"在独立单场面板沿用相同的菜单抽样规则做补充复核。{formal_rank['menus']} 个世界各贡献一个菜单，{raw_rank['non_tied']} 对候选具有不同的实际续行 HP。原始与修正的方向命中率分别为 {pct(raw_rank['accuracy'])}、{pct(fixed_rank['accuracy'])}，菜单后悔值分别为 {raw_rank['regret']:.3f}、{fixed_rank['regret']:.3f} HP。两个排序诊断均只覆盖有可比较菜单的入口。"+link("formal-rank-diagnostic.json","独立候选与真实续行")]
    lines+=["",link("forced-rank-diagnostic.json","分叉动作、真实结算和逐候选评分"),"",
            "| 独立实际到达的非终局 C | 数量 | 偏差 HP | MAE | 非正 HP 估计 | 实际死亡 | 存活却估为非正 |","|---|---:|---:|---:|---:|---:|---:|"]
    for k,r in errors["formal-battle"].items():
        lines.append(f"| {k} | {r['n']} | {r['bias']:+.3f} | {r['mae']:.3f} | {r['nonpositive']} | {r['actual_dead']} | {r['false_nonpositive']} |")
    bcost=battle["arms"]["B"]["cost"]
    if (OUT/"diagnostic-paired-intervals.json").exists():
        ints=read(OUT/"diagnostic-paired-intervals.json");cal=ints["realized_B"];rank=ints["development_branches"]
        lines+=["",f"在相同实际边界上，纯预演相对最终 HP 的偏差为 {ci(cal['probe_bias'])}。插值后的绝对误差相对原始 W 改变 {ci(cal['corrected_minus_raw_absolute_error'])} HP。非正 HP 是标量估值的诊断指标。开发候选方向命中率改变 {ci(rank['direction_change'],100)} 个百分点，菜单后悔值改变 {ci(rank['regret_change'])} HP。"+link("diagnostic-paired-intervals.json","按来源世界配对的诊断区间")]
    lines+=["",f"单场 B 臂共有 {bcost.get('live',0):,} 个非终局 C，其中 {bcost.get('probed',0):,} 个完成启动。每个非终局 C 平均实际尝试 {ratio(bcost,'attempts','live'):.2f} 个卡牌目标。单牌后继相对原始 C 的平均 HP 位移 {ratio(bcost,'shift_hp','shift_pairs'):+.2f}。{bcost.get('reordered',0):,} 个评分菜单的顺序发生变化，{bcost.get('deployed',0):,} 个可部署菜单中有 {bcost.get('changes',0):,} 次实际改选。原搜索仍可能因随机揭晓或缺少参考路线而没有可部署比较。"+link("realized-boundary-errors.json","实际到达边界的误差"),"",
            "## 历史病例与自然机制诊断","",
            "复原种子 4015134112 的第 7 层异蛙寄生虫。每条历史路线均核对相同真实 C 与原 U5313 续行结算。以下系数沿用独立开发选择。","",
            "| 第四回合打击目标 | 原始 W | W_probe | 修正 W | 修正排名 | 真实续行 HP |","|---|---:|---:|---:|---:|"]
    for r in case["rows"]:
        if r["turn"]==4:lines.append(f"| {r['plan'][1][1]} | {r['raw']:.3f} | {r['probe']:.3f} | {r['corrected']:.3f} | {r['corrected_rank']} | {r['actual']} |")
    donor=read(OUT/"original-first-win.json")
    lines+=["",f"首胜原始动作带另行逐步重放，共 {donor['turns']} 回合、{len(donor['physical_tape'])} 个物理动作，胜利结算 {donor['settlement']} HP。上表变体从指定方案后改由冻结 U5313 续行。原始路线 {len(donor['boundaries'])} 个实际 C 中有 {donor['naturally_pinned']} 个天然带公开置顶。"+link("original-first-win.json","首胜完整动作与置顶条件诊断")]
    hypothetical=donor.get("conditional_top_with_uncertainty")
    if hypothetical:
        defensive=next((g for g in hypothetical["conditional"] if g["card"]=="DefendIronclad"),None)
        if defensive:
            lines+=["",f"仅作公开信息条件分析，在第 {hypothetical['next_round']} 回合、已公告 {hypothetical['incoming']} 点攻击的 C，防御的无条件可得概率为 {pct(defensive['previous_p'])}。固定单牌效果，假设公开得知它置顶，W_probe 从 {hypothetical['unconditioned']:.3f} 变为 {defensive['probe']:.3f}。此条件是独立构造的近似场景。"]
    t4=[r for r in case["rows"] if r["turn"]==4]
    if all(abs(r["raw"]-r["probe"])<1e-6 for r in t4):
        lines+=["","四条路线的 W_probe 都回到原分。八次卡牌目标预算只给究极打击覆盖了目标 1、2、3。前三种伤害分配中，预演分别反映了对应低血敌人被击倒，第四种分配的目标 4 没有轮到试打。必得打击还有未试目标，其回退值取原始 W；一次只出一张牌的已定价分支均未超过这个值，最终期望最大值因而没有区分这四种准备。"]
    fifth=[r for r in case["rows"] if r["turn"]==5];saw=[(r,g) for r in case["rows"] for g in r["groups"] if g["card"]=="UltimateStrike"]
    lines+=["",f"第五回合实际核对 {len(fifth)} 种组合和目标分配；修正前后有 {sum(r['raw_rank']!=r['corrected_rank'] for r in fifth)} 条路线的排名变化。以下列举同一回合的不同准备路线。","",
            "| 第五回合计划 | 易伤状态（敌方顺序） | 原始 W | 修正 W | 排名变化 | 实际 HP |","|---|---|---:|---:|---|---:|"]
    reps={}
    for r in sorted(fifth,key=lambda x:-x["corrected"]):reps.setdefault(tuple(x[0] for x in r["plan"]),r)
    for r in reps.values():
        vuln=[dict(p).get("Vulnerable",0) for p in r["enemy_powers"]]
        lines.append(f"| {plan_text(r['plan'])} | {vuln} | {r['raw']:.2f} | {r['corrected']:.2f} | {r['raw_rank']} → {r['corrected_rank']} | {r['actual']} |")
    lethal=[(r,g,t) for r,g in saw for t in g["targets"] if t["method"]=="core_terminal" and t["approx_ending_hp"] and t["approx_ending_hp"]>0]
    knocked=[(r,g,t) for r,g in saw for t in g["targets"] if t["target"] is not None and t["after_enemy_hp"] is not None and len(t["after_enemy_hp"])==len(r["enemy_hp"]) and t["target"]<len(r["enemy_hp"]) and r["enemy_hp"][t["target"]]>0 and t["after_enemy_hp"][t["target"]]<=0]
    lines+=["",f"历史菜单中 {len(saw)} 个 C 的预演纳入究极打击，{len(knocked)} 个目标分支的可比结算投影将原来存活的所选敌人降到零 HP，{len(lethal)} 个分支得到整场模拟胜利。前者还可能含简化回合中的被动效果。牌的可得概率与所有目标估值均已保存。"+link("historical-case.json","全部历史案例及目标明细"),"",
            "| 自然开发病例 | 世界 / 层 | 公开置顶 | 敌方公开攻击 | 不出牌估值 | 原始 W | 修正 W |","|---|---|---|---:|---:|---:|---:|"]
    for k,r in cases["rows"].items():
        lines.append(f"| {k} | {r['world']} / {r['floor']} | {r['top']} | {r['incoming']} | {r['pass_value']} | {r['raw']:.2f} | {r['corrected']:.2f} |")
    top=cases["rows"].get("top_under_attack")
    if top:
        gs=[g for g in top["groups"] if g["card"] in top["top"]]
        lines+=["",f"高攻击病例中，公开来袭合计 {top['incoming']}。计入预演的置顶牌及实际可用概率为 {[(g['card'],round(g['p'],3)) for g in gs]}。"+
                (f"固定单牌效果，仅把已知顶牌放回未知池，W_probe 从 {top['probe']:.3f} 变为 {top['released_top_probe']:.3f} HP。" if top["released_top_probe"] is not None else "该状态不满足只释放一张顶牌确定性的附加配对条件。")]
    extra=OUT/"mechanism-examples.json"
    if extra.exists():
        examples=read(extra)["cases"]
        for k,label in [("retain_power","保留手牌"),("ongoing_growth","持续成长"),("deferred_block","下回合获得格挡")]:
            if k in examples:
                r=examples[k];lines+=["",f"{label}病例位于世界 {r['world']} 第 {r['floor']} 层，公开能力为 {r['powers']}，C 边界手牌为 {r['retained']}。原始 W 为 {r['raw']:.2f}，W_probe 为 {r['probe']:.2f}。"]
        if "block_prevents_damage" in examples:
            r=examples["block_prevents_damage"];proof=r["witness"]
            lines+=["",f"未来防御实例位于世界 {r['world']} 第 {r['floor']} 层，公开来袭 {r['incoming']}。在相同的 {proof['method']} 结算口径下，不出牌后继为 {proof['pass_hp']} HP，使用 {proof['card']} 后为 {proof['card_hp']} HP。"+link(extra.name,"自然机制分支及复现前缀")]
    lines+=["",link("natural-cases.json","置顶、保留、持续效果和防御病例的卡牌概率与目标"),"",
            "## 计算成本与结论","",
            "| 面板 / 臂 | 原搜索转移 | 预演转移 | 单牌目标尝试 | 预演前向批 / 行 | 后继复用 | 公开攻击复用 | 概率命中 / 未命中 | 模拟与评分工时秒 | 原生核验工时秒 |","|---|---:|---:|---:|---:|---:|---:|---|---:|---:|"]
    for res in [battle,*([runs] if runs else [])]:
        for k,v in res["arms"].items():
            c=v["cost"];t=v["clock"];lines.append(f"| {res['stage']} / {k} | {c.get('search_steps',0):,} | {c.get('transitions',0):,} | {c.get('attempts',0):,} | {c.get('probe_forward',0):,} / {c.get('probe_rows',0):,} | {c.get('successor_cache_hits',0):,} | {c.get('shared_attack_hits',0):,} | {c.get('probability_hits',0):,} / {c.get('probability_misses',0):,} | {t['seconds']:.1f} | {t['audit_seconds']:.1f} |")
    lines+=["","| 面板 / 臂 | 含执行、评分、核验与归档的端到端墙钟秒 | 作业 CPU 秒 |","|---|---:|---:|"]
    for res in [battle,*([runs] if runs else [])]:
        for k,v in res["arms"].items():
            t=v["clock"]
            if "wall_s" in t:lines.append(f"| {res['stage']} / {k} | {t['wall_s']:.1f} | {t['cpu_s']:.1f} |")
    if (OUT/"near-cost-control.json").exists():
        nc=read(OUT/"near-cost-control.json")
        lines+=["",f"附加近成本对照根据开发耗时选用 {nc['config']['limit']} 次原生转移。在封存的前 16 个世界、{nc['pairs']} 个入口上，其执行评分工时为预演的 {nc['cost_ratio']:.2f} 倍，结算 HP 相对预演为 {ci(nc['delta_HP'])}。"+link("near-cost-control.json","近成本面板")]
    lines+=["",f"独立单场 B 有 {bcost['queries']:,} 次原生搜索查询，其中 {bcost.get('empty',0):,} 次为空菜单。组合概率及最大值归约占评分时间 {pct(ratio(bcost,'probability_ns','score_ns'))}。表中的工时为分片实测秒之和，两个工作器的工作时间可能重叠。端到端墙钟包括核验和写盘。",""]
    support=pair["hp"]["ci95"][0]>0 and runs and runs["pairs"]["B-A"]["all"]["clear"]["ci95"][0]>0
    if support:lines.append("本域的独立单场和整幕确认均支持保留带预演策略作为能力挑战者。")
    elif runs and runs["pairs"]["B-A"]["all"]["clear"]["ci95"][0]>0:lines.append("完整第一幕有独立通过率收益，单场 HP 未见相应改善。保留带预演策略作整幕挑战者，继续以 12A.1 开放搜索作正式共同对照。")
    else:lines.append("正式基线继续采用 12A.1 开放搜索＋旧大规模 C 评价器。保留本轮预演实现和预选系数作为研究资产。")
    diagnostic=errors["formal-battle"];bclock=battle["arms"]["B"]["clock"];aclock=battle["arms"]["A"]["clock"]
    lines+=["",f"纯单牌续法在实际到达的 C 上平均低估结算 {abs(diagnostic['probe']['bias']):.2f} HP。α={a} 插值后，MAE 从 {diagnostic['raw']['mae']:.2f} 变为 {diagnostic['corrected']['mae']:.2f}。这分别量化了简化续法和最终修正的误差。部署覆盖方面，评分改变了 {bcost.get('changes',0)} 个真实菜单的选择。计算方面，同一单场面板的 B 端到端墙钟为 A 的 {bclock['wall_s']/aclock['wall_s']:.2f} 倍，64 转移原始搜索相对预演的结算 HP 差为 {ci(battle['pairs']['H-B']['all']['hp'])}。"]
    if (OUT/"compute-ledger.json").exists():
        ledger=read(OUT/"compute-ledger.json");elapsed=(ledger["shutdown"]["epoch"]-ledger["start"])/60
        lines+=["",f"墙钟上限 120 分钟，研究任务树在第 {elapsed:.1f} 分钟排空。初期任务树设置 8% CPU 上限，使用两个能效核心和空闲优先级，模型推理在 CPU 上执行。没有测量声压或风扇转速。首次监督器在读取已退出作业的计数器时出错，已排空旧树并恢复原有分片。正式单场三臂均完成核验后，附加成本对照遇到模块同名导入错误，修复入口后按事前封存身份继续。"]
        switch=ledger.get("performance")
        if switch:
            lines+=["",f"用户随后解除低噪声要求。原树排空时 A/B 已有 {switch['before']['A']}/{switch['before']['B']} 个带原生重放收据的世界；独立宿主按原封存补足剩余分片，启用 {switch['workers']} 个进程、至多 {switch['lanes']} 条并行模拟通道，使用全部可用核心。常规设置重放每臂 4 个切换前世界，核对全部物理动作、候选评分和选择。整幕表包含两段运行，不能直接把混合总耗时解释为单一部署环境的性能。原始收据保留切换时尚未关闭的小批次，其分片工时完整，旧批次的部分墙钟和 CPU 仅在原作业总账内。"+link("performance-switch.json","资源调整、分段耗时与放置一致性")]
            lines+=["","| 资源配置 | 每臂世界数 | A 墙钟秒 | B 墙钟秒 | 每对世界摊销秒 | 研究作业占整机 CPU 容量 |","|---|---:|---:|---:|---:|---:|"]
            capped=switch["quiet_clocks"]
            for label,worlds,aw,bw,cpu in [
                    ("限速",switch["before"]["A"],sum(x[3] for x in capped["A"]["phases"]),sum(x[3] for x in capped["B"]["phases"]),sum(x[4] for v in capped.values() for x in v["phases"])),
                    ("解除限速",switch["arms"]["A"]["worlds"],switch["arms"]["A"]["wall_s"],switch["arms"]["B"]["wall_s"],sum(v["cpu_s"] for v in switch["arms"].values()))]:
                lines.append(f"| {label} | {worlds} | {aw:.2f} | {bw:.2f} | {(aw+bw)/worlds:.3f} | {pct(cpu/((aw+bw)*switch['logical_processors']))} |")
            lines+=["","每对世界摊销耗时按两臂的批次墙钟之和除以共同世界数计算。单个世界的延迟还取决于同时运行的分片。解除限速后 A 先运行，时间包含工作进程和模型的首次加载，B 复用这些进程。CPU 比例为研究作业消耗的 CPU 秒除以墙钟秒与逻辑处理器数的乘积。"]
    lines+=["","单牌条件试打省略同手其他可用牌，简化结算还可能遗漏后续被动和未知意图。候选对排序、实际到达 C 的误差、可部署改选以及相同时间能承担的搜索宽度分别反映这些限制。此次检验只覆盖本报告所列概率、预算和修正合同。","",
        link("deployment.json","原生实现与冻结模型身份")+" · "+link("asset-index.json.gz","候选排序、完整物理动作、分片和失败见证索引")+" · "+link("compute-ledger.json","端到端计算账本")+" · "+link("shutdown.json","任务树停机记录")]
    DOC.write_bytes(("\n".join(lines)+"\n").replace("；","。").encode("utf8"))
if __name__=="__main__":make()

