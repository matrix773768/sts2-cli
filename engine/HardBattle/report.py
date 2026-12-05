"""Write the research report from completed guarded ledgers."""
from battle import ARMS
from hard_paths import OUT, REPO, ROOMS, read, save
from metrics import RESAMPLES, diagnostic, panels, prod_times


def table(headers, rows):
    return ["| "+" | ".join(headers)+" |","| "+" | ".join("---" for _ in headers)+" |",
            *["| "+" | ".join(map(str,row))+" |" for row in rows],""]


def interval(diff):
    return f'{diff["mean"]:+.3f} [{diff["ci95"][0]:+.3f}, {diff["ci95"][1]:+.3f}]'


def link(key):
    if OUT.name=="m1-rep-12i-hard":
        return "../experiments/m1-rep-12i-hard/"+key
    return "../README.md" if key=="README.md" else key


def main():
    points,cost,timing,budget_pairs=panels()
    inv=read(OUT/"inventory.json") if (OUT/"inventory.json").exists() else None
    diag=diagnostic()
    speed=prod_times()
    hard=timing.get("battle")
    natural=timing.get("natural")
    docs="" if OUT.name=="m1-rep-12i-hard" else "../../../docs/"
    lines=["# REP-12I-HARD 困难战斗评测与专项学习准备","",
           "基点 c812daf，铁甲战士 A10 第一幕。冻结 U5313、B-XL@32000、REP-5 生成自然入口。"
           "A32、O64、O96 采用 FAST-1 紧凑后端。历史方案运行各自的冻结权重、阈值和部署。训练步数为零。"
           f" [研究共识]({docs}m1-rep-12i-research-contract.md)",""]
    if hard:
        n=hard["counts"]
        lines += [f"Hard 在 {hard['source_worlds']} 个自然来源世界完成时封存。来源提供 {n['Elite']} 场精英及 {n['Boss']} 场 Boss，"
                  "按预定入口哈希各取 512 场。每个入口保留真实卡组、遗物、药水、HP 和物理前缀。"
                  f" [Hard 面板]({link('panel.json')}) · [冻结抽样规则]({link('panel-policy.json')})",""]
    main_panel=points.get("Hard",{})
    if all(a in main_panel for a in ARMS[:3]):
        lines += [f"Hard 上 A32 平均净战损 {main_panel['A32']['loss']:.2f} HP/场。"+
                  "，".join(f"{a} 少损 {interval(main_panel[a])} HP/场" for a in ("O64","O96"))+"。",""]
    if (OUT/"hard-conditional-parity.json").exists():
        parity=read(OUT/"hard-conditional-parity.json")["counts"]
        lines += [f"Hard 入口额外对照冻结原版与紧凑版，核验 {sum(x['fights'] for x in parity.values())} 场。"
                  f" 比较公开请求、完整候选、各项评分、选择和物理结算，{sum(x['logits'] for x in parity.values()):,} 个 U5313 logit 逐位相同。"
                  f" [条件入口对照]({link('hard-conditional-parity.json')})",""]
    if natural:
        lines += [f"Natural 使用另 {natural['source_worlds']} 个来源世界的 {natural['rows']} 场自然战斗。"
                  "各策略共享这些入口，按实际遭遇比例汇总。此口径衡量局内策略，来源全幕状态另存。"
                  f" [Natural 面板]({link('natural-panel.json')})",""]
    else:
        lines += [f"Natural 新面板缺测。历史 Natural 单列为背景证据。 [REP-12H]({docs}m1-rep-12h-night-results.md)",""]
    lines += ["绝对净战损为入口 HP 减真实结算 HP。死亡按 0 HP，胜利计已兑现的原生战后治疗。配对正值表示相较 A32 少损。"
              f"95% 区间对来源世界整簇重采样 {RESAMPLES:,} 次，Hard 每次都给精英和 Boss 各 50% 权重。"
              "救回表示 A32 败、该策略胜。新增死亡表示 A32 胜、该策略败。",""]
    for kind in ("Hard","Elite","Boss","Natural"):
        if kind not in points:
            continue
        formatted=[]
        for arm,r in points[kind].items():
            x=r["outcome"]
            formatted.append([arm,r["n"],r["worlds"],f'{r["loss"]:.3f}',interval(r),f'{100*r["win"]:.2f}%',
                              x["deaths"],x["rescued"],x["new_deaths"],f'{r["potion"]:.3f}'])
        lines += [f"## {kind} 战斗",""]+table(["策略","场数","来源世界","净战损 HP/场","少损 HP/场〔95%〕",
                         "胜率","死亡","救回","新增死亡","耗药/场"],formatted)
        if kind in budget_pairs:
            p=budget_pairs[kind]
            o=p["outcome"]
            lines += [f"O96 直接对照 O64，少损 {interval(p)} HP/场，"
                      f"救回 {o['rescued']} 场，新增死亡 {o['new_deaths']} 场。",""]
        if cost[kind]:
            note=("从冻结面板取前 32 个入口分房间计时，逐份与正式原生动作、C 和结算对照。" if kind in ROOMS
                  else "14 通道端到端墙钟，涵盖加载、原生生成、评分、独立核验及压缩写盘。")
            lines += [note,""]+table(["策略","计时场数","CPU 秒/场","墙钟秒","整机 场/秒"],
                 [[a,c["n"],f'{c["cpu"]/c["n"]:.3f}',f'{c["wall"]:.2f}',f'{c["n"]/c["wall"]:.2f}']
                   for a,c in cost[kind].items()])
        if kind in ROOMS and len(cost[kind])<len(points[kind]):
            missing_cost=[a for a in points[kind] if a not in cost[kind]]
            lines+=["单房间独立计时缺测 "+"、".join(missing_cost)+"。完整 Hard 计时见上节。",""]
        missing=[a for a in ARMS if a not in points[kind]]
        if missing:
            lines+=["该面板缺测 "+"、".join(missing)+"。",""]
    rows=[]
    for room in ("Elite","Boss","Hard","Natural"):
        for arm in ("R1024","R4096"):
            r=points.get(room,{}).get(arm)
            if r:
                x,i=r["outcome"],r["intervention"]
                rows.append([room,arm,i.get("active_card",0),i.get("end_turn",0),x["intervened_battles"],
                    f'{x["changed_battles"]}/{r["n"]}（{100*x["changed_battles"]/r["n"]:.1f}%）',
                    x["improved"],x["degraded"],x["unchanged"],x["new_deaths"]])
    if rows:
        lines+=["## R 干预与真实改选",""]+table(["面板","策略","主动随机牌","EndTurn","干预战斗",
              "物理带改变","改善","退化","持平","新增死亡"],rows)
        locked=[(a,read(OUT/f"battle-{a}.json")["definition"]["threshold"])
                for a in ("R1024","R4096") if (OUT/f"battle-{a}.json").exists()]
        lines+=["、".join(f"{a} 的冻结阈值为 +{v:g} HP" for a,v in locked)+"。"
                "干预次数是实际执行的揭晓动作，物理带改选以完整战斗轨迹对照 A32。",""]
    lines+=mechanisms(diag)
    lines+=inventory(inv)
    if speed:
        lines += ["## 困难战斗实际生产吞吐","",
                  "以 FAST-1 的八个 Python 进程、每进程两通道，定时运行固定 Hard 子面板。"
                  "计入经验压缩写盘和独立原生重放，逐份对照正式 Hard 的评分摘要、动作及全部 C。",""]
        rows=[]
        source_rate=2*min(hard["counts"][r] for r in ROOMS)/hard["source_cost"]["wall"]
        for arm,c in speed.items():
            w=c["warm"]
            duration=[n*(1/w["rate"]+1/source_rate)/60 for n in (16384,65536)]
            rows.append([arm,w["rows"],f'{c["cold"]["rate"]:.2f}',f'{w["rate"]:.2f}',f'{w["cpu_fight"]:.3f}',
                         *[f'{m:.1f}' for m in duration]])
        lines+=table(["教师","核验暖态场数","冷 场/秒","暖 场/秒","CPU 秒/场","16,384 场分钟","65,536 场分钟"],rows)
        lines += [f"本轮冻结来源生成实测折算为 {source_rate:.2f} 场/秒（精英与 Boss 等量，取较慢房间）。"
                  "估时按来源生成与暖态经验生产串行，开机及封存另计。实际生产使用新的训练来源世界。",""]
    lines+=conclusions(points,inv,diag,budget_pairs,speed)
    lines += ["## 复现与归档","",
              "研究计算在绝对截止守卫下运行。原生收集、独立核验与评分工作器继承 Windows Job Object。"
              f" [运行命令]({link('README.md')}) · [汇总账本]({link('metrics.json')}) · [资产与回收清单]({link('archive.json')})",""]
    save(OUT/"metrics.json",dict(panels=timing,points=points,cost=cost,speed=speed,diagnosis=diag,budget_pairs=budget_pairs,
                                inventory=inv is not None,bootstrap=RESAMPLES,trained_steps=0))
    target=REPO/"docs/m1-rep-12i-hard-results.md" if OUT.name=="m1-rep-12i-hard" else OUT/"results.md"
    target.write_text("\n".join(lines),encoding="utf8")


