"""Verify persisted work and write the REP-13 research report."""
from datetime import datetime

from analysis_search import summarize_all
from reference_report import add_reference_chapter
from search_study import BASELINE, CLOCK, HERE, OUT, RAW, REPO, open_pin, read, save, sha

OLD_CASES = REPO/"experiments/m1-rep-12j-hard-learn/review"
OLD_WITNESSES = [
    "墨影幻灵的战斗专注阻断完整参考，其他候选仍可评分",
    "瀑布巨兽临终回合的确定性防御路线与后段随机屏障同时出现",
    "骇鳗不同的尖叫触发回合给出不同攻防交换",
    "鬼祟珊瑚群的地狱之刃是非抽牌随机屏障",
    "异蛙寄生虫主体死亡后出现召唤揭晓",
]
METRICS = {
    "A_rank96": "A · D96 内重排序",
    "B_expand256": "B · D96 → D256",
    "B_more512": "B · D256 → D512",
    "B_expand": "B · D96 → D512",
    "C_R": "C · 增加立即随机 R",
    "C_DR_after_R": "C · 再增加前缀随机 DR",
    "C_active": "C · R 与 DR 合计",
    "C_EndTurn": "C · 随机 EndTurn 增量",
    "D_reference_only": "D · 固定 D96，仅解除参考限制",
    "B_at_gate": "B · 同一 B 类根扩大 D96 → D512",
    "B_empty_expansion": "B · C 类扩大确定性覆盖",
    "C_empty_random": "C · C 类增加随机前缀",
    "D_closed": "D · 缺参考时仅开放确定性候选",
    "D_all": "D · 缺参考时开放全部保留候选",
}
ROOMS = {"Ordinary":"普通","Elite":"精英","Boss":"Boss"}
PANELS = {"representative":"代表性","targeted":"定向","reference":"专门 B 类"}


def f(x,digits=2):
    return "—" if x is None else f"{x:,.{digits}f}"


def ci(x, digits=2):
    return "—" if x is None else "["+", ".join(f"{a:+.{digits}f}" for a in x)+"]"


def frac(a,b):
    return "—" if not b else f"{a:,}/{b:,}（{a/b:.1%}）"


def table(header, rows):
    return ["| "+" | ".join(header)+" |","| "+" | ".join(["---"]*len(header))+" |",
            *("| "+" | ".join(map(str,r))+" |" for r in rows),""]


def line_block(lines, header, body):
    if body:
        lines += ["", "### "+header, ""]+body


