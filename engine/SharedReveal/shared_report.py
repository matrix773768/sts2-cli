"""Assemble the shareable report and verify the local archive."""
from collections import Counter
from datetime import datetime
from statistics import median

from shared_paths import CLOCK, HERE, OUT, RAW, REPO, open_pin, pin, read, save, sha


def num(x):
    return "—" if x is None else f"{x:.3f}"


def ci(z):
    return "—" if z is None else "["+", ".join(f"{v:+.3f}" for v in z)+"]"


def table(fields, rows):
    return ["| "+" | ".join(fields)+" |","| "+" | ".join(["---"]*len(fields))+" |",
            *("| "+" | ".join(map(str,r))+" |" for r in rows),""]


def primary_report(lines,data,offline):
    lines += ["## 匹配训练与固定菜单复评","",
              "两臂只更新 23,041 个 R 参数，复制同一初始张量并共用每一步的房间分层根索引。"
              "状态张量在 CPU 预计算，每个同一公开状态只执行一次冻结共享编码。"
              "损失以 8 HP 缩放。R-A 为绝对 MSE。R-B 另加同根真实差 MSE，J-B 的同菜单 C 输出保持固定。"
              "R 目标始终取真实原生终局，而跨边界误差可含冻结 C 的偏差。",""]
    rows=[]
    for mark,arms in sorted(data["points"].items(),key=lambda t:int(t[0])):
        for arm,v in arms.items():
            p=v["primary"]["groups"]["all"]
            q=offline["independent"][mark][arm]["groups"]["all"]
            near=offline["independent"][mark][arm]["groups"].get("near_2HP",{}).get("gap",{})
            rows.append([mark,arm,num(p["f"]["rmse"]),num(q["f"]["rmse"]),num(q["f"]["mae"]),
                         num(q["gap"]["bias"]),num(p["gap"]["rmse"]),num(q["gap"]["rmse"]),num(near.get("rmse"))])
    lines += table(["步","臂","主批 F RMSE","独立 F RMSE","独立 F MAE","独立差值偏差","主批差值 RMSE",
                    "独立差值 RMSE","近分差值 RMSE"], rows)
    lines += ["检查点包含权重、优化器、采样器和 Torch RNG。开发预测在重新载入后逐值核对。"
              f"{len(offline.get('restore',{}))} 个训练臂在 2,048 步重载后，下一批索引、损失及一步更新权重逐项相同。",""]
    model=offline["replay_model"]
    label=str(model["step"])
    for fold,title,record in (
        ("primary","主样本",data["points"][label][model["arm"]]["primary"]),
        ("holdout","独立复评",offline["independent"][label][model["arm"]])):
        lines += [f"### {title}，锁定模型 {model['arm']} / {label}",""]
        lines += table(["分层","F 样本","绝对 RMSE","F–D 差 RMSE","差偏差","配对标签 SD","非持平方向"],
                       [[name,g["f"]["n"],num(g["f"]["rmse"]),num(g["gap"]["rmse"]),num(g["gap"]["bias"]),
                         num(g["mean_paired_sd"]),num(g["directional"])] for name,g in record["groups"].items()])
        lines += table(["阈值 HP","改选／适用","减损 HP/根","95%","救回／新增死亡"],
                       [[k,f"{x['changed']}/{x['n']}",num(x["gain"]),ci(x["ci"]),f"{x['rescue']}/{x['added']}"]
                        for k,x in record["policy"].items()] +
                       [["零干预",f"0/{record['policy']['0']['n']}","0.000","[0.000, 0.000]","0/0"]])
    if offline["selected"] is None:
        lines += ["主批没有满足改选数、平均减损和死亡护栏的档位。锁定模型进入零干预影子成本测量。",""]
    else:
        selected=offline["selected"]
        q=offline["verified"]
        lines += [f"主批在读取独立复评前锁定 {selected['arm']} / {selected['step']} 的严格 {selected['threshold']} HP 阈值。"
                  f"独立复评改选 {q['changed']}/{q['n']} 根，减损 {num(q['gain'])} HP/根，区间 {ci(q['ci'])}，"
                  f"救回 {q['rescue']} 次、新增死亡 {q['added']} 次。离线准入{'通过' if offline['eligible'] else '未通过'}。"
                  "独立样本中的胜负与减损只描述同根条件续战。",""]
    if offline["selected"] and not offline["eligible"] and (
            offline["selected"]["arm"],offline["selected"]["step"])!=(model["arm"],model["step"]):
        s=offline["selected"]
        a=offline["independent"][str(s["step"])][s["arm"]]["groups"]["all"]
        lines += [f"主批候选独立差值 RMSE {num(a['gap']['rmse'])} HP，偏差 {num(a['gap']['bias'])} HP。"
                  "影子模型按事前主批差值误差排序，用于计算成本和原路径核对。",""]


