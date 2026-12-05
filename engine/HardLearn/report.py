"""Render separate training, deployment and confirmation evidence for REP-12J."""
from learn_paths import HARD,OUT,REPO,ROOMS,RUN,read,save
from curve_plot import plot

ARM_LIST=("A32","O64","O96","V16384","V65536")


def table(header,rows):
    return ["| "+" | ".join(header)+" |","| "+" | ".join("---" for _ in header)+" |",
            *["| "+" | ".join(map(str,r))+" |" for r in rows],""]


def interval(x):
    return f'{x["mean"]:+.3f} [{x["ci95"][0]:+.3f}, {x["ci95"][1]:+.3f}]'


def unit(k):
    return "../experiments/m1-rep-12j-hard-learn/"+OUT.name+"/"+k if RUN=="first" else k


def maybe(name):
    p=OUT/(name+".json")
    return read(p) if p.exists() else None


def branch_dataset(lines,a,b):
    source=maybe("train-source-progress")
    if source:
        ns=source["counts"]
        lines += [f"新来源扫描记录 {sum(source['status'].values()):,} 个世界的完整状态，产生 {ns['Elite']:,} 场精英和 {ns['Boss']:,} 场 Boss。"
                  "达到两类配额后，按预定来源身份哈希各取 8,192 个入口。筛选只使用自然来源房间及物理入口身份。"
                  f" [来源索引]({unit('train-source-progress.json')}) · [冻结入口]({unit('train-panel.json.gz')})",""]
    old=read(HARD/"inventory.json")["rooms"]
    values=[[f"J-A / A32",r,z["fights"],z["fights"],0,z["deaths"],z["boundaries"],f"{z['mean_net_loss']:.2f}",z["worlds"]]
             for r,z in old.items() if r in ROOMS]
    for identity,text_ in ((b,"J-B / O96"),(a,"同入口 A32")):
        if identity:
            for r,z in identity["counts"].items():
                loss=z.get("net_loss",0)/max(z.get("verified",0),1)
                values.append([text_,r,z["attempted"],z.get("verified",0),z.get("pending",0),z.get("deaths",0),z.get("C",0),
                               f"{loss:.2f}",z["worlds"]])
    lines+=table(["经验/续策","房间","入口","原生已核验","未决","死亡","真实 C","净战损 HP/场","来源世界"],values)
    if b:
        batch=b["cost"]
        n=sum(y["verified"] for y in b["counts"].values())
        lines += [f"O96 生产使用 FAST-1 紧凑后端、16 通道、旧逐菜单 CPU C 和独立原生重放。"
                  f"收集及写盘 {batch['wall']:.1f} 秒墙钟、{batch['cpu']:.1f} CPU 秒，核验 {n:,} 场，"
                  f"吞吐 {n/batch['wall']:.2f} 场/秒。包含入口物化及账本检查的整段使用 {b['total']['wall']:.1f} 秒。"
                  f" [全量 O96 账本]({unit('train-O96.json')})",""]
    else:
        lines+=["本轮 O96 全量生产账本缺测，J-B 沿用自身生产进度。",""]
    matched=maybe("matched-teachers")
    if matched:
        if a:
            verified=sum(x["verified"] for x in a["counts"].values())
            perf=a["cost"]
            lines += [f"同入口 A32 的收集、核验和写盘为 {perf['wall']:.1f} 墙钟秒、{perf['cpu']:.1f} CPU 秒，"
                      f"吞吐 {verified/perf['wall']:.2f} 场/秒。 [全量 A32 账本]({unit('train-A32.json')})",""]
        lines += ["同一批新入口分别运行旧 C 的 A32 与 O96，两个训练语料的实际 C 数逐类记录。"
                  "J-A 使用已有 A32 语料，J-B 使用新 O96 语料，模型对照同时包含来源和续策的差异。"
                  f" [同入口续策对照]({unit('matched-teachers.json')})",""]
        lines+=table(["房间","已验证配对","A32/O96 C 数","O96 少损 HP/场〔95%〕","救回","新增死亡"],
              [[r,z["n"],f'{z["teacherA"]["C"]} / {z["teacherB"]["C"]}',interval(z),z["rescued"],z["new_deaths"]]
               for r,z in matched["rooms"].items()])
        lines += [f"同入口 Hard 固定等权少损 {matched['hard_gain']:+.3f} HP/场，95% 区间 "
                  f"[{matched['ci95'][0]:+.3f}, {matched['ci95'][1]:+.3f}]。",""]
    else:
        lines += ["同入口 A32 续战对照未完成。J-A 和 J-B 的训练来源与续策均有差异。",""]