def mechanisms(diag):
    lines=["## Hard 未来机制离线复查",""]
    if diag:
        lines += ["从每场 A32 的前 12 个真实物理决策按预定哈希取一处，每类最多扫描 320 根。使用同一菜单的冻结 C 首选、"
                  "次优非终局完整路线。先导按实际墙钟冻结规模。试探和下一 C 推进的改选阈值沿用 0.25 HP。"
                  "每路线四个共同条件世界提供真实标签，标签采样键和 L1 分开。",""]
        lines+=table(["房间","扫描","可比对","触发率","斩杀差","已知/保留","可得性","资源","主测配对"],
            [[r,d["scanned"],d["eligible"],f'{d["triggered"]}/{d["eligible"]}（{100*d["triggered"]/d["eligible"]:.1f}%）',*[d["flags"].get(k,0) for k in
               ("lethal","known_or_retained","availability","start_resources")],d["labeled"]]
              for r,d in diag["rooms"].items()])
        rows=[]
        for room,d in diag["rooms"].items():
            for teacher,x in d["tests"].items():
                for method in ("trial","L1"):
                    if method in x:
                        z=x[method]
                        rows.append([room,teacher,method,z["priced"],z["choices"],interval(z),
                                     f'{x["reference_loss"]:.2f} / {x["alternate_loss"]:.2f}',x["missing_trigger"],
                                     x["missed_positive"],f'{x["missed_positive_mean"]:.3f}' if x["missed_positive_mean"] is not None else "—"])
        if rows:
            lines+=table(["房间","真实续策","机制","双侧定价","改选","减损 HP/根〔95%〕","参考/备选净战损 HP",
                          "未触发对","其中备选更好","未触发正向机会 HP/对"],rows)
        lines+=["公开可得性使用原生抽牌量。大小 M 的池含同类牌 k 张，抽 d 张时至少获得 max(0, k+d−M) 张。"
                "已知顶底、留牌和洗牌分别处理。机制包仅展示选中的类型。"
                "组合斩杀从候选路线后真实揭晓的公开决策，用冻结 A32 找路线并强制核验，所得频率为此样本的观测下界。",""]
        lines+=table(["房间","有效牌池/保证攻击牌","次回合复查","发现斩杀","最短已见斩杀至少两步"],
             [[r,f'{d["guarantees"]} / {d["guaranteed_attack"]}',d["combo_decisions"],d["combo_any"],
               f'{d["combo_multi"]}（{100*d["combo_multi"]/max(1,d["combo_decisions"]):.1f}%）']
              for r,d in diag["rooms"].items()])
        costs=diag["costs"]
        ns=lambda key:sum(c["l1_cost"].get(key,0) for c in costs)/1e9
        if costs:
            lines += [f"菜单扫描墙钟 {diag['seal']['menu_cost']['wall']:.2f} 秒，先导 {diag['seal']['pilot_cost']['wall']:.2f} 秒。"
                      f"主测累计 {sum(c['wall'] for c in costs):.2f} 墙钟秒、{sum(c['cpu'] for c in costs):.2f} CPU 秒。"
                      f" L1 并行累计推进 {ns('sampling_worker_ns'):.2f} 秒、独立核验 {ns('audit_worker_ns'):.2f} 秒、评分 {ns('score_worker_ns'):.2f} 秒。",""]
            trial=[c["trial"] for c in costs if "trial" in c]
            if trial:
                lines += [f"单牌试探累计墙钟 {sum(c['wall'] for c in trial):.2f} 秒，原生生成和试探累计工时 "
                          f"{sum(c['native_worker_s'] for c in trial):.2f} 秒，候选对评价累计工时 "
                          f"{sum(c['score_worker_s'] for c in trial):.2f} 秒。",""]
    else:
        lines += ["Hard 候选配对主测未形成完整账本。",""]
    if (OUT/"eel.json").is_file():
        r=read(OUT/"eel.json")
        alt=("另强制第三张改为已降到 1 费的踩踏，也完成原生击杀。" if "alternate" in r else "")
        lines += [f"旧骇鳗病例第六轮抽 {r['draw_count']} 张，3 张未知牌全部可得，包括弹回、踩踏、打击。"
                  "A32 原始路线为弹回、打击、打击。易伤下敌 HP 从 29 降至 16、7 后击杀。"+alt+
                  f"入口 71 HP，结算 {r['hp']} HP，净战损 {71-r['hp']} HP。 [逐步验收]({link('eel.json')})",""]
    return lines


