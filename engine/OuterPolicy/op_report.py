"""Render the complete OUTER-4 research report from sealed receipts."""
from datetime import datetime
from statistics import median

from op_paths import OUT, REPO, read

REL="../experiments/m1-rep-20-outer-4/"


def optional(name):
    path=OUT/(name+".json")
    return read(path) if path.exists() else None


def number(v,d=3):
    return "—" if v is None else f"{v:,.{d}f}"


def percent(v):
    return "—" if v is None else f"{100*v:.2f}%"


def interval(record,mult=1):
    bounds=record.get("ci")
    if not bounds:
        return "—"
    return f"{mult*record['delta']:+.2f} [{mult*bounds[0]:+.2f}, {mult*bounds[1]:+.2f}]"


def table(lines,headers,rows):
    lines.extend(("","| "+" | ".join(headers)+" |","| "+" | ".join("---" for _ in headers)+" |"))
    for row in rows:
        assert len(row)==len(headers)
        lines.append("| "+" | ".join(map(str,row))+" |")
    lines.append("")


def heading(lines,text):
    lines.extend(("",f"## {text}",""))


def display_play(lines,label,data,role):
    heading(lines,label)
    if data is None:
        lines.append("该面板未形成可用的完整分析。保存的计划、原生证据及已完成阶段见研究索引。")
        return
    lines.append(f"事前分配 {data['assigned']:,} 个世界，原生运行 {data['processed']:,} 个，研究墙钟 {data['play_s']/60:.1f} 分钟。"
                 f" 运行和核验均以共同种子为索引。 [逐臂及配对表]({REL}analysis-{role}.json)")
    table(lines,("配置","过幕／结算","通过率","Boss 抵达率","抵达后击破","技术未决或失败","运行秒／局","额外核验秒／局"),[
        (a,f"{x['clear']}/{x['n_resolved']}",percent(x["means"].get("clear")),percent(x["means"].get("reach")),percent(x["conditional_clear"]),
         x["n_any"]-x["n_resolved"],number(x["means"].get("play_s"),2),number(x["means"].get("proof_s"),2))
        for a,x in data["single"].items()])
    table(lines,("同世界比较","配对数","通过率差 pp [95% 区间]","双方胜","仅前者","仅后者","均失败","抵达率差 pp [95% 区间]"),[
        (name,r["clear"]["n"],interval(r["clear"],100),r["clear"]["both"],r["clear"]["a_only"],r["clear"]["b_only"],
         r["clear"]["neither"],interval(r["reach"],100)) for name,r in data["paired"].items() if "clear" in r])


