"""Render the research and run ledgers without requiring the training runtime."""
from argparse import ArgumentParser
from collections import Counter

from night_paths import BASE, CONTRACT, OUT, RAW, REPO, arm_directory, historical, read, sha

ARMS=("N1","N2","B","T1","N4")
N5=OUT/"run/N5"
N6=OUT/"run/N6"
DOCS=REPO/"docs"
CASE_NAMES={
    "VANTOM_BOSS":"墨影幻灵","WATERFALL_GIANT_BOSS":"瀑布巨兽","TERROR_EEL_ELITE":"骇鳗",
    "SKULKING_COLONY_ELITE":"珊瑚","PHROG_PARASITE_ELITE":"异蛙寄生虫",
}


def maybe(path,fallback=None):
    return read(path) if path.exists() else fallback


def details(p):
    q=p["outcomes"]["new"]["all"]
    detail=lambda name,key:q[name][key]["value"]
    return (
        detail("absolute","rmse"), detail("absolute","mae"), detail("absolute","bias"),
        detail("group","group_mean_RMSE"), detail("group","centered_RMSE"),
        detail("all_pairs","delta_rmse"), detail("nearest_old","delta_rmse"),
        detail("nearest_old","sign"),detail("nearest_old","tie_abs_prediction"),
        detail("group","chosen_native_HP"),
    )


def ci(value):
    return f'{value["mean"]:+.3f} [{value["ci95"][0]:+.3f}, {value["ci95"][1]:+.3f}]'


def percentage_points(value):
    return f'{100*value["mean"]:+.2f} [{100*value["ci95"][0]:+.2f}, {100*value["ci95"][1]:+.2f}] 个百分点'


def tool_link(s,path):
    prefix="../" if path.is_relative_to(REPO) else "../../"
    root=REPO if path.is_relative_to(REPO) else REPO.parent
    return f"[{s}]({prefix}{path.relative_to(root).as_posix()})"


def battle_line(arm,step,panel,result):
    if panel=="Hard":
        axes=("Elite","Boss","Hard")
        r=result["compared"]["JB"]
        component=" / ".join(f'{r[x]["mean"]:+.3f}' for x in axes)
        key="Hard"
    else:
        axes=("Ordinary","Natural")
        r=result["compared"]["JB"]
        component=" / ".join(f'{r[x]["mean"]:+.3f}' for x in axes)
        key="Natural" if "Natural" in r else "Ordinary"
    data=r[key]
    c=result["complete"]
    old=result["compared"]["old"][key]
    d=data["outcome"]
    return (f'| {arm}/{step:,} | {panel} {c:,} | {data["loss"]:.3f} | {ci(old)} | {ci(data)} | {component} | '
            f'{d["rescued"]}/{d["new_deaths"]} | {data["win"]:.2%} | {data["potion"]:.3f} | '
            f'{data["transitions"]:.1f} | {result["battles_per_second"]:.2f} |')


BATTLE_TITLE=(
    "| 臂/步 | 面板 | 净战损 | 比旧 C 减损〔95%〕 | 比 J-B 减损〔95%〕 | J-B 分项减损 | 救回/新增死亡 | 胜率 | 耗药/场 | 转移/场 | 场/秒 |",
    "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
)