def coverage(lines, census):
    cv=census["coverage"]
    keys=["Hard","Hard/Elite","Hard/Boss","Natural","Natural/Ordinary","Natural/Elite","Natural/Boss"]
    rows=[]
    for k in keys:
        d=cv.get(k)
        if not d: continue
        n=d["menus"]
        rows.append([k,d["battles"],n,frac(d["cap"],n),frac(d["budget_frontier_menus"],n),
                     f(d["complete_before_native_dedup"]/n),f(d["complete_after_native_dedup"]/n),
                     d["native_duplicates"],frac(d["no_reference"],n),frac(d["score_only"],n),
                     frac(d["zero_candidates"],n),frac(d["actor_fallback"],n)])
    lines += ["## O96 搜索覆盖", "",
              f"开发账本分配 {census['allocated']:,} 场，读取 {census['returned']:,} 场，复现失败 {census['failed']:,} 场。"
              "成功场逐场核对真实动作带、完整 C、结算、评分摘要和候选计数。按面板分别计算。",""]
    lines += table(["面板／房间","场数","菜单","用完 96","存在预算前沿","去重前均值","原生去重后均值","去重项",
                    "缺参考","≥2 完整但只评分","0 候选","实际 Actor 回退"],rows)
    branch=[]
    menus=[]
    for key in ("Hard/Elite","Hard/Boss","Natural/Ordinary","Natural/Elite","Natural/Boss"):
        d=cv.get(key)
        if not d: continue
        n, a = d["menus"],d["attempts"]
        values=lambda g:sum(v for k,v in d.items() if k.startswith(g))
        branch.append([key,a,
                       d.get("branch_stop/unknown_draw",0),d.get("branch_stop/mechanism_rng",0),
                       values("branch_stop/budget"),d["budget_frontiers"],d["pending_visits"],
                       d["frontier_pending"],d["invalid"]])
        g=lambda base,kind:sum(v for k,v in d.items() if k.startswith(base) and f"/{kind}/" in k)
        for class_ in ("card","potion","end_turn","other"):
            names=[("menu_barrier/unknown_draw","immediate"),("menu_barrier/mechanism_rng","immediate"),
                   ("menu_barrier/unknown_draw","later"),("menu_barrier/mechanism_rng","later")]
            counts=[d.get(f"{k}/{class_}/{j}",0) for k,j in names]
            if any(counts):
                menus.append([key,class_,*counts,g("branch_barrier/",class_)])
    line_block(lines,"分支及预算前沿",table(["面板／房间","已尝试分支","未知抽牌","其他 RNG","执行到预算停",
                                             "全部未探索预算前沿","待选访问","可见待选的未探索前沿","无效"],
                                            branch))
    lines += ["已尝试分支包括延伸到 C、终局、随机屏障和其他终止的原生搜索路径。"
              "预算前沿另含尚未执行的队列项及容量截断项。待选只在原生公开 Choice 存在时计数，同一路径可有多次待选访问。",""]
    line_block(lines,"按动作与位置统计随机屏障",table(["面板／房间","动作类别","立即未知抽牌菜单","立即其他 RNG 菜单",
                                                  "后段未知抽牌菜单","后段其他 RNG 菜单","屏障分支总数"],menus))
    ref_rows=[]
    for key in keys:
        d=cv.get(key)
        if not d: continue
        stops={k.rsplit("/",1)[1]:v for k,v in d.items() if k.startswith("reference_stop/")}
        ref_rows.append([key,d.get("deploy/no_reference",0),d.get("deploy/singleton_or_empty",0),
                        stops.get("unknown_draw",0),stops.get("mechanism_rng",0),stops.get("budget",0)+stops.get("budget_pending",0),
                        d.get("pending_root",0),sum(v for k,v in stops.items() if k not in ("unknown_draw","mechanism_rng","budget","budget_pending","C","terminal"))])
    line_block(lines,"实际参考路线与回退",table(["面板／房间","缺参考回退","有参考但单项回退","参考遇未知抽牌",
                                             "参考遇其他 RNG","参考预算截断","根本身为待选","其他参考终止"],ref_rows))
    lines += ["各随机类别的菜单可以重叠。缺参考归因取实际 U5313 参考分支的停止码。候选数不足以证明因果。"
              "账本还按具体遭遇和精确回合切分，未执行候选不推断截断或随机机制。",""]