def diagnostic_report(lines,data):
    lines += ["## 误差与候选覆盖分解","",
              "以下对照在模型和阈值锁定后读取，仅定位误差。用到真实标签时，路径只由主批决定，收益只在独立批次估计。"
              "每个模型比较的参照都是本根实际 F。这些有限标签对照用于量化机会。",""]
    names={"model_F_frozen_C":"模型 F／冻结 C","observed_F_frozen_C":"观测 F／冻结 C",
           "model_F_observed_D":"模型 F／观测 D","observed_F_D_fixed":"观测 F／观测固定 D",
           "observed_F_all_retained_D":"观测 F／全部保留 D",
           "R_fixed_model":"R 相对 F，模型选择","R_paired_chosen_primary":"R 相对 F，观测选择",
           "DR_fixed_model":"DR 相对 F，模型选择","DR_paired_chosen_primary":"DR 相对 F，观测选择"}
    lines += table(["对照","适用根","改选","独立减损 HP/根","95%","救回／新增死亡"],
        [[names[k],v["n"],v["changed"],num(v["gain"]),ci(v["ci"]),f"{v['rescued']}/{v['added']}"]
         for k,v in data["comparisons"].items()])
    lines += table(["随机边界","适用根","模型差 RMSE","主批与独立批真实差 RMSE"],
        [[k,v["n"],num(v["rmse"]),num(v["phase_gap_rmse"])] for k,v in data["optional_routes"].items()])
    coverage=data["typed_coverage"]
    keys=sorted(set(coverage["train"])|set(coverage["dev"]))
    grouped=lambda k:coverage[k].get("R/end_turn/unknown_draw",0)+coverage[k].get("R/end_turn/mechanism_rng",0)+coverage[k].get("DR/end_turn/unknown_draw",0)+coverage[k].get("DR/end_turn/mechanism_rng",0)
    lines += table(["动作来源／动作族／屏障","训练条数","独立开发条数","绝对 RMSE","对应价值差 RMSE"],
        [[k,coverage["train"].get(k,0),coverage["dev"].get(k,0),
          num(data["typed"].get(k,{}).get("absolute_rmse")),num(data["typed"].get(k,{}).get("gap_rmse"))] for k in keys])
    lines += [f"随机 EndTurn 作为 R/DR 的子组有 {grouped('train')} 条训练边界及 {grouped('dev')} 条独立开发边界。"
              "本轮固定 B 类样本中无直接 EndTurn 的 F。R/DR 的价值差以 F 为参照，F 的价值差以固定 D 为参照。",""]
    cb=data["error"]["c_error"]
    rb=data["error"]["f_error"]
    lines += [f"对固定 D，冻结 C 的独立 RMSE 为 {num(cb['rmse'])} HP，偏差 {num(cb['bias'])} HP。"
              f"对同一根的 F，冻结后锁定 R 的独立 RMSE 为 {num(rb['rmse'])} HP，偏差 {num(rb['bias'])} HP。"
              "C 与 R 误差可能共变，不能从两个绝对 RMSE 推出差值误差。","",
              "[替代估值对照账本](../experiments/m1-rep-13-search-1/error-isolation.json)",""]