def behavior(lines,data):
    heading(lines,"路线、构筑与部署代价")
    table(lines,("配置","普通","精英","事件","商店","营火","休息","升级","拿牌率","累积净战损","用药"),[
        (a,*[number(x["means"].get(k),2) for k in ("ordinary","elite","events","shops","camps","rests","upgrades")],
         percent(x["take_rate"]),number(x["means"].get("net_combat_loss"),2),number(x["means"].get("potion_used"),2))
        for a,x in data["single"].items()])
    table(lines,("配置","遗物／局","结局药水","结局金币","死亡楼层分布","Boss HP／上限","Boss 金币","Boss 药水",
                 "唯一终局构筑","消耗／自损世界"),[
        (a,number(x["means"].get("relics"),2),number(x["means"].get("end_potions"),2),number(x["means"].get("end_gold"),2),
         "，".join(f"{k}层 {v}" for k,v in sorted(x["death_floor"].items(),key=lambda y:int(y[0]))),
         number(x["means"].get("boss_hp"),2)+" / "+number(x["means"].get("boss_max_hp"),2),
         number(x["means"].get("boss_gold"),2),number(x["means"].get("boss_potions"),2),x["unique_builds"],
         f"{x['exhaust']} / {x['self_damage']}") for a,x in data["single"].items()])
    effects=[]
    for a,x in data["single"].items():
        sums=x["menu"]
        for k in ("route","card","rest","smith"):
            offers=sums.get(k+"/offers",0)
            if not offers:
                continue
            scored=sums.get(k+"/scored",0)
            outside=sums.get(k+"/outside_scope",0)
            eligible=offers-outside
            effects.append((a,k,offers,eligible,scored,sums.get(k+"/changed",0),number(sums.get(k+"/candidates",0)/offers,2),
                            percent((eligible-scored)/eligible) if eligible else "—",
                            number(sums.get(k+"/scorer_seconds",0)*1000/max(1,eligible),3),
                            number(sums.get(k+"/BV_s",0)*1000/scored,3) if scored and k+"/BV_s" in sums else "—",
                            number(sums.get(k+"/OV_s",sums.get(k+"/OV_and_public_s",0))*1000/scored,3)
                            if scored and (k+"/OV_s" in sums or k+"/OV_and_public_s" in sums) else "—"))
    if effects:
        table(lines,("配置","菜单","请求","接管范围内","评分成功","改选","候选／请求","接管回退","评分毫秒","BV64 毫秒","OV64 毫秒"),effects)
    route=[]
    for name,x in data["single"].items():
        changes=sorted(((k.split("/",1)[1],v) for k,v in x["menu"].items() if k.startswith("route_change/")),
                       key=lambda entry:(-entry[1],entry[0]))
        route.extend((name,direction.replace(" to "," → "),count) for direction,count in changes[:4])
    if route:
        table(lines,("配置","最常见的正式选项房型 → 采用房型","改选次数"),route)
    lines.append("已通过原生核验的整局记录与分歧案例可通过面板证据索引重播。Boss 条件指标和行为分布按各配置的真实访问统计。"
                 "整局运行时间包含冻结战斗和局外推理，额外独立证明单独计时。旧 OV64 的 BV64 计时包含其原有打包，剩余 OV64 计时包含公开图特征。")