def build_metrics(lines, summary):
    lines += ["## 固定研究根与候选覆盖", "",
              "代表性根 先在精英和 Boss 各按入口哈希排序，取每场一根，场内按查询哈希选择。"
              "这是等战斗抽样。定向根分别来自缺参考仍有完整候选、立即主动卡牌随机、参考路线后段随机和候选不足。"
              "三种面板分别报告。Natural 用于覆盖审计。所有续战根沿用已打开的开发世界及实际 J-B 物理轨迹。",""]
    lines += table(["阶段","已锁定根","已返回","通过根恢复"],[[k,*[v[x] for x in ("allocated","returned","valid_roots")]]
                                                               for k,v in summary["stages"].items()])
    lines += table(["面板","计划根","实产根"],[[PANELS[k],v,summary["eligible"].get(k,0)]
                                             for k,v in summary["planned"].items()])
    rows=[]
    for panel, groups in summary["candidate"].items():
        n=summary["eligible"].get(panel,0)
        for k,v in groups.items():
            timing=summary["budget_ms"][panel].get(k.lstrip("D"),{})
            rows.append([PANELS[panel],k,frac(v["roots_nonempty"],n),v["raw"],v.get("new","—"),
                         v.get("nested","—"),v["kept"],v.get("aliased","—"),
                         f(timing.get("p50")),f(timing.get("p95"))])
    lines += table(["面板","族","原生非空根","原生路径数","新增路径","嵌套路径数","保留续战",
                    "由真实基线复用","原生计算 P50 ms","P95 ms"],rows)
    rows=[]
    for p,budgets in summary["budget_native"].items():
        for cap,d in budgets.items():
            rows.append([PANELS[p],cap,d["transition_count"],frac(d["at_limit"],d["roots"]),
                         d["completed"],d["native_duplicates"],d["native_rng"],d["budget_frontier"],
                         frac(d["reference"],d["roots"])])
    lines += table(["面板","预算","真实搜索转移","达上限","完整候选","已去重路径","随机屏障分支",
                    "预算前沿","参考完整根"],rows)
    lines += ["三个预算使用相同的 FAST-1 搜索规则。队列容量随预算变化，原生返回集合未必包含较小档位全部路径。"
              "离线 D256 和 D512 逐档并入低预算的完整路径。引擎在各档内按原生精确状态去重。跨档只证明相同物理动作带等价，"
              "非终局按原生状态去重。同一完整公开 C 或相同 HP 都不足以跨路径合并。每一档评分、路径、完整公开 C 和随机前缀身份均按根保留。",
              "",
              "B 类根的 D96 一个不裁，其余 D96 最多续战 5 条备选。D256 和 D512 各最多增加 3 条。保留规则覆盖较高评分、接近参考评分和公开机制与资源差异。"
              "R、DR 和 EndTurn 各最多 2 条，优先覆盖不同屏障类型或立即／后段 EndTurn。"
              "真实部署在无条件物理世界重建并逐动作比对，已有部署候选由基线路线复用。",
              "",
              "每条路线在 8 个共同条件世界选择，在另外 8 个独立共同世界评估。"
              "差异按来源世界重抽 3,000 次，合并精英和 Boss 时固定等权。"
              "同一比较的全部保留候选须通过两个批次的完整核验。分母仍报告符合查询条件的根。"
              "已取得机会指独立均值至少 +1 HP 且本根八次配对单侧 95% 下界大于零。这是描述性比例。",""]
    rows=[]
    for label in ("representative","representative/Elite","representative/Boss","targeted","targeted/Elite","targeted/Boss","reference","reference/Elite","reference/Boss"):
        for key,title in METRICS.items():
            s=summary["comparisons"].get(label+"/"+key)
            if not s: continue
            pretty="/".join([PANELS[label.split("/")[0]],*label.split("/")[1:]])
            rows.append([pretty,title,f"{s['n']}/{s['eligible']}",s.get("available","—"),
                         f(s.get("gain"),3)+" "+ci(s.get("ci"),3),f(s.get("expanded_mean"),3),
                         frac(s.get("positive",0),s["n"]),f"{s.get('rescue','—')} / {s.get('added','—')}",
                         f(100*(s['revised_win']-s['baseline_win'])) if s["n"] else "—",f(s.get("paired_sd"),3)])
    lines += table(["面板","比较","可核验/适用","有新增候选根","独立减损及 95%（HP/根）","有新增时均值",
                    "独立确认机会","救回/新增死亡","胜率差 pp","标签配对 SD"],rows)
    absolute=[]
    for panel in PANELS:
        for comp in ("A_rank96","D_reference_only","B_expand","C_active","C_EndTurn"):
            d=summary["comparisons"].get(panel+"/"+comp)
            if d and d["n"]:
                absolute.append([PANELS[panel],METRICS[comp],d["worlds"],f(d["base_loss"],3),f(d["new_loss"],3),
                                 f"{d['baseline_win']:.1%} / {d['revised_win']:.1%}", f(d["potion"],3)])
    lines += table(["面板","评估","来源世界","原集合净战损 HP/根","新集合净战损 HP/根","原／新胜率",
                    "新增耗药/根"],absolute)
    lines += ["净战损自当前公开根计至实际结算。纯治疗可能得到负战损。",
              "",
              "A 只用冻结基线实际部署完整候选的根。D 只用缺完整参考的根。"
              "B 和 C 各比较两个嵌套池各自只在首批选出的路线。独立批次对已选方案打分，八次采样仍有噪声。"
              "救回与新增死亡按独立条件世界计，不是自然整场新增胜负。根级价值与整场战损不同，结果不构成全局最优上界。",""]