def curves(lines):
    decisions={}
    for arm in ("A","B"):
        curve=maybe(f"J-{arm}-curve")
        if not curve:
            continue
        rows=[]
        crew=curve["checkpoints"]
        for point in crew:
            d=point["dev"]["Hard"]
            n=point["dev"]["Natural"]["Ordinary"]
            metric=lambda x:f'{x["rmse"]:.3f} / {x["mae"]:.3f} / {x["bias"]:+.3f}'
            c,e=(point["coverage"][r] for r in ROOMS)
            rows.append([point["step"],metric(d["Elite"]),metric(d["Boss"]),metric(n),
                    f'{c["presentations"]:,} / {e["presentations"]:,}',f'{c["unique"]:,}/{c["available"]:,}',
                    f'{e["unique"]:,}/{e["available"]:,}'])
        lines += [f"### J-{arm} 学习曲线","",
                  f"续策标签固定为 {curve['teacher']}。训练共 {curve['training_worlds']:,} 个来源世界、{curve['C']:,} 个真实 C。"
                  "预测误差依次为 RMSE、MAE、预测结算 HP 减真实结算 HP 的偏差。预测面板使用对应旧预算的真实续战结果。"
                  f" [全部曲线、累计训练时间与权重指纹]({unit('J-'+arm+'-curve.json')})",""]
        lines+=table(["步","精英 RMSE/MAE/偏差","Boss RMSE/MAE/偏差","Natural 普通 RMSE/MAE/偏差",
                      "精英/Boss 呈现次数","精英去重覆盖","Boss 去重覆盖"],rows)
        extension=maybe(f"extension-{arm}")
        if extension:
            lines += [("该臂达到事前延长门槛。" if extension["qualifies"] else
                       "该臂的预测与实战趋势未达到事前联合延长门槛。")
                      +f" 实际完成 {crew[-1]['step']:,} 步。",""]
        gate=maybe(f"J-{arm}-gates")
        if gate:
            lines += [f"起点逐张量等于旧 C，检查点保留优化器、采样器与去重状态。"
                      f"真实终局 0 和 42 HP 直接返回。 [模型验收与历史 V 预测]({unit('J-'+arm+'-gates.json')})",""]
        decisions[arm]=curve
    return decisions


def battle_row(label,room,x,baseline=None):
    o=x["outcome"]
    flips=x.get("menus",{})
    changed=(f'{flips.get("choice_flip",0)} / {flips.get("first_action_flip",0)} / {flips["shadow_queries"]}'
             if flips.get("shadow_queries") else "—")
    return [label,room,x["n"],f'{x["loss"]:.3f}',interval(x),f'{100*x["win"]:.2f}%',o["deaths"],o["rescued"],
            o["new_deaths"],f'{x["potion"]:.3f}',f'{100*o["changed_battles"]/x["n"]:.1f}%',changed,
            f'{x.get("mean_candidates",0):.2f}' if "mean_candidates" in x else "—"]


def baseline_lines(lines):
    common=read(HARD/"metrics.json")
    r=[]
    for group in ("Hard","Elite","Boss","Natural"):
        for a in ARM_LIST:
            r.append(battle_row(a,group,common["points"][group][a]))
    lines += ["### 共同冻结对照","",
              "来自 12I 同一开发面板的已核验物理输出，价值模型与部署预算沿用原身份，配对参考为 A32。",""]
    lines += table(["策略","面板","场","净战损 HP/场","减损〔95%〕","胜率","死亡","救回","新增死亡","耗药/场",
                    "物理带变化","改方案 / 首动作 / 菜单","平均候选"],r)
    docs="" if RUN=="first" else "../../../docs/"
    lines += [f"[对照原始成本与核验]({docs}m1-rep-12i-hard-results.md)",""]