def value_report():
    per_arm={}
    histories={}
    fits={}
    predictions={}
    for a in ARMS:
        root=arm_directory(a)
        histories[a]=sorted((root/"prediction").glob("*.json"))
        fits[a]=maybe(root/"end.json",maybe(root/"live.json",{}))
        predictions[a]=[(r["step"],r) for f in histories[a] if (r:=read(f))]
        per_arm[a]=maybe(root/"battle-full.json")
    stock=maybe(OUT/"value/ordinary/index.json",{})
    sample=maybe(OUT/"value/sample-audit.json",{})
    matched=maybe(OUT/"value/paired-order.json",{})
    review=maybe(OUT/"value/review.json",{})
    backend=maybe(N5/"backend.json")
    lines=["# REP-12-TEMP-2C-NIGHT · 价值网络诊断","",
           f"基点 `{BASE}`。U5313、O96 和原生结算合同来自 TEMP-2B。本轮使用已打开的开发面板及历史诊断病例。", "",
           "## 学习完成量和恢复身份","",
           "| 臂 | 累计或新增更新 | 完成目标 | 正式耗时秒 | 实际裁剪率 | 末段近分 RMSE | 恢复发布点数 |",
           "| --- | ---: | --- | ---: | ---: | ---: | ---: |"]
    for a in ARMS:
        x=fits[a]
        pred=predictions[a]
        points=len(list((arm_directory(a)/"points").glob("*.json")))
        near=f"{details(pred[-1][1])[6]:.3f}" if pred else "缺"
        if x.get("updates"):
            clippercent=f'{x["clipped"]/x["updates"]:.2%}'
        else:
            clippercent="—"
        lines.append(f"| {a} | {x.get('step',0):,} | {x.get('target','待定')} | {x.get('wall',0):.1f} | {clippercent} | {near} | {points} |")
    lines.extend(["",
      "N1/N2 从同一 T0-32768 恢复完整权重、优化器、采样器和随机数。B/T1 使用冻结原权重和相同的前 32,768 个训练批次。"
      "N4 步数为相对父模型的实际新增量。N2 的部署与 nearest_old 一对权重为 3，其余五对为 0.6。所有臂保持 FP32。",""])
    if matched and sample:
        lines.append("逐 512 步的真实采样序列与原采样器重建匹配。"
                     f"原 TEMP-2B 的 {len(sample['matched_archived_sampler_steps'])} 个采样器恢复点和 "
                     f"{sample['nearest_provenance']['groups']:,} 个正式近分候选身份已逐项核对。"
                     "每臂实际检查数见配对顺序账本。")
    lines.extend(["","## 公开同根预测学习曲线","",
          "原开发 1,024 组与旧 Elite 留出 191 组独立记录。指标为单次真实 MC 差。预测原生收益、遭遇、房间、类别、分差、"
          "阶段和条件机制分层保留在各检查点。双侧区间按来源世界聚类。","",
          "![价值训练、预测及原生筛选](../experiments/m1-rep-12-temp-2c-night/first/value-curves.png)","",
          "| 臂/步 | RMSE/MAE/偏差 | 组均 RMSE | 中心化 | 六对差 RMSE | 近分差 RMSE | 近分非零符号 | 近分真实平局预测差绝对值 | 预测首选实际 HP |",
          "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    def prediction_line(a,p):
        u,v,w,g,c,pair,near,sign,tie,chosen=details(p)
        return f"| {a} | {u:.3f}/{v:.3f}/{w:+.3f} | {g:.3f} | {c:.3f} | {pair:.3f} | {near:.3f} | {sign:.1%} | {tie:.3f} | {chosen:.3f} |"
    for k in ("old","JB","08192","32768"):
        d=read(historical.OUT/"prediction"/(k+".json"))
        lines.append(prediction_line("TEMP-2B "+k,d))
    for a in ARMS:
        for step,p in predictions[a]:
            lines.append(prediction_line(f"{a}/{step:,}",p))
    lines.extend(["","## 完整原生实战","",
        "筛选为 Hard 256 场与普通 128 场。完整开发为 Hard 1,024 与 Natural 481，Hard 使用 Elite/Boss 等权。"
        "Hard 的分项顺序为 Elite/Boss/Hard，Natural 为 Ordinary/Natural。救回和新增死亡相对 J-B。"
        "正减损表示真实终局保留更多 HP。","",*BATTLE_TITLE])
    base=read(historical.OUT/"battle-full.json")
    for panel,result in base["panels"].items():
        lines.append(battle_line("原T0",base["step"],panel,result))
    for a,r in per_arm.items():
        if r:
            for panel,result in r["panels"].items():
                lines.append(battle_line(a,r["step"],panel,result))
    lines.extend(["","### 选点和完整面板护栏","",
        "| 臂/步 | 筛选合格 | 完整开发护栏 | 完整 Hard 对 J-B 区间下界 |",
        "| --- | --- | --- | ---: |"])
    for a,r in per_arm.items():
        if not r:
            continue
        selected=read(arm_directory(a)/"selection.json")
        x=r["panels"]["Hard"]["compared"]["JB"]["Hard"]
        o=x["outcome"]
        ordinary=r["panels"]["Natural"]["compared"]["JB"]["Ordinary"]["mean"]
        gate=x["mean"]>0 and o["rescued"]>=o["new_deaths"] and ordinary>=-.25
        lines.append(f'| {a}/{r["step"]:,} | {"通过" if selected["qualified"] else "描述性最佳"} | '
                     f'{"通过" if gate else "未通过"} | {x["ci95"][0]:+.3f} |')
    lines.append("")
    lines.append("筛选未合格的点保留用于描述。区间仍覆盖零的结果继续作为研究候选。各臂按遭遇的精英、Boss、普通结果保存在分面账本。")
    lines.extend(["","### 固定 O96 的单场成本","",
      "| 臂 | 面板 | CPU 秒/场 | 工作器累计编码毫秒/场 | 价值前向毫秒/场 | 独立重放毫秒/场 | 墙钟秒 |",
      "| --- | --- | ---: | ---: | ---: | ---: | ---: |"])
    for a,rec in (("原T0",base),*per_arm.items()):
        if not rec:
            continue
        for panel,r in rec["panels"].items():
            times=r["timing"]
            cost=r["complete"]
            fields=("legacy_encode_ns","public_reconstruct_ns","temporal_pack_ns","condition_pack_ns")
            pack=sum(times.get(k,0) for k in fields)/1e6/cost
            network=times.get("value_forward_ns",0)/1e6/cost
            proof=times.get("proof_s",0)*1000/cost
            lines.append(f'| {a} | {panel} | {r["cpu_seconds"]/cost:.3f} | {pack:.1f} | {network:.1f} | {proof:.1f} | {r["wall"]:.1f} |')
    lines.extend(["","### 预设实战筛选","",*BATTLE_TITLE])
    for a in ARMS:
        for step,run in sorted(maybe(arm_directory(a)/"battle-screen.json",{}).items(),key=lambda p:int(p[0])):
            for panel, result in run.items():
                lines.append(battle_line(a,int(step),panel,result))
    lines.extend(["","## 近分目标、时间递推与数据分布",""])
    def spec(a):
        p=predictions[a]
        return [details(p[0][1]),details(p[-1][1])] if p else None
    n1,n2,b,t1=(spec(a) for a in ("N1","N2","B","T1"))
    if n1 and n2:
        lines.append(f"同源续训末点近分差 RMSE 为 N1 {n1[-1][6]:.3f}、N2 {n2[-1][6]:.3f} HP。"
                     f"绝对 RMSE 为 {n1[-1][0]:.3f} 与 {n2[-1][0]:.3f} HP。"
                     "实战选点与可部署菜单改选决定这些预测差异的应用边界。")
        paired=maybe(OUT/"value/matched-comparisons.json",{})
        end=paired.get("N2/65536-N1/65536",{}).get("prediction",{}).get("new",{}).get("all",{})
        if end:
            lines.append(f"末点 N2−N1 的近分 RMSE 配对差为 {ci(end['changes']['near_rmse'])} HP，按 3,000 次来源世界聚类抽样。")
    if b and t1:
        lines.append(f"等更新末点绝对 RMSE 为旧结构 B {b[-1][0]:.3f}、T1 {t1[-1][0]:.3f} HP。"
                     f"近分差分别为 {b[-1][6]:.3f} 与 {t1[-1][6]:.3f} HP。"
                     "B/T0 的差同时涉及结构及输入，T1/T0 保持时间输入一致。")
    t1_curve=[x for x in fits["T1"].get("curve",[]) if "recurrence_HP_rms" in x]
    if t1_curve:
        x=t1_curve[-1]
        lines.append(f"末次 T1 日志的递推投影范数 {x['recurrence_projection_l2']:.4f}，内部更新梯度范数 "
                     f"{x['update_gradient_l2']:.4f}，在同一批次移除递推贡献的预测 RMS 差 {x['recurrence_HP_rms']:.3f} HP。"
                     "四个记忆与更新尺度、不同损失项梯度及夹角保留在逐步账本。公开输入扰动只用于非部署前向诊断。")
    for a in ARMS:
        if predictions[a]:
            mid,p0=min(predictions[a],key=lambda y:details(y[1])[6])
            lines.append(f"{a} 的独立近分 RMSE 最低点为 {mid:,} 步，{details(p0)[6]:.3f} HP。")
    for room,v in sample.get("concentration",{}).items():
        lines.append(f"{room} 有 {v['groups']:,} 组，分布于 {v['fights']:,} 场和 {v['worlds']:,} 个世界。"
                     f"每场最多 {v['fight_max']} 组，四候选终局同 HP {v['same_HP_all_four']:,} 组，"
                     f"部署与近分备选同 HP {v['near_ties']:,} 组。")
    lines.extend(["","## 普通战斗恢复与部署选择",""])
    if stock:
        l=stock["counts"]
        lines.append(f"普通训练池收录 {l.get('verified',0):,} 场与 {l.get('C',0):,} 个公开 C，覆盖 {stock['worlds']:,} 个新训练世界。"
                     f"死亡 {l.get('deaths',0):,} 场。Frozen 旧 C、U5313、O96 与独立整带核验共同绑定，标签是实际结算。")
    mix=maybe(arm_directory("N4")/"parent.json")
    if mix:
        lines.append(f"N4 从 {mix['winner']['name']} 的 {mix['winner']['step']:,} 步恢复模型和优化器。"
                     "混合权重固定为 Hard G 0.4、Hard N 0.35、普通 0.25。")
    if backend:
        candidate=backend["candidate"]
        if candidate:
            lines.append(f"进入共同开局迁移对照的价值研究臂为 {candidate['arm']}/{candidate['step']:,}。"
                         f"最终整幕采用后端 {backend['winner']}。")
        else:
            lines.append(f"完整开发护栏未给出价值研究候选，整幕在 A、B 的共同面板后选择了 {backend['winner']}。")
    if review:
        lines.extend(["","## 搜索与机制诊断",""])
        labels=set()
        for case in next(iter(review["historical"].values()),[]):
            labels.add(CASE_NAMES.get(case["case"]["enc"],case["case"]["enc"]))
        lines.append("同一公开候选重评保留了 "+("、".join(sorted(labels)) if labels else "五场已打开病例")+" 的实际候选和随机屏障口径。")
        for row in review["new_boss"]:
            lines.append(f'- {row["enc"]}，入口 {row["id"]}，所选臂与 J-B 实际终局 {row["HP"]} HP。'
                         f'累计 {row["candidates"]:,} 个候选，缺部署参考的随机屏障 {row["random_barriers"]} 个，'
                         f'有参考的排序改选 {row["ranked_differently"]} 个。')
        lines.append("归档候选证明可部署性和排序差异。候选缺席与真实配对续战噪声保留独立口径。")
    lines.extend(["","## 账本","", " · ".join([
        tool_link("冻结合同",CONTRACT),tool_link("各臂原始曲线与筛选",OUT/"value"),
        tool_link("采样配对验证",OUT/"value/paired-order.json"),tool_link("普通经验索引",OUT/"value/ordinary/index.json"),
        tool_link("诊断现场",OUT/"value/review.json"),
    ]),"",
      "恢复和复评使用 `engine/TemporalNight/launch.py` 的 Windows Job 入口。价值阶段分别调用 "
      "`value_train N1 N2 B T1`、`value_eval prediction`、`value_eval battle`、"
      "`ordinary` 和 `mixed_value`。`value_audit` 核对采样恢复点和配对元数据。"
      "各臂 `freeze.json`、`points` 及外置权重指纹共同绑定复现身份。"])
    return lines


def n5_line(name,row):
    n=row["allocated"]
    b=row["boss_reached"]
    difference=row.get("vs_initial")
    w=percentage_points(difference) if difference else "—"
    hp=row["hp_on_clear"]
    loss=row["loss_per_verified"]
    return (f'| {name} | {row["clears"]}/{n}（{row["clears"]/n:.2%}） | {b/n:.2%} | {row["boss_wins"]/max(1,b):.2%} | '
            f'{format(hp,".2f") if hp is not None else "—"} | {format(loss,".2f") if loss is not None else "—"} | '
            f'{row["verified"]} | {row["worlds_per_second"]:.2f} | {w} |')


def full_line(tag,row):
    n=row["A_allocated"]
    blocked=sum(v for k,v in row["status"].items() if k.startswith("Unresolved"))
    return (f'| {tag} | {row["full_wins"]}/{n}（{row["full_wins"]/n:.2%}） | {row["act_seen"]} | {row["boss_seen"]} | {row["boss_pass"]} | '
            f'{row["mean_floor"]:.3f} | {row["status"].get("Death",0)} | '
            f'{blocked} | '
            f'{sum(row["status"].get(k,0) for k in ("ReplayFailure","EngineeringFailure","UnattemptedAtCutoff"))} | '
            f'{row["verified"]} | {row["seconds"]:.1f} |')


def quantile_triplet(seq):
    vals=sorted(seq)
    if not vals:
        return "—"
    return " / ".join(str(vals[round((len(vals)-1)*p)]) for p in (.1,.5,.9))


def resource_rows(record, *, act_one):
    rows=[]
    for pin in record["files"]:
        path=RAW/pin["path"]
        assert sha(path)==pin["sha256"]
        for row in read(path)["rows"]:
            if act_one:
                if row.get("clear"):rows.append(row)
            elif row["verified"] and row["course"]=="A":
                rows.append(row)
    return rows


def resource_table(name,record,*,act_one):
    rows=resource_rows(record,act_one=act_one)
    if not rows:
        return []
    inv="inventory" if act_one else "resources"
    shape=[len(x[inv]["deck"]) for x in rows if x.get(inv)]
    relics=[len(x[inv]["relics"]) for x in rows if x.get(inv)]
    potions=[len(x[inv]["potions"]) for x in rows if x.get(inv)]
    levels=[sum(level>0 for _,level in x[inv]["deck"]) for x in rows if x.get(inv)]
    hps=[x["hp"] for x in rows]
    used=[x["potions"] if act_one else sum(x["replay"]["drinks"]) for x in rows]
    return [f"| {name} | {len(rows):,} | "+" | ".join(quantile_triplet(s) for s in (hps,shape,levels,relics,potions,used))+" |"]


def full_paired(now,old):
    import numpy as np
    from act_native import WORLDS
    start,n=WORLDS["N6-dev"]
    def from_files(data):
        rows={}
        for pin in data["files"]:
            path=RAW/pin["path"]
            assert sha(path)==pin["sha256"]
            for r in read(path)["rows"]:
                assert r["course"]=="A" and r["seed"] not in rows
                rows[r["seed"]]=r
        matrix=[]
        for s in range(start,start+n):
            r=rows.get(s,{})
            matrix.append([r.get("status")=="Victory", r.get("act",0)>=2, r.get("act",0)>=3,
                           sum(p in r.get("passed",[]) for p in (1,2,3,4)), r.get("floor",0)])
        return np.asarray(matrix,np.float64)
    delta=from_files(now)-from_files(old)
    sample=np.random.default_rng(20261206).integers(n,size=(3000,n))
    estimates=delta[sample].mean(1)
    return [dict(mean=float(p),ci95=np.quantile(e,[.025,.975]).tolist())
            for p,e in zip(delta.mean(0),estimates.T,strict=True)]


def run_report():
    backend=maybe(N5/"backend.json",{})
    first=maybe(N5/"learning.json",{})
    second=maybe(N6/"learning.json",{})
    specs=maybe(N6/"contract.json",{})
    bridge=maybe(N6/"bridge.json",{})
    docs=["# REP-12-TEMP-2C-NIGHT · 第一幕与完整跑局","",
       "第一幕历史冻结开放搜索基线通过 2,780/4,096（67.87%）。REP-12C 研究挑战者为 702/1,024（68.55%）。"
       "REP-10A 的已核验历史首胜是训练供体，独立新开局历史口径单列。本轮的开发结果使用新的共同开局。","",
       "![第一幕与整局原生开发曲线](../experiments/m1-rep-12-temp-2c-night/first/run-curves.png)","",
       "## 第一幕冻结迁移与选择","",
       "| 策略 | 全尝试通过 | Boss 抵达 | 条件击破 | 通关剩余 HP | 净战损/已核验局 | 独立核验 | 局/秒 | 对训练起点通过差〔95%〕 |",
       "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name,row in backend.get("results",{}).items():
        docs.append(n5_line(name,row))
    if backend:
        docs.extend(["",f"正式训练冻结后端 **{backend['winner']}**。配对区间按共同自然世界重抽。"
                    "A 使用历史正式开放搜索与旧 C，B 使用 J-B-2048 / O96，C 的价值身份及预算见冻结面板。"
                    "B-XL@32000 只接管原生支持的选牌与跳过菜单，地图、事件、篝火、商店与其它资源取舍由冻结 REP-5 执行。"])
        if backend.get("paired"):
            docs.extend(["",*[f"- {a} 通过率差为 {percentage_points(b)}。" for a,b in backend["paired"].items()]])
    c_retry=maybe(N5/"backend-recovery.json")
    if c_retry:
        docs.extend(["","C 的首次迁移遇到评分模块重名和 Windows 临时文件占用。失败分片保留在工程账本。"
                     "修复后用同一权重和同一批开局完成独立重放，后端选择仍为 B。"
                     "C 的重试计时与两条原版基线分别记录。"])
    docs.extend(["","## 第一幕局外训练","",
         "B-XL 沿用观测终局 BCE、世界等权和原 AdamW。在每一代新世界只给已执行选择分配已决结算。"
         "保留死亡、未决和工程失败的开局分母。BCE 使用选牌状态，战斗搜索动作完全由固定后端执行。","",
         "| 检查点代 | 全尝试通过 | Boss 抵达 | 条件击破 | 通关剩余 HP | 净战损/已核验局 | 独立核验 | 局/秒 | 对训练起点通过差〔95%〕 |",
         "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for tag,row in sorted(first.get("points",{}).items(),key=lambda p:int(p[0])):
        docs.append(n5_line(tag,row))
    complete_first={int(k) for k in first.get("points",{})}
    for file in sorted(N5.glob("dev-*.json")):
        token=file.stem.rsplit("-",1)[-1]
        if token.isdecimal() and int(token) not in complete_first:
            row=read(file)
            docs.append(n5_line(f"{int(token)}〔未纳入选模〕",row))
    points5=[read(x) for x in sorted((N5/"points").glob("*.json"))]
    if points5:
        docs.extend(["",f"实际生产 {sum(x.get('rollout',0) for x in points5):,} 个训练开局，"
                    f"采样局外决定 {sum(x.get('online_decisions',0) for x in points5):,} 次，"
                    f"训练呈现 {sum(x.get('effective',0) for x in points5):,} 次，完成 {points5[-1]['optimizer_updates']:,} 次优化更新。"
                    f"最佳开发代为 {first.get('best','待定')}，末代 {points5[-1]['generation']}。"])
        if any((RAW/"run/N5/train-006").glob("*.repair.json.gz")):
            docs.append("第 6 代恢复时补做了断管后尚未执行的分配，已核验分片原样保留。"
                        "发生冻结 O96 候选 C 一致性断言的种子单列为工程失败，N5 的全尝试分母继续保留该记录。")
    stage_stop=maybe(N5/"stage-stop-decision.json")
    if stage_stop:
        tests="、".join(stage_stop["paired_checks"])
        docs.extend(["",f"第 {tests} 代的完整配对开发区间上界均低于训练起点。"
            f"N5 在保存第 {stage_stop['durable_generation']} 代后收尾，"
            "向 N6 交接原冻结 B-XL 选牌权重及已通过整幕迁移的 J-B-O96。"])
    docs.extend(["","## 完整 NoSL 跑局",""])
    if bridge:
        docs.append(f"第一幕原生迁移 {sum(map(len,bridge['act1_exact'].values()))} 个策略×世界逐动作一致。"
                    f"完整路线验证新开局 {len(bridge['checked'])} 个，另核对一个自然晚期入口与其完整前缀。")
    archived=maybe(N6/"historical-terminal.json",bridge.get("historical_terminal"))
    if archived:
        docs.append(f"历史首胜作机制复放，共 {archived['steps']} 个合法动作，原生历史首胜未纳入本轮新开局指标。")
    if specs:
        docs.append(f"第一幕使用 N5 后端 {specs['backend']}，第二、三幕及最终 Boss 使用原生 U5313 贪心。"
                    "原生地图、商店、事件及非接管动作仍由 REP-5 执行。"
                    "完整 Critic 从独立初始化学习真实奖励，PPO 只使用真实采样的局外选牌行为概率。"
                    "B 类从已核验自然训练前缀继续，统计独立于 A 类新开局。")
    docs.extend(["","| 检查点代 | A 胜/全分配 | 三幕抵达 | Boss 1–4 抵达 | Boss 1–4 打过 | 平均楼层 | 死亡 | 原生未决 | 工程/未执行 | 核验 | 墙钟秒 |",
                 "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for tag,row in sorted(second.get("evaluations",{}).items(),key=lambda p:int(p[0])):
        docs.append(full_line(tag,row))
    complete_second={int(k) for k in second.get("evaluations",{})}
    for file in sorted((N6/"phases").glob("dev-*.json")):
        token=file.stem.rsplit("-",1)[-1]
        if token.isdecimal() and int(token) not in complete_second:
            docs.append(full_line(f"{int(token)}〔未纳入选模〕",read(file)))
    if len(complete_second)>1 and 0 in complete_second:
        latest=max(complete_second)
        evaluations=second["evaluations"]
        p=full_paired(evaluations[str(latest)],evaluations["0"])
        docs.extend(["",f"最近已配对完整开发点第 {latest} 代相对起点的第三幕抵达差为 {percentage_points(p[2])}，"
             f"平均楼层差为 {ci(p[4])}。区间对 256 个共同开发开局重抽 3,000 次。"])
    points6=[read(x) for x in sorted((N6/"points").glob("*.json"))]
    if points6:
        stages=Counter();starts=Counter();decisions=0; updates=0; rate_time=0.
        for q in points6:
            x=q["stats"]
            if not x:
                continue
            stages.update(x["course"])
            for kind in ("A","B"):
                starts[kind]+=x["counts"][kind+"_allocated"]
            starts["A_wins"]+=x["counts"]["full_wins"]
            starts["B_wins"]+=x["counts"]["continuation_wins"]
            decisions+=x["update"]["unique"]
            updates+=x["update"]["batches"]
            rate_time+=x["elapsed"]
        docs.extend(["",f"完成 {points6[-1]['generation']} 个已提交训练代，最佳开发代为 {second.get('best','待定')}。"
                     f"A 类 {starts['A']:,} 局，训练供体全胜 {starts['A_wins']:,} 局。"
                     f"B 类 {starts['B']:,} 局，续局胜 {starts['B_wins']:,} 局。共 {decisions:,} 个有效局外决定、"
                     f"{updates:,} 次 PPO minibatch 更新，含原生采样的有效决定吞吐 {decisions/max(rate_time,1):.2f}/秒。"
                     f"章节与课程明细为 {dict(stages)}。"])
    wins=sorted((RAW/"run/N6/victories").glob("*.json.gz"))
    if wins:
        docs.extend(["","### 新胜局原生证据","",*[f"- {tool_link(path.name,path)}" for path in wins]])
    resources=[]
    if first.get("points"):
        n=str(first.get("best",0))
        resources+=resource_table(f"N5/{n} 通关者",first["points"][n],act_one=True)
    if second.get("evaluations"):
        n=str(second.get("best",0))
        resources+=resource_table(f"N6/{n} 全部已核验 A 开局",second["evaluations"][n],act_one=False)
    if resources:
        docs.extend(["","## 构筑与资源分布","",
            "各列按 P10 / P50 / P90 显示。第一幕只统计实际通过者，整局保留已核验死亡的终止资源。","",
            "| 开发口径 | n | 终止 HP | 牌组大小 | 升级牌 | 遗物 | 留存药水 | 实际耗药 |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            *resources])
    raw_failure=maybe(N6/"bridge-failure.json")
    if raw_failure and not bridge:
        docs.extend(["","完整桥接尚未过验收。失败账本保留实际错误及已检查的原生前缀。"])
    corrected=(RAW/"run/N6/dev-000")
    if any(corrected.glob("*-recovered.json.gz")):
        docs.extend(["","水晶球事件原生状态返回未决。独立审计从物理种子重放所有已执行动作，"
                     "额外的失败尝试另记其物理编号。原拒绝分片与纠正分片均保留。"
                     "修复从已有动作带生成，未决开局不进入真实终局标签。"])
    docs.extend(["","## 资源、恢复与复现","",
         "阶段全部由绝对截止与 Windows Job 监督。冻结权重、可恢复优化器、采样器及真实逐局结果可从本地索引和相邻 sts2-assets 校验。",
         "启动入口为 `engine/TemporalNight/launch.py run act_train train` 和 "
         "`engine/TemporalNight/launch.py run full_train`。恢复从该阶段最后一个已提交的 `points` 收据继续，"
         "已核验的原生分片以固定种子、行为权重及动作带识别。独立权重加载验收在各阶段 `recovery.json`。",
         "",
         " · ".join([tool_link("共同种子合同",OUT/"run/worlds.json"),tool_link("第一幕检查点",N5/"points"),
                     tool_link("整局检查点",N6/"points"),tool_link("训练和评测分片",N6/"phases"),
                     tool_link("Job 账本",OUT/"jobs")])])
    return docs


def write(path, lines):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(("\n".join(lines).rstrip()+"\n").encode("utf8"))


if __name__ == "__main__":
    parser=ArgumentParser()
    parser.add_argument("--draft",action="store_true")
    args=parser.parse_args()
    folder=RAW/"reports" if args.draft else DOCS
    write(folder/"m1-rep-12-temp-2c-night-results.md",value_report())
    write(folder/"m1-rep-12-temp-2c-night-run-results.md",run_report())
