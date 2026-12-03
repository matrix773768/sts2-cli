"""Write the research report from the sealed and verified machine ledgers."""
from contract import *
from report_scale import pct,delta,table
def ref(f,t):return f"[{t}](../experiments/m1-rep-11d/{f})"
def estimate(p):return f"{p['mean']:+.5f} [{p['ci95'][0]:+.5f}, {p['ci95'][1]:+.5f}]"
def main():
    conf=read(OUT/"confirm.json");mil=read(OUT/"milestone.json");dev=read(OUT/"development.json");dp=read(OUT/"development-paired.json")["metrics"]
    seal=read(OUT/"sealed.json");c=read(OUT/"compute.json");model=read(OUT/"model-index.json");curve=read(OUT/"B-XL-curve.json")
    A=conf["arms"];index=seal["index"];p=conf["paired"]["C minus A"];n=conf["n"];net=p["gains"]-p["losses"];bce=dp["bce"]
    labels={"A":"11C 历史 Best","B":"11C Latest","C":"新增区间 Best","D":"实际训练终点"}
    if p["ci95"][0]>0 and bce["ci95"][1]<0:
        verdict="继续训练同时改善了独立自然状态预测和实际选牌后的第一幕通过率。"
    elif p["ci95"][1]<0 and bce["ci95"][0]>0:
        verdict="继续训练后的独立开发预测和正式通过率均下降，呈现过拟合迹象。"
    elif p["ci95"][1]<0:
        verdict="新增区间 Best 的实际通过率下降。"+("独立开发 BCE 有改善，预测与决策指标呈相反走势。" if bce["ci95"][1]<0 else "独立开发 BCE 的变化方向仍不确定。")
    elif p["ci95"][0]>0:
        verdict="继续训练提高了实际第一幕通过率。独立开发 BCE 未同步显示明确改善。"
    elif bce["ci95"][1]<0:
        verdict="独立自然状态预测改善，实际过幕收益与平台期相容。"
    else:
        verdict="目前证据不足以确认继续训练带来预测和实际选牌能力的共同增长。"
    uncertain=p["ci95"][0]<=0<=p["ci95"][1]
    display=lambda k:f"{labels[k]}@{index[k]['step']:,}"
    secs=["# REP-11D　固定自然经验库存上的充分训练","",
        f"**{verdict}** 在 {n:,} 个全新共同自然世界上，新增区间 Best（C，第 {index['C']['step']:,} 步）击破 {A['C']['clears']:,} 次 Boss，冻结 11C Best（A，第 32,000 步）击破 {A['A']['clears']:,} 次。C − A 的同世界配对差为 **{delta(p)} 个百分点**，净过幕数 **{net:+,}**。方括号给出双侧 95% 区间。","",
        f"从第 32,768 步起实际新增 {c['new_updates']:,} 次更新，累计 {seal['end']:,} 步。全程开发 Best 为第 {seal['all_time_best_step']:,} 步。新增独立开发面板上，C − A 的自然 BCE 为 {estimate(bce)}，Brier 差为 {estimate(dp['brier'])}（均按世界配对，误差越低越好）。正式检验比较的是同一选点规则选出的两个冻结权重。"+ref("development-paired.json","预测配对账本"),"",
        "## 独立原生确认","",
        table(["策略","累计步","击破 / 全尝试","通过率","抵达 Boss","抵达后击破率","Boss 前死亡","技术未决"],
            [[k+" "+labels[k],f"{index[k]['step']:,}",f"{v['clears']:,} / {n:,}",pct(v["rate"]),pct(v["reach_rate"]),pct(v["conditional_clear"]),v["pre_boss_death"],len(v["technical"])] for k,v in A.items()]),"",
        table(["配对比较","仅前者通过","仅后者通过","通过率差及 95% 区间（百分点）"],
            [[k.replace(" minus "," − "),v["gains"],v["losses"],delta(v)] for k,v in conf["paired"].items()]),"",
        "分母包括全部尝试。每个自然世界贡献一个通过指示量差，区间用世界间标准误的 1.96 倍。技术未决单列。主检验为 C − A，其余比较和分层均用于诊断，区间未经多重比较校正。一次训练轨迹的区间只覆盖冻结权重下的世界抽样差异。"+ref("confirm.json","逐世界分片、全部配对与各 Boss 区间"),"",
        "### 六种第一幕 Boss","",
        "按开局 Boss 身份分组。各单元格依次列出全尝试击破数及通过率、抵达率、抵达后的击破率。","",
        table(["Boss","共同世界","A","B","C","D"],
              [[b,A["A"]["boss"][b]["n"],*[f"{z['clears']}（{pct(z['rate'])}） / {pct(z['boss_reached']/z['n'])} / {pct(z['conditional_clear'])}" for z in [A[k]["boss"][b] for k in A]]] for b in sorted(A["A"]["boss"])]),"",
        "### 选牌与推理","",
        table(["策略","选牌菜单","改选率","跳过率","投影回退率","毫秒 / 可评价菜单","毫秒 / 开局"],
             [[k,f"{v['decisions']['choices']:,}",pct(v["change_rate"]),pct(v["skip_rate"]),pct(v["fallback_rate"]),f"{v['inference_ms_menu']:.3f}",f"{v['inference_ms_world']:.3f}"] for k,v in A.items()]),"",
        "改选参照各臂实际到达状态中的 REP-5 贪心动作。改选、跳过及回退均以全部选牌决定为分母。计时为原生工作器的评价请求往返，含序列化、CPU 特征打包、前向和响应。战斗沿用 U5313 贪心，非接管动作沿用 REP-5。","",
        "## 固定检查点的实际能力曲线","",
        "固定使用 REP-11C 的 1,024 个里程碑开发世界。每个检查点在同一批自然开局从头实跑，正式确认使用独立世界。",""]
    steps=list(mil["arms"]);mr=mil["arms"];mp=mil["paired"]
    secs.extend([table(["累计更新","第一幕击破","通过率","相对 32,768 步（百分点）","相对上一里程碑（百分点）"],
              [[f"{int(s):,}",mr[s]["clears"],pct(mr[s]["rate"]),delta(mp[s+" minus "+steps[0]]) if i else "基线",
                delta(mp[s+" minus "+steps[i-1]]) if i else "—"] for i,s in enumerate(steps)]),"",
        "![训练误差与固定检查点实际通过率](../experiments/m1-rep-11d/learning-curves.svg)","",
        ref("milestone.json","原生里程碑及区间")+" · "+ref("B-XL-curve.json","每 256 步完整学习曲线"),"",
        "## 历史与独立开发面板","",
        "新增独立自然面板复用 24,575 个已决世界的 49,150 个状态。历史面板复用 8,192 个开发世界及 1,081 个反事实菜单。排序正确率只计观察胜负不同的候选对，同一菜单等权。下表列出所有不同权重。",""])
    ordered=sorted(seal["unique"],key=lambda u:seal["unique"][u]["step"])
    def devrow(uid):
        v=dev[uid];nat=v["independent"]["all"];h=v["historical"]
        roles=[key for key in ("A","B","C","D","all-time-best") if index[key]["uid"]==uid]
        return [f"{seal['unique'][uid]['step']:,}"," / ".join(roles) or "固定里程碑",*[f"{nat[k]:.5f}" for k in ("bce","brier","ece")],
            f"{h['natural']['all']['bce']:.5f}",f"{h['value_difference_rmse']:.5f}",pct(h["pair_accuracy"]),pct(h["menu_accuracy"])]
    secs.extend([table(["步数","角色","独立自然 BCE","Brier","十箱 ECE","历史自然 BCE","同根差 RMSE","异果对正确率","菜单等权正确率"],[devrow(k) for k in ordered]),"",
        "独立自然 BCE 分层如下。完整账本同时保留所有权重的分层 Brier、ECE、校准箱、历史反事实结果及逐候选预测。","",
        table(["分层","状态数","A","B","C","D"],
             [[s,dev[index["A"]["uid"]]["independent"][s]["n"],*[f"{dev[index[k]['uid']]['independent'][s]['bce']:.5f}" for k in A]]
              for s in sorted(dev[index["A"]["uid"]]["independent"]) if s!="all"]),"",ref("development.json","开发指标与预测文件索引"),"",
        "## 恢复、封存与计算","",
        f"库存固定为 262,144 个世界，229,345 个有效训练世界。恢复 B-XL@32768 Latest 的完整权重、AdamW 状态、抽样器与历史学习曲线。原 REP-11C 的 FP32 前向、BCE、batch 96、每批一次 AdamW、学习率及权重衰减 0.001、梯度范数上限 2、均匀抽世界及选牌后状态抽样均沿用。网络参数 {model['parameters']:,}。"+ref("source-audit.json","数据核验")+" · "+ref("model-index.json","模型及冻结策略索引"),"",
        "每 256 步基于最初 2,048 个开发世界计算自然 BCE 与菜单等权反事实 BCE 的算术平均，以最低分选点，同分取最早。新增区间与全程 Best 分别维护。确认世界分配和主检验在训练开始时固定，模型在读取正式结果前封存，同张量权重可合并实跑。"+ref("protocol.json","预定合同")+" · "+ref("sealed.json","封存记录"),"",
        f"训练设备为 {c['training_device']}。本轮 {c['actual_256_windows']} 个 256 步窗口，每个窗口含选点与落盘的实际时长最短 / 中位 / 最长为 {c['actual_window_seconds']['min']:.2f} / {c['actual_window_seconds']['median']:.2f} / {c['actual_window_seconds']['max']:.2f} 秒。训练结束时剩余 {c['seconds_remaining_when_training_finished']/60:.1f} 分钟。正式确认 {c['confirm_native_runs']:,} 次实跑，里程碑 {c['fixed_native_runs']:,} 次，归档时累计用时 {c['elapsed_to_archive_seconds']/60:.1f} 分钟（总预算 165 分钟）。"+ref("block-timings.json","逐窗口耗时")+" · "+ref("compute.json","计算账本")+" · "+ref("frozen-after.json","历史资产核验"),""])
    if uncertain:
        secs[4:4]=["主检验仍允许区间内的小幅获益或退化。本轮未预设等效界值，单次训练与确认也不足以判定架构上限。",""]
    endgap=mp[steps[-1]+" minus "+steps[0]] if len(steps)>1 else None
    if endgap:
        i=secs.index("## 历史与独立开发面板")
        secs[i:i]=[f"在这 1,024 个共同开发开局中，固定起点与末步的通过率分别为 {pct(mr[steps[0]]['rate'])} 和 {pct(mr[steps[-1]]['rate'])}，末步相对起点的配对差为 {delta(endgap)} 个百分点。该诊断面板与正式主检验采用不同的世界和检查点。",""]
    i=secs.index("### 六种第一幕 Boss")
    dc=conf["paired"]["D minus C"];db=conf["paired"]["D minus B"]
    secs[i:i]=[f"实际终点（第 {index['D']['step']:,} 步）相对起始 Latest 的通过率差为 {delta(db)} 个百分点，相对新增区间 Best 为 {delta(dc)} 个百分点。前者使用两个预先定义的端点，后者量化选择开发 Best 与直接使用终点的差别。",""]
    (REPO/"docs/m1-rep-11d-results.md").write_text("\n".join(secs),encoding="utf8")
if __name__=="__main__":main()