def render():
    archive=read(OUT/"archive.json")
    source=read(OUT/"source-lock.json")
    clocks=read(OUT/"clock.json")
    pilot=optional("analysis-pilot")
    screen=optional("analysis-screen")
    confirm=optional("analysis-confirm")
    pair=optional("model-sealed")
    scope=optional("scope-lock")
    selection=optional("screen-selection")
    hist=optional("historical-analysis")
    boss=optional("boss-entries")
    assay=optional("boss-assay-results")
    labels={r:optional("labels-"+r) for r in ("train","dev","confirm")}
    lines=["# REP-20-OUTER-4 · 局外价值学习与原生第一幕确认", "",
           "冻结 v0.113.0 Ironclad A10、B2-NBC、正式 B-XL@32000 与 REP-5。本轮策略从相同自然起点独立展开。"
           " 新 OV64 的训练使用 OUTER-3 BV64-PROGRESS Best@12,288。旧 OV64 继承配套的 OUTER-1 BV64 Best@3,072。"
           f" [任务合同](m1-rep-20-outer-4-contract.md) · [架构](m1-rep-20-outer-4-architecture.md) · [研究资产]({REL}README.md)"]
    heading(lines,"原生接管与信息边界")
    eng=optional("engineering-acceptance")
    candidate=optional("candidate-acceptance")
    if eng:
        identity=eng["identity_worlds"]
        parity=len(eng["formal_parity"])
        old=read(OUT/"sealed-inference-check.json")
        maxerr=max(x["max_normalized_error"] for x in old["rows"])
        lines.append(f"原 OV64 四类菜单相对历史封存预测的最大归一化误差 {maxerr:.2e}。{identity} 个世界的透传动作带与研究入口基线逐值一致。"
                     f"另在 {parity} 个世界对照正式入口，动作、战斗入口、结算与永久牌组一致。按各原生进程的卡牌表还原局部索引。"
                     f" [工程验收]({REL}engineering-acceptance.json) · [历史推理复现]({REL}sealed-inference-check.json)")
        if candidate:
            lines.append(f"另从 {len(candidate['roots'])} 个上游工程菜单独立复演所有候选，共 {sum(r['native_count'] for r in candidate['roots'])} 条，"
                         "包括未选择路线、选牌、Rest/Smith 与具体升级。模型只读取当前构筑、可见投影与公开 DAG。"
                         f" [候选复验]({REL}candidate-acceptance.json)")

    display_play(lines,"阶段 A · 原 OV64 共同开局先导",pilot,"pilot")
    if scope:
        lines.append(f"冻结新版接管范围 `{scope['scope']}`。接管内回退率 {percent(scope['eligible_fallback'])}。"
                     f" [接管规则与锁定]({REL}scope-lock.json)")
    optional_card=optional("analysis-pilot-card")
    if optional_card:
        view=optional_card["single"]
        lines.append(f"对同一批先导世界追加仅选牌接管。OV1-Card 通过 {view['clear']}/{view['n_resolved']}，"
                     f"相对 Official 的配对差 {interval(optional_card['paired']['Official']['clear'],100)} pp。"
                     f" [选牌诊断]({REL}analysis-pilot-card.json)")

    heading(lines,"阶段 B · 历史重标注与血缘")
    table(lines,("历史分区","世界","实际已访问决策","未访问推理候选","运行分钟","实际决策／秒"),[
        (a,lab["ordered_source_worlds"],lab["stats"].get("actual_rows",0),lab["stats"].get("unvisited_candidates",0),
         number(lab["wall_s"]/60,2),number(lab["stats"].get("actual_rows",0)/lab["wall_s"],1)) for a,lab in labels.items() if lab])
    lines.append("保留 OUTER-2 的实际行为概率、真实资源、长程结局和原掩码。Wuppy 对应的历史屏蔽沿用原状。"
                 "本轮重算只读取历史轨迹与冻结 BV64，没有额外原生战斗。逐分片核对旧输入索引、长期标签、生存资源及未访掩码。"
                 f" [分区审计]({REL}source-lock.json)")

    heading(lines,"阶段 C · 匹配学习")
    if pair:
        train=read(OUT/"training-progress.json")
        first=train["history"][0]
        last=train["history"][-1]
        table(lines,("训练臂","Best","共同 Latest","初始／Best／Latest 开发主损失","末次裁剪率"),[
            (arm,v["step"],pair["latest"]," / ".join(number(s,5) for s in (first["dev"][arm]["main"],v["dev_main"],last["dev"][arm]["main"])),
             percent(last["gradient"][arm]["clipped"])) for arm,v in pair["best"].items()])
        table(lines,("共同更新","Direct 训练／开发","Growth 训练／开发","Growth 辅助开发","共同步／秒"),[
            (t["step"],*[number(t["train"][a]["main"],5)+" / "+number(t["dev"][a]["main"],5) for a in ("Direct","Growth")],
             number(t["dev"]["Growth"]["aux"],5),number(t.get("updates_s"),1)) for t in train["history"]])
        rates=[r["updates_s"] for r in train["history"] if "updates_s" in r]
        lines.append(f"固定库存组装和训练合计 {pair['wall_s']/60:.1f} 分钟，共同步吞吐中位数 {median(rates):.1f}／秒。"
                     f" 停止原因 `{pair['stop']}`。 [共同优化]({REL}training-freeze.json) · [完整曲线]({REL}training-progress.json) · [两臂封存]({REL}model-sealed.json)")
    else:
        lines.append("新版两臂尚未取得共同可封存权重。")
    if hist:
        heading(lines,"历史预测能力与多步监督")
        lines.append("旧确认集在 OUTER-2 中已开启。以下保留其历史预测诊断身份。未执行候选只统计策略分歧。")
        table(lines,("历史分区","模型","剩余层 RMSE","最终 Z RMSE","Boss 胜率 BCE","Brier","ECE"),[
            (split,a,number(values["all"]["floors"]["rmse"],4),number(values["all"]["terminal_progress"]["rmse"],4),
             *[number(values["all"]["real_win"][m],4) for m in ("bce","brier","ece")])
            for split,diag in hist["data"].items() for a,values in diag["main"].items()])
        old=hist["data"]["confirm"]["growth"]
        table(lines,("楼层跨度","生存 BCE","HP RMSE／持久性","Δp RMSE／零","ΔW RMSE／零","Δz RMSE／零"),[
            (h,number(v["survival"]["bce"],4)," / ".join(number(v["resources"]["hp"][k],3) for k in ("model","persistence")),
             *[" / ".join(number(v["growth"][name][k],4) for k in ("model","zero")) for name in ("p","W","z")]) for h,v in old.items()])
        lines.append(f"完整数据包含阶段、菜单、探索强度、四种资源和候选读出分歧。成长标签由冻结 BV64 计算。 [预测明细]({REL}historical-analysis.json)")

    display_play(lines,"阶段 D · 新版实战筛选",screen,"screen")
    if selection:
        lines.append(f"读出 `{selection['readout']}`、接管 `{selection['scope']}`、{selection['confirmation_count']:,} 个共同确认世界在运行前封存。"
                     f" 依据是两臂筛选中 M−W 的实际胜负配对，确认规模按吞吐和绝对停止线预算锁定。 [筛选规则]({REL}selection-rules.json) · [锁定收据]({REL}screen-selection.json)")
    changed=optional("confirm-amendment")
    if changed:
        lines.append(f"用户为节省时间将确认缩至原名单的前 {changed['new_count']:,} 个开局。决策发生在独立结果汇总之前，"
                     f"采用原四臂、权重、接管范围和读出，原工作器回收后复用 {changed['reusable_rows']:,} 个已核验开局。"
                     f" [原始冻结名单]({REL}plan-confirm.json) · [授权变更]({REL}confirm-amendment.json) · [实际确认名单]({REL}plan-confirm-amended.json)")
    display_play(lines,"阶段 E · 新独立实际策略确认",confirm,"confirm")
    if confirm:
        behavior(lines,confirm)
    elif pilot:
        behavior(lines,pilot)
    if boss:
        table(lines,("配置","Boss 入口数","推定死亡 现／满","战损 现／满","终局 HP 现／满","连续进度 现／满"),[
            (name,v["n"],*[f"{v['full_then_actual_p_l_W_z'][1][i]:.3f} / {v['full_then_actual_p_l_W_z'][0][i]:.3f}" for i in range(4)])
            for name,v in boss["summary"].items()])
        lines.append(f"[真实入口上的冻结能力谱]({REL}boss-entries.json)")
    if assay:
        heading(lines,"失败构筑的独立满血 Boss 诊断")
        lines.append(f"按事前冻结的规则抽取 Boss 内及 Boss 前的真实死亡世界。原生确认 {assay['counts'].get('verified',0)}／{assay['assigned']} 条。"
                     "标准化试验使用没有改变的永久终局构筑、满血及另行派生的共同条件键。样本是条件于实际失败的诊断子集。"
                     f" [冻结规则]({REL}boss-assay-rule.json) · [独立证明与分组]({REL}boss-assay-results.json)")
        table(lines,("配置及死亡阶段","独立世界","确认试验","均值 Boss 进度","满血击破率"),[
            (a,v["worlds"],v["verified"],number(v["progress"],4),percent(v["win"])) for a,v in assay["summary"].items()])
    elif changed:
        lines.append("随本次节省时间的调整，省略失败构筑的额外满血 Boss 复评。本轮使用实际战斗及原生 Boss 入口做策略诊断。")

    heading(lines,"资源与安全回收")
    table(lines,("Job","阶段","分钟","峰值 RAM MB","退出","活动成员"),[
        (j["module"]," ".join(j["args"]) or "—",number((j["stop"]-j["start"])/60,2),number(j["peak_mb"],0),j["exit"],j["active_after"])
        for j in archive["jobs"]])
    started=datetime.fromisoformat(clocks["started"])
    ended=datetime.fromisoformat(archive["at"])
    lines.append(f"北京时间 {started:%H:%M:%S} 启动，{ended:%H:%M:%S} 完成外置复验，硬截止 {datetime.fromisoformat(clocks['hard']):%H:%M:%S}。"
                 f" 已复验 {archive['assets']:,} 个外置资产，归档用时 {archive['wall_s']:.1f} 秒，所有 Windows Job 已清空。"
                 f" [归档及工作器]({REL}archive.json)")
    heading(lines,"研究判断与后续证据边界")
    lines.append("配对通过率与抵达率使用同世界三值多项重抽样。资源因素是策略遵循真实轨迹后的描述性差异。"
                 "实际晋级依据为新面板的一幕通过率。预测改进、离线候选分歧和有限菜单接管各保持其证据身份。")
    (REPO/"docs/m1-rep-20-outer-4-results.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    render()