def full_report(lines,battle):
    lines += ["## 已打开开发面板的完整原生战斗",""]
    if not battle:
        lines += ["预算内未完成完整战斗。已归档的离线结果和工作器收据说明当前范围。",""]
        return None
    meta=battle["meta"]
    mode="受控原型" if meta["admit"] else "零干预影子"
    lines += [f"评估方式为 **{mode}**。训练缓存与逐菜单 CPU 路径对照 {battle['parity']['roots']} 个根，"
              f"最大分差为 {battle['parity']['max_abs_score_diff']:.7f} HP。Hard 固定精英、Boss 等权，Natural 保留自然权重。",""]
    rows=[]
    for panel,pack in battle["panels"].items():
        for label,a in pack["partitions"].items():
            k=a["counts"]; eligible=k["eligible"]
            rows.append([panel,label,a["n"],num(a["baseline_loss"]),num(a["loss"]),num(a["mean"]),ci(a["ci95"]),
                         k["dead"],f"{k['rescue']}/{k['added']}",f"{100*a['win']:.1f}%",num(a["potions"]),k["changed"],
                         f"{k['released']}/{eligible}",num(k["r_ns"]/max(eligible,1)/1e6),num(k["head_ns"]/max(eligible,1)/1e6)])
    lines += table(["面板","房间","核验场","原净战损","实际净战损","减损 HP/场","95%","死亡","救回／新增","胜率",
                    "耗药/场","动作带变化","部署/报价","R 额外 ms/报价","头 ms/报价"],rows)
    lines += table(["面板","分配","执行","独立重放","墙钟秒","CPU 秒/场","核验场/秒"],
                   [[k,a["planned"],a["attempted"],a["verified"],num(a["wall"]),num(a["cpu"]/max(1,a["attempted"])),
                     num(a["verified"]/a["wall"])] for k,a in battle["panels"].items()])
    if not meta["admit"]:
        lines += ["影子在合格菜单上实际编码并给出 R 报价。全部查验动作带、结算、C 及整菜单 J-B 评分摘要对齐冻结基线。"
                  "整场影子结果用于原生平价和额外成本。解除门槛的整场收益仍未取得。",""]
        return False
    h,n=[battle["panels"].get(k,{}) for k in ("Hard","Natural")]
    complete=all(x.get("verified")==x.get("planned") and x.get("planned") for x in (h,n))
    hard=h.get("partitions",{}).get("Hard")
    ordinary=n.get("partitions",{}).get("Ordinary")
    success=(complete and hard["mean"]>0 and hard["ci95"][0]>=0 and
             hard["counts"]["rescue"]>=hard["counts"]["added"] and ordinary["mean"]>=-.25)
    lines += ["受控原型"+("通过" if success else "未通过")+"事前整场护栏。正式 O96 保持其冻结身份。",""]
    return success