def full_d96_section(lines, full):
    if not full: return
    lines += ["## 正常部署根的完整 D96 复核","",
              "在补充续战前，以冻结根清单和 O96 原始查询锁定补齐目标。"
              "复用已经通过的主批和独立样本，只补原 D96 未续战的路径。条件种子、原胜出路径、后续 O96 与核验器不变。"
              "B 类在主实验本来就保留全部 D96。这里的追加只检验正常部署根上的截取影响。",""]
    lines += table(["面板","锁定根","追加作业已完成根","新增 D96 路径","新增条件续战","独立核验"],
                    [[PANELS[k],a["planned"],a["roots"],a["paths"],a["routes"],a["verified"]]
                     for k,a in full["counts"].items()])
    rows=[]
    for panel in ("representative","representative/Elite","representative/Boss","targeted","targeted/Elite","targeted/Boss"):
        for comp in ("A_rank96","A_capped_same","B_expand","C_active","C_EndTurn"):
            a=full["metrics"].get(panel+"/"+comp)
            if not a: continue
            kind="A · 同一批根，原截取对照" if comp=="A_capped_same" else METRICS[comp]
            rows.append([panel,kind,f"{a['n']}/{a['eligible']}",f(a.get("gain"),3)+" "+ci(a.get("ci"),3),
                         f"{a.get('rescue','—')} / {a.get('added','—')}"])
    if rows:
        lines += table(["面板","复核","完全配对/适用","独立减损 95%（HP/根）","救回／新增死亡"],rows)
    if full["failures"]:
        lines += ["单列失败 "+", ".join(k+" ×"+str(n) for k,n in full["failures"].items())+"。",""]
    lines += ["[补齐计划](../experiments/m1-rep-13-search-0/full-d96-contract.json) · "
              "[完整 D96 追加分片](../experiments/m1-rep-13-search-0/full-d96-index.json.gz)",""]


def observations(lines, stats):
    lines += ["## 条件采样、噪声与实跑成本","",
              "采样在实际物理前缀后、强制候选前发生。沿用 12G 的原生条件世界生成与独立物理复放。"
              "保留公开已知牌顶和牌底、未知多重集、手牌和明牌区，规范化后打乱未知中段，"
              "以预先锁定的样本键重新种下战斗 RNG。各分支经自身原生调用推进，后续决策只接收分支已揭晓的公开状态。C 之后的常规抽牌归入续战。"
              "根在每次采样前后比对完整公开 Board、合法菜单和掩码。"
              "先导用不同的先前隐状态再套同一最终样本键，核对公开揭晓、后续候选摘要和实跑记录。",
              "",
              "条件律限于第一幕单人实际物理战斗，采样不替换地图或战斗外 RNG 合同。"
              "固定敌方状态机及已兑现的机制旗标随根保留。原生没有提供对所有机制 RNG 在历史观测下的后验重建。"
              "遇到无法合法执行、预测边界不符、原生未决或重放不一致，原始记录与统计显式分开。",""]
    lines += table(["面板／房间／候选对","候选对","配对方差 HP²","独立估计方差 HP²","主批至复评差 RMSE HP","非零同号率"],
                    [[k,v["pairs"],f(v["paired_var"]),f(v["independent_var"]),f(v["sample_gap_rmse"]),
                      "—" if v["sign"] is None else f"{v['sign']:.1%}"] for k,v in sorted(stats["noise"].items())])
    rows=[]
    for panel, groups in stats["route_cost"].items():
        for k,v in groups.items():
            rows.append([PANELS[panel],k,v["attempts"],v["verified"],f(v["seconds"]/v["attempts"],3),
                        f(v["c_forward_ns"]/1e9/v["attempts"],3),
                        f(stats["latency"][k]["p50"],3),f(stats["latency"][k]["p95"],3)])
    lines += table(["面板","候选族","实跑","独立核验","续战工作器秒均值","C 前向秒均值","全体 P50 s","P95 s"],rows)
    if stats["failures"]:
        lines += ["失败或未决逐类计数",""] + [f"- {n:,} 条。{kind}" for kind,n in stats["failures"].most_common()]+[""]
    lines += ["## 随机屏障见证",""]
    for kind,c in sorted(stats["cases"].items()):
        b=c["candidate"]["binding"]
        label=b.get("card") or b["action"]
        hand = ["、".join(x["hand"]) for x in c["observation"]]
        before_after = ("；下一次决策时手牌为 " + hand[-1]) if len(hand)>1 else ""
        lines += [f"- {c['enc']}，根 `{c['id']}`，第 {c['turn']} 回合。{kind} 在 {label} 触发。"
                  f"先执行 {c['candidate']['before_reveal']} 个确定动作，含揭晓的前缀为 {c['candidate']['path']}。"
                  f"续策下一次查询位于相对动作 {c['first_research_step']}。揭晓前手牌为 {hand[0]}{before_after}。"]
    lines += ["","原五场人工复盘独立作为机制见证",""]
    known=read(OLD_CASES/"selection.json")["cases"]
    for z,note in zip(known,OLD_WITNESSES,strict=True):
        lines += [f"- {note}。[{z['enc']}](../experiments/m1-rep-12j-hard-learn/review/case-{z['case']}/replay.md)"]
    lines += [""]