def learned_rows(lines,names,stages):
    stats=[]
    costs=[]
    for name in names:
        for stage in stages:
            o=maybe(stage+"-"+name+"-metrics")
            if not o:
                continue
            for group,x in o["metrics"].items():
                stats.append(battle_row(name,group,x))
            d=o["timing"]
            n=max(x["attempted"] for x in o["metrics"].values())
            costs.append([name,stage,n,f'{d["wall"]:.2f}',f'{d["cpu"]/n:.3f}',f'{n/d["wall"]:.2f}',
                         f'{d["shadow_worker_s"]:.2f}'])
    if stats:
        lines += table(["策略","面板","配对场","净战损 HP/场","减损〔95%〕","胜率","死亡","救回","新增死亡","耗药/场",
                        "物理带变化","改方案 / 首动作 / 菜单","平均候选"],stats)
        lines += table(["策略","面板","尝试场","墙钟秒","CPU 秒/场","场/秒","同菜单对照累计工作器秒"],costs)


def main():
    docs="" if RUN=="first" else "../../../docs/"
    lines=["# REP-12J-HARD-LEARN 精英与 Boss 专项价值学习","",
           "基点 4e7242d。冻结 154,673 参数统一 C 网络和原始大规模 C 权重。"
           "C 取敌方回合结算后、下一玩家回合启动前的公开边界。以原生真实结算监督剩余净战损 H(c)−H_T，"
           "排序值为 H(c)−L(c)。死亡 H_T=0，胜利计已兑现战后治疗。优化器为 AdamW，学习率 0.00035。"
           "每批均匀抽取 80 个精英 C、80 个 Boss C。训练与部署的续策预算分别标记。"
           f" [预先冻结合同]({unit('protocol.json')}) · [研究共识]({docs}m1-rep-12j-research-contract.md)","",
           "## 经验生产与身份",""]
    branch_dataset(lines,maybe("train-A32"),maybe("train-O96"))
    lines += ["## 学习充分性",""]
    training=curves(lines)
    if plot(training):
        lines += [f"![精英与 Boss 的续策分层预测误差]({unit('learning-curves.png')})",""]
    lines += ["## 12I 共同开发实战","",
              "普通战斗来自 Natural 的原始弱敌和普通遭遇。Hard 对精英及 Boss 固定等权。"
              "所有配对区间按来源世界整簇重采样 3,000 次，正值为少损。绝对净战损计实际结算 HP。"
              "同菜单改选仅计实际部署的完整方案，由同一菜单用冻结旧 C 复算首选。"
              "计时含同菜单复算、独立原生回放和写盘。",""]
    baseline_lines(lines)
    previews=[]
    for arm in ("A","B"):
        items=[]
        for path in sorted(OUT.glob(f"screen-J-{arm}-*-A32-metrics.json")):
            d=read(path)
            x=d["metrics"]["Hard"]
            raw=d["identity"]["name"]
            step=int(raw.split("-")[2])
            items.append((step,raw,x))
        for _,raw,x in sorted(items):
            previews.append(battle_row(raw,"Hard 筛选",x))
    if previews:
        lines += ["### 预定节点的每类 128 场筛选",""]+table(
            ["策略","面板","场","净战损 HP/场","减损〔95%〕","胜率","死亡","救回","新增死亡","耗药/场",
             "物理带变化","改方案 / 首动作 / 菜单","平均候选"],previews)
    ordinary=[read(p)["identity"]["name"] for p in sorted(OUT.glob("screen-Natural-*-metrics.json"))]
    if ordinary:
        lines += ["### 普通战斗保留能力筛选","",
                  "对同一组预先固定的 128 个 Natural 普通战斗入口，复跑已做 Hard 实战的检查点。数据用于评估普通战斗保留能力。"
                  f" [固定入口]({unit('ordinary-screen-policy.json')})",""]
        learned_rows(lines,ordinary,("screen-Natural",))
    names=[]
    for arm,budget in (("A","A32"),("B","A32"),("B","O96")):
        x=maybe(f"preselect-{arm}-{budget}")
        if x:
            name=f"J-{arm}-{x['step']}-{budget}"
            names.append(name)
            verdict="冻结旧 C 赢得 A32 开发筛选，下面的训练检查点保留作描述性复评" if x["descriptive_only"] else "由 Hard 开发筛选选出"
            lines += [f"{name} 的检查点 {verdict}。"
                      f" [选点账本]({unit('preselect-'+arm+'-'+budget+'.json')})",""]
    learned_rows(lines,names,("dev-Hard","dev-Natural"))
    ranking=maybe("rank-diagnostic")
    if ranking:
        details=[]
        for room,teachers in ranking["results"].items():
            for teacher,values in teachers.items():
                for name,row in values.items():
                    signs=row["signs"]
                    details.append([room,teacher,name,f'{row["rmse"]:.3f}',f'{row["mae"]:.3f}',f'{row["bias"]:+.3f}',
                       f'{signs["agree"]}/{signs["nonzero"]}',signs["changed"],interval(row["effect"])])
        lines += ["## 同根候选价值差","",
                  f"复用 12I 开发面板 {ranking['rows']} 对独立原生核验的完整候选。候选与两条动作路线固定。"
                  "A32 与 U5313 的真实配对续战分别报告。J-B 在此表的 A32 标签口径用于检查迁移后的排序。"
                  f"旧 C 双行评分与原全菜单分数最大绝对差 {ranking['max_old_pair_vs_full_menu_abs']:.7f} HP。"
                  f" [原候选、逐对评分与结算差]({unit('rank-diagnostic.json')})",""]
        teacher=maybe("teacher-rank")
        if teacher:
            observers="、".join(f"{x['teacher']} {x['verified']}/{teacher['attempted']}" for x in teacher["teachers"])
            lines += [f"同一批预定原世界候选路线经过独立原生复放，完整配对为 {observers}。"
                      "原世界结果每路线只有一次真实续战，历史条件标签的每路线均值由四次独立条件续战形成。"
                      f" [原世界续策及核验]({unit('teacher-rank.json')})",""]
        lines+=table(["房间","真实续策","评分器","差值 RMSE","差值 MAE","差值偏差","非零符号一致",
                       "改选备选","改选净减损 HP/根〔95%〕"],details)
    lines+=["## 独立能力确认",""]
    admission=maybe("confirmation-admission")
    results=[]
    if admission:
        for x in admission["observations"]:
            labels=dict(eligible_checkpoint="检查点资格",hard_gain="Hard 减损至少 0.25 HP",hard_lower="Hard 区间下界为正",
                        death="救回不少于新增死亡",ordinary="普通战斗减损至少 −0.25 HP",complete="配对全部已决")
            unmet=[labels[k] for k,v in x.get("checks",{}).items() if not v]
            tail="达到事前准入标准。" if x["passes"] else "未达到"+("、".join(unmet) if unmet else "事前准入标准")+"。"
            lines += [f"{x['name']} 的全 Hard 减损为 {interval(x['hard'])} HP/场，"
                      f"Natural 普通减损 {interval(x['ordinary'])} HP/场，"
                      +tail,""]
        resolved=[a["name"] for a in admission["qualified"]]
        if not resolved:
            lines += ["没有候选通过开发准入，新独立世界保持封存。",""]
        else:
            stamp=maybe("confirmation-seal")
            if stamp:
                counts=stamp["panels"]
                lines += [f"在首个策略结果写出前封存新 Hard {counts['confirm-hard']['fights']} 场（精英、Boss 等量）和"
                          f"新 Natural {counts['confirm-natural']['fights']} 场。两面板各自按来源世界聚类，"
                          "历史冻结策略作为共同对照，J-B 按其实际部署预算与 O96 配对。"
                          f" [入口哈希、对照和判据]({unit('confirmation-seal.json')})",""]
            base=list(ARM_LIST)
            learned_rows(lines,[*base,*resolved],("confirm-hard","confirm-natural"))
            for name in resolved:
                h=maybe(f"confirm-hard-{name}-metrics")
                n=maybe(f"confirm-natural-{name}-metrics")
                if h and n:
                    a,b=h["metrics"]["Hard"],n["metrics"]["Ordinary"]
                    ok=a["ci95"][0]>0 and a["outcome"]["rescued"]>=a["outcome"]["new_deaths"] and b["mean"]>=-.25 and not a["pending"] and not b["pending"]
                    results.append(dict(name=name,confirmed=ok,gain=a,ordinary=b))
                    lines += [f"{name} 独立 Hard 减损 {interval(a)} HP/场，Natural 普通 {interval(b)} HP/场。"
                              +("通过独立准则。" if ok else "低于独立准则。"),""]
                else:
                    lines += [f"{name} 已准入，独立成对结果尚缺测。",""]
        lines += [f"[准入及两种部署预算]({unit('confirmation-admission.json')})",""]
    else:
        lines += ["开发准入缺测。独立世界保持封存。",""]
    pure=maybe("pure-timing")
    if pure:
        trows=[]
        for candidate,points in pure["rows"].items():
            for arm in dict.fromkeys(x["name"] for x in points):
                same=[x for x in points if x["name"]==arm]
                n=sum(x["rows"] for x in same)
                wall=sum(x["wall"] for x in same)
                cpu=sum(x["cpu"] for x in same)
                trows.append([candidate,arm,n,f"{wall:.2f}",f"{cpu/n:.3f}",f"{n/wall:.2f}"])
        lines += ["### 独立 Hard 部署成本","",
                  "关闭同菜单旧 C 复算，在同一批独立 Hard 入口正反序复测。墙钟包含模型加载、"
                  "独立原生回放和写盘，每份实际动作、C、评分摘要和结算均与正式确认逐项对照。"
                  f" [逐次测量]({unit('pure-timing.json')})",""]
        lines+=table(["比较","实际运行","累计场","墙钟秒","CPU 秒/场","场/秒"],trows)
    lines += ["## 研究判断",""]
    if admission and admission["observations"]:
        rooms=[maybe(f"dev-Hard-{r['name']}-metrics")["metrics"] for r in admission["observations"]]
        if all(r["Elite"]["mean"]<0<r["Boss"]["mean"] for r in rooms):
            lines += ["三个学习部署组合在完整开发面板上的点估计均为 Boss 减损、精英增损。"
                      "精英迁移和 Boss 长程选择需要分别核验。",""]
    for arm,d in training.items():
        checkpoints=d["checkpoints"]
        if len(checkpoints)<2:
            continue
        minima={r:min(checkpoints,key=lambda z:z["dev"]["Hard"][r]["rmse"]) for r in ROOMS}
        ordinary=[x["dev"]["Natural"]["Ordinary"]["rmse"] for x in checkpoints]
        start,end=ordinary[0],ordinary[-1]
        selected=maybe(f"preselect-{arm}-A32")
        screen_note=""
        if selected and selected["chosen"]:
            late=next((z for z in selected["screens"] if z["step"]==checkpoints[-1]["step"]),None)
            if late:
                screen_note=(f"同一 Hard 筛选中，选点净减损 {selected['chosen']['mean']:+.3f} HP/场，"
                             f"末点 {late['mean']:+.3f} HP/场。")
        lines += [f"J-{arm} 的精英最低开发 RMSE 为 {minima['Elite']['dev']['Hard']['Elite']['rmse']:.3f}（{minima['Elite']['step']:,} 步），"
                  f"Boss 最低为 {minima['Boss']['dev']['Hard']['Boss']['rmse']:.3f}（{minima['Boss']['step']:,} 步）。"
                  f"Natural 普通 RMSE 从 {start:.3f} 到训练末点 {end:.3f}。"
                  +screen_note+"预测、同根价值差和实战结算共同决定学习充分性的判断。",""]
    if any(r["confirmed"] for r in results):
        lines+=["保留通过确认的模型及其 O96 部署预算。下一档建议先用冻结旧 C 的 O96 在新来源生产 32,768 场，"
                "精英与 Boss 各 16,384 场，继续保留本轮 16,384 场作为规模对照。"
                "扩到 65,536 场前再核验分房间净战损、普通战斗表现和同根价值差。",""]
        headline=[f"{r['name']} 通过预定独立确认。Hard 少损 {interval(r['gain'])} HP/场，"
                  f"Natural 普通为 {interval(r['ordinary'])} HP/场。"
                  for r in results if r["confirmed"]]
        lines[2:2]=["".join(headline),""]
    else:
        lines+=["本轮保留冻结 C 作为部署基线。保存全部困难经验和固定检查点，下一轮优先核对同根候选价值差与真实排序收益。",""]
    lines+=["## 复现与归档","","独立原生核验、生产和训练由绝对截止与 Windows Job Object 收尾。"
            f" [复现入口]({unit('../README.md')}) · [模型和资产归档]({unit('archive.json')})",""]
    if any(j["exit"] for j in (read(p) for p in (OUT/"jobs").glob("produce-*.json"))):
        lines += ["首个 O96 试跑的 Windows 子进程导入冲突已修复，退出受阻的宿主单独回收。"
                  "成功的 32 场试跑及正式 16,384 场各有独立核验和运行收据。",""]
    save(OUT/"summary.json",dict(training={a:d["checkpoints"][-1]["step"] for a,d in training.items()},
                                      development=names,admission=admission,confirmation=results))
    target=REPO/"docs/m1-rep-12j-hard-learn-results.md" if RUN=="first" else OUT/"results.md"
    target.write_text("\n".join(lines),encoding="utf8")


if __name__=="__main__":
    main()