def inventory(inv):
    if not inv:
        return ["## 12H 困难训练经验库存","","历史库存处理未完成。",""]
    lines=["## 12H 困难训练经验库存","",
           "沿用 12H 训练加载顺序的前 65,536 场。按房间分设索引，保留原分片、来源世界、入口偏移、实际构筑、"
           "回合及真实标签分布。单个 C 标签等于 C 的 HP 减该场结算 HP。",""]
    rows=[]
    for room,item in inv["rooms"].items():
        h=item["histograms"]
        rows.append([room,item["fights"],item["worlds"],item["boundaries"],len(h["encounters"]),len(h["cards"]),
                     f'{min(map(int,h["deck_size"]))}–{max(map(int,h["deck_size"]))}',
                     f'{item["mean_net_loss"]:.3f}',item["deaths"],f'{item["mean_label"]:.3f}',
                     f'{item["presentations"][0]["passes"]:.2f} / {item["presentations"][1]["passes"]:.2f}'])
    lines+=table(["房间","战斗","来源世界","C","遭遇数","卡种","牌组大小","净战损 HP/场","死亡","C 标签均值",
           "2,048/4,096 步每 C 平均呈现"],rows)
    volumes=inv.get("volumes",{})
    if volumes:
        lines += ["两档均取历史自然语料的实际顺序前缀。以下按每次抽样 160 个 C、4,096 次更新折算，单类专项抽样时均值均以该类真实 C 数为分母。",""]
        lines+=table(["房间","自然语料规模","该类场数","该类 C","该类来源世界","平均呈现/C"],
            [[r,size,x["fights"],x["boundaries"],x["worlds"],f'{x["passes_4096"]:.2f}']
               for r,levels in volumes.items() for size,x in levels.items()])
    coverage=[]
    for name,z in inv["rooms"].items():
        h=z["histograms"]
        ordered=lambda k:sorted(h[k].items(),key=lambda x:(-x[1],x[0]))
        allowed=4 if name=="Ordinary" else len(h["encounters"])
        coverage.append([name,"、".join(f"{k} ×{n:,}" for k,n in ordered("encounters")[:allowed]),
                         "、".join(f"{k} ×{n:,}" for k,n in ordered("deck_size")[:3]),
                         "、".join(f"{k} ×{n:,}" for k,n in ordered("rounds")[:3])])
    lines+=table(["房间","主要遭遇与场数","常见牌组大小与场数","最常见边界轮数与 C 数"],coverage)
    lines += [f"完整库存同时记录 8,192、12,288、16,384 步的呈现次数。 [完整库存]({link('inventory.json')})",""]
    return lines