def finish():
    from hashlib import sha256
    from build import patch
    from search_study import ASSET
    census=read(OUT/"census.json")
    build=read(OUT/"build.json")
    collector="src/bin/collect.rs"
    source=ASSET/"engine-builds/infra-fast-1/first/compact-source/rep12f-v1"/collector
    assert sha(source)==build["baseline"]["modified"][collector]
    assert sha256(patch(source.read_text("utf8")).encode()).hexdigest()==build["patched"][collector]["sha256"]
    for ref in [build["binary"],*build["patched"].values()]: open_pin(ref)
    assert sha(OUT/"roots.json")==read(OUT/"reference-design.json")["previous"]
    for ref in census["files"]: open_pin(ref)
    for stage in ("smoke","speed"):
        if (OUT/f"{stage}.json").exists():
            for ref in read(OUT/f"{stage}.json")["files"]: open_pin(ref)
    stats=summarize_all()
    save(OUT/"partial-index.json",stats.get("partial",[]))
    save(OUT/"root-pairs.json.gz",stats.pop("indices"))
    if stats.get("full_d96"):
        save(OUT/"full-d96-index.json.gz",stats["full_d96"].pop("refs"))
    save(OUT/"comparisons.json",stats)
    guard={}
    for p in sorted((OUT/"jobs").glob("*.json")):
        j=read(p)
        assert j["active_after"]==0
        guard[p.name]=dict(receipt=sha(p),log=(lambda f:dict(path=f.relative_to(RAW).as_posix(),sha256=sha(f)))(RAW/j["log"]),
                           **{k:j[k] for k in ("module","args","start","stop","exit","peak_mb","cpu","active_after")})
    lines=["# REP-13-SEARCH-0 · 候选覆盖与随机屏障诊断","",
           f"冻结基点 `{CLOCK['base']}`，{BASELINE}，FAST-1 紧凑搜索，v0.113.0 铁甲战士 A10 NoSL 第一幕。"
           "所有反事实使用统一冻结续策。战斗胜利计实际兑现治疗，死亡结算为零。",""]
    intro=["## 主要结论",""]
    for p,label in PANELS.items():
        pairs=[]
        for k in ("A_rank96","D_reference_only","B_expand","C_active","C_EndTurn"):
            z=stats["comparisons"].get(p+"/"+k,{})
            if z.get("n"):
                title = METRICS[k] + ("（截取对照）" if k=="A_rank96" else "")
                pairs.append(f"{title} {f(z['gain'],3)} {ci(z['ci'],3)} HP")
        if pairs:
            intro += [f"- {label}面板的独立复评。"+ "。".join(pairs)+"。"]
    note=OUT/"interpretation.md"
    if note.exists():
        intro += [""]+note.read_text("utf8").strip().splitlines()
    lines += intro+[""]
    coverage(lines,census)
    add_reference_chapter(lines,stats,table,f,frac,ci,PANELS)
    build_metrics(lines,stats)
    full_d96_section(lines,stats.get("full_d96",{}))
    observations(lines,stats)
    now=datetime.now().astimezone()
    elapsed=(now-datetime.fromisoformat(CLOCK["start"])).total_seconds()/60
    lines += ["## 性能及归档","",
              f"北京时间从 {datetime.fromisoformat(CLOCK['start']):%H:%M:%S} 到 {now:%H:%M:%S}，墙钟 {elapsed:.1f} 分钟。"
              f"绝对截止 {datetime.fromisoformat(CLOCK['deadline']):%H:%M:%S}，提前停止生产并留出归档时间。"
              f"已收尾的 {len(guard)} 个 Windows Job 全部活动数为 0。",""]
    run=[]
    for stage in ("smoke","pilot","speed","formal","full_d96"):
        p=OUT/f"{stage}.json"
        if not p.exists(): continue
        d=read(p)
        run.append([stage,d["planned"],d["complete"],d["routes"],d["verified"],f(d["wall"]),f(d["cpu"]),
                    f(d["verified"]/max(d["wall"],.001))])
    lines += table(["阶段","分配根","完成根","续战尝试","核验","墙钟秒","CPU 秒","核验续战/秒"],run)
    lines += table(["Job","墙钟秒","CPU 秒","峰值 Job 内存 MiB"],
                   [[k.rsplit(".",1)[0],f(v["stop"]-v["start"]),f(v["cpu"]),f(v["peak_mb"])] for k,v in guard.items()])
    lines += table(["阶段","完整根","搜索与恢复工作器秒","独立重放工作器秒","整根工作器秒"],
                   [[k,v["roots"],f(v["generation_s"]),f(v["proof_s"]),f(v["whole_s"])] for k,v in stats["phase_cost"].items()])
    fairness=OUT/"pilot-invariance-proofs.json"
    if fairness.exists():
        p=read(fairness)
        lines += [f"独立核验 {len(p['witnesses'])} 条先导不变性见证。未决见证 {sum(p['unavailable'].values())} 条。",
                  "", "[不变性与重放收据](../experiments/m1-rep-13-search-0/pilot-invariance-proofs.json)", ""]
    if (OUT/"parallel-allocation.json").exists():
        lines += ["正式根规模按真实并行先导复验吞吐冻结，额外性能复验标签不进入能力汇总。",
                  "", "[并行调度与预算收据](../experiments/m1-rep-13-search-0/parallel-allocation.json)", ""]
    lines += ["[覆盖账本](../experiments/m1-rep-13-search-0/census.json) · "
              "[固定根](../experiments/m1-rep-13-search-0/roots.json) · [参考机会实验](../experiments/m1-rep-13-search-0/reference-design.json) · "
              "[正式合同](../experiments/m1-rep-13-search-0/formal-contract.json) · "
              "[分层估值](../experiments/m1-rep-13-search-0/comparisons.json) · "
              "[独立重放与配对索引](../experiments/m1-rep-13-search-0/root-pairs.json.gz) · "
              "[完整指纹](../experiments/m1-rep-13-search-0/archive.json)",
              "",
              "冻结原始对照参阅 [12E](m1-rep-12e-results.md)、[12G](m1-rep-12g-results.md)、[12H](m1-rep-12h-night-results.md)、"
              "[12I](m1-rep-12i-hard-results.md)、[TEMP-2A](m1-rep-12-temp-2a-results.md) 和 [TEMP-2C](m1-rep-12-temp-2c-night-results.md)。"]
    report=REPO/"docs/m1-rep-13-search-0-results.md"
    report.write_bytes(("\n".join(lines).replace("；","。").replace("产权","身份")+"\n").encode("utf8"))
    local={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob("*") if p.is_file() and p.name!="archive.json"}
    save(OUT/"archive.json",dict(clock=CLOCK,elapsed_min=elapsed, report=sha(report), jobs=guard, ledger=local,
                                source={p.name:sha(p) for p in HERE.glob("*.py")},
                                sources={p.name:sha(p) for p in [REPO/f"docs/m1-rep-{x}-results.md" for x in
                                ("12e","12g","12h-night","12i-hard","12-temp-2a","12-temp-2c-night")]},
                                hard_identity=census["identity"]))
    print("archive",len(local),"files",len(guard),"jobs",stats["eligible"],flush=True)


if __name__ == "__main__":
    finish()