def finish():
    contract=REPO/"docs/m1-rep-13-search-1-contract.md"
    gate=read(OUT/"gate.json")
    prod={p:read(OUT/f"production-{p}.json") for p in ("pilot","main")}
    dev=read(OUT/"dev-entrances.json")
    features=read(OUT/"feature-index.json")
    offline=read(OUT/"offline.json")
    primary=read(OUT/"fit-primary.json")
    battle=read(OUT/"battle.json") if (OUT/"battle.json").exists() else None
    retro=read(OUT/"search0-diagnostic.json") if (OUT/"search0-diagnostic.json").exists() else None
    for p in ("build.json","fixture-build.json"):
        b=read(OUT/p)
        open_pin(b["binary"]);open_pin(b["source"])
    for source in dev["files"]:open_pin(source)
    found={}
    for g in prod.values():
        for row in g["files"]:
            asset=row["asset"]
            if asset["path"] in found:
                assert asset["sha256"]==found[asset["path"]]
            else:
                open_pin(asset);found[asset["path"]]=asset["sha256"]
    for row in features["groups"]: open_pin(row["recipe"])
    open_pin(features["asset"])
    for steps in primary["points"].values():
        for item in steps.values(): open_pin(item["weight"])
    if battle:
        for pack in battle["panels"].values():
            for f in pack["files"]: open_pin(f)
    jobs={}
    for p in sorted((OUT/"jobs").glob("*.json")):
        j=read(p)
        assert j["active_after"]==0
        log=RAW/j["log"]
        jobs[p.name]=dict(receipt=sha(p),raw=pin(log),module=j["module"],args=j["args"],
                          start=j["start"],stop=j["stop"],cpu=j["cpu"],peak_mb=j["peak_mb"],exit=j["exit"],active_after=0)
    lines=["# REP-13-SEARCH-1 · 共享编码与随机边界价值学习","",
           f"基点 `{CLOCK['base']}`。铁甲战士 A10 NoSL 第一幕，v0.113.0。"
           "冻结 U5313、J-B-2048 与 FAST-1 紧凑 O96。正式 C、动作准入和参考部署合同以冻结资产为准。",""]
    prose=OUT/"interpretation.md"
    if prose.exists(): lines+=["## 结论",""]+prose.read_text("utf8").strip().splitlines()+[""]
    lines+=["## 公共输入与原生验收","",
            "C 保持原公开结算边界。R 是原生行动前公开 Board 和一个真实合法动作，输出剩余净战损，W_R 等于当前 HP 减其预测。"
            "同一根多个动作共享 J-B 的 16 维实体嵌入、40 维浅层和玩家／敌人局部增强。"
            "R 读出包括原玩家与战场向量、实际手牌／药水／待选实例、合法目标以及手牌、未知中段、已知牌顶、牌底和弃牌的五个独立池。"
            "冻结的 154,673 参数与新增 23,041 参数共同服务，R 的 476 维输入经 48 维隐层给出一个标量。","",
            "永久 deck 参与旧公共上下文，未知牌池只用战斗实例的公开多重集。药水行动编号绑定原生紧凑下标，瓶位由公开实槽得到。"
            "抽牌请求、支付后能量、原生预览和公开确定效果带独立有效位。抽牌请求与实际抽到的张数分别表达。"
            "未知费用和随机后果不填成已知零。对前缀随机候选，读取确定前缀之后、揭晓之前的公开状态。",""]
    case=[]
    for level,v in gate["fixture"].items():
        for card,x in v["cards"].items():
            labels={"ShrugItOff":"耸肩无视","Skim":"快速检索","BattleTrance":"战斗专注"}
            case.append([level,labels[card],x["paid"],x["payment_energy"],x["draw_request"],
                         "未定" if x["known_block"] is None else x["known_block"],x["mechanism"]])
    lines+=table(["当前能量","原生夹具卡牌","实际费用","支付后能量","公开抽牌请求","确定格挡","屏障"],case)
    lines += [f"在 {len(gate['invariance'])} 个独立公开输入上比较 {gate['native_activity']['conditions']} 次原生条件扰动。"
              f"核对 {gate['native_activity']['target_bindings']} 个带目标动作。"
              "真实随机保持开启，按原生动作和实际公开揭晓恢复下一次 O96。"
              f"三个卡牌夹具使用同原生实现及独立录带重放。另在 {gate['search0_roots']} 个旧现场核对原候选与评分身份。"
              "只更新 R 头的冒烟检查留存冻结 C 全张量等值证据。",""]
    timings=gate["performance"]
    lines += [f"诊断菜单候选数中位数 {median(x['candidates'] for x in timings):g}，"
              f"单 R 编码中位 {median(x['single_ns'] for x in timings)/1e6:.3f} ms，"
              f"整合法菜单共享编码中位 {median(x['menu_ns'] for x in timings)/1e6:.3f} ms。"
              "整场工作器另计完整 R 报价及头前向开销。",""]
    lines+=["## 训练经验与来源隔离","",
            f"训练入口来自 12J 独立核验的自然训练来源。新开发源重新产生 {dev['worlds']} 个世界，独立重放入口。"
            "按来源世界隔离训练与开发。主选根为缺参考且有至少两个完整 D96 的实际 J-B 查询。"
            "默认保留 F、最高 J-B 的 D、近分和机制差异对照。部分根另留 R 或 DR。"
            "F 强制执行实际 Actor 首动作后才重新搜索。原选择与标签独立分片，保留原生动作、公开起点、终局和核验。"
            "训练每路线八个共同世界。开发另用八个不相交样本键。",""]
    for stage,a in prod.items():
        lines+=table(["阶段","训练精英","训练 Boss","开发精英","开发 Boss","尝试续战","核验续战","墙钟秒"],
                 [[stage,a["picked"]["train"]["Elite"],a["picked"]["train"]["Boss"],a["picked"]["dev"]["Elite"],
                   a["picked"]["dev"]["Boss"],a["routes"],a["verified"],num(a["wall"]) ]])
    lines+=table(["正式数据","来源世界","R 项","D 项","尝试续战","核验续战"],
                 [[p,features["worlds"][p],a["r"],a["d"],a["routes"],a["verified"]] for p,a in features["counts"].items()])
    lines += table(["正式数据","F 公共分类或额外边界","根或路线"],
        [[p,k,n] for p,a in features["counts"].items() for k,n in sorted(a.items())
         if k.startswith("F/") or k in ("R","DR")])
    lines += [f"公开特征缓存生成耗时 {features['cache_wall']:.2f} 秒。开发保留用于选点，两批条件样本职责独立。",""]
    primary_report(lines,primary,offline)
    if (OUT/"error-isolation.json").exists(): diagnostic_report(lines,read(OUT/"error-isolation.json"))
    promotion=full_report(lines,battle)
    if retro:
        rows=[]
        limit=str(retro["model"]["threshold"])
        for group,fold in retro["panels"].items():
            m=fold["holdout"]["policy"][limit]
            rows.append([group,m["n"],num(m["gain"]),ci(m["ci"]),f"{m['rescue']}/{m['added']}"])
        lines+=["## SEARCH-0 既有开发诊断","",
                f"对已冻结的 320 根索引过滤现行准入，{retro['admitted']} 根可与已有真实条件标签对照。"
                "模型与阈值已锁定。物理恢复只重新取得公开输入，复用原条件标签。",""]
        lines+=table(["旧面板","适用根","独立减损 HP/根","95%","救回／新增"],rows)
    now=datetime.now().astimezone()
    elapsed=(now-datetime.fromisoformat(CLOCK["start"])).total_seconds()/60
    lines+=["## 归档与回收","",
            f"墙钟 {elapsed:.1f} 分钟。最终原生工作器检查 {len(jobs)} 个 Windows Job，活动数全部为零。"
            "原生副本、条件续战及模型权重以外置 SHA-256 身份绑定。","",
            "[复现入口](../experiments/m1-rep-13-search-1/README.md) · "
            "[数据索引](../experiments/m1-rep-13-search-1/feature-index.json) · "
            "[固定菜单复评](../experiments/m1-rep-13-search-1/offline.json) · "
            "[整场账本](../experiments/m1-rep-13-search-1/battle.json) · "
            "[资产与 Job 指纹](../experiments/m1-rep-13-search-1/archive.json)",""]
    report=REPO/"docs/m1-rep-13-search-1-results.md"
    report.write_bytes(("\n".join(lines).rstrip()+"\n").encode("utf8"))
    ledger={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob("*") if p.is_file() and p.name!="archive.json"}
    save(OUT/"archive.json",dict(clock=CLOCK,elapsed=elapsed,finished=now.isoformat(),
            contract=sha(contract),report=sha(report),ledger=ledger,jobs=jobs,
            sources={p.name:sha(p) for p in HERE.glob("*.py")},verified_raw_production=len(found),
            trained=offline["trained"],promotion=promotion))
    print("archive",len(ledger),len(jobs),len(found),"promotion",promotion,flush=True)


if __name__=="__main__":finish()