def conclusions(points,inv,diag,budget_pairs,speed):
    lines=["## 决策与下一轮",""]
    hard=points.get("Hard",{})
    fit=[(a,r) for a,r in hard.items() if a not in ARMS[:3]]
    good=[a for a,r in fit if r["ci95"][0]>0 and r["outcome"]["new_deaths"]<=r["outcome"]["rescued"]]
    if good:
        lines+=["1. 专项学习优先保留 "+"、".join(good)+"。它们的 Hard 战损区间下界为正，救回达到或超过新增死亡。"]
    else:
        boss=[(a,r) for a,r in points.get("Boss",{}).items() if a.startswith("V") and r["ci95"][0]>0]
        if boss:
            a,r=max(boss,key=lambda v:v[1]["mean"])
            lines += [f"1. 保留 {a} 作为 Boss 专项学习的历史对照，它在 Boss 少损 {interval(r)} HP/场。"
                      "专项续训沿用统一 C 的真实结算 HP 目标，加入精英分层监测。共同 Hard 对照的 R、残差及旧预演留作冻结诊断。"]
        else:
            lines+=["1. 历史模块保留冻结诊断身份。优先用统一 C 的 V 路线进行专项续训，按不同数据量和呈现次数检验学习充分性。"]
    if diag:
        deeper=hard.get("O96")
        comps=sum(k["combo_multi"] for k in diag["rooms"].values())
        basis=(f"保持同一个旧 C 而扩大搜索后，O96 少损 {interval(deeper)} HP/场，"
               if deeper else "")
        lines+=[f"2. {basis}实际揭晓后找到 {comps} 条最短已见路线需要多步的斩杀机会。"
                "优先定位完整候选覆盖、后续行动可得性，以及漏触发的正收益候选对。"]
    elif hard:
        lines+=["2. 困难战斗的候选覆盖与长程 C 排序仍待分解。Hard 策略差提供了代价和净战损边界。"]
    if inv:
        e,b=inv["rooms"]["Elite"],inv["rooms"]["Boss"]
        lines+=[f"3. 现有 {e['fights']:,} 场精英及 {b['fights']:,} 场 Boss 可启动专项学习与剂量对照，"
                f"共 {e['boundaries']+b['boundaries']:,} 个真实 C。先按来源世界切分，再建立房间子索引。"
                "数据充分性由后续学习曲线和独立开发战损检验。"]
    if hard:
        viable=[a for a in ARMS[1:3] if a in hard and hard[a]["ci95"][0]>0 and
                hard[a]["outcome"]["new_deaths"]<=hard[a]["outcome"]["rescued"]]
        teacher=viable[0] if viable else "A32"
        stronger=budget_pairs.get("Hard")
        if teacher=="O64" and "O96" in viable and stronger["ci95"][0]>0:
            teacher="O96"
        rationale=""
        if teacher=="O64" and stronger:
            rationale=f" O96 再增预算的直接配对少损为 {interval(stronger)} HP/场。"
        if teacher in speed:
            rationale+=f" {teacher} 的 16 通道暖态为 {speed[teacher]['warm']['rate']:.2f} 场/秒。"
        lines += [f"4. 下一轮采用 {teacher} 生产困难战斗经验。选择依据是 Hard 战损区间、救回与新增死亡。"+rationale]
    return lines+[""]


if __name__=="__main__":
    main()
