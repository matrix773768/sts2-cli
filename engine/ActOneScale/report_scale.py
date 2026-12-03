"""Rebuild the human-readable research report from frozen panel summaries."""
from scale import ARMS, OUT, REPO, read

def pct(x):
    return f"{100*x:.2f}%"

def delta(r):
    a,b=r["ci95"]
    return f"{100*r['mean']:+.2f} [{100*a:+.2f}, {100*b:+.2f}]"

def table(headers,rows):
    return "\n".join(["| "+" | ".join(headers)+" |","|"+"|".join(["---"]*len(headers))+"|",
                      *["| "+" | ".join(map(str,row))+" |" for row in rows]])

def report():
    conf=read(OUT/"confirm.json")
    dev=read(OUT/"development.json")
    checks=read(OUT/"boss-sensitivity.json")
    data=read(OUT/"data-index.json")
    model=read(OUT/"model-index.json")
    matched=read(OUT/"milestone.json")
    comp=read(OUT/"compute.json")
    reproduction=read(OUT/"small-reproduction.json")
    a=conf["arms"];pairs=conf["paired"]
    order=["A","11A-C",*ARMS]
    names={"A":"REP-5","11A-C":"REP-11A C",**{k:k for k in ARMS}}
    size=pairs["C-large minus C-small-long"]
    old=pairs["C-large minus 11A-C"]
    boss_roots={b:data["old"]["root_boss"].get(b,0)+v for b,v in data["increment"]["root_boss"].items()}
    root_floors=sorted({int(k) for part in ("old","increment") for k in data[part]["root_floor"]})
    if size["ci95"][0]>0 and old["ci95"][0]>0:
        conclusion="按相同的开发规则选点后，扩大经验带来了独立开局的实际过幕收益，本轮支持继续研究经验扩充。"
    elif size["ci95"][1]<0:
        conclusion="按相同的开发规则选点后，扩大数据的联合臂在独立开局上低于小数据长训臂，本轮没有证实实际决策收益随规模增长。"
    else:
        conclusion="本轮未能同时确认扩充数据相对小数据长训和历史联合模型的独立过幕增益；开发预测和离线排序不能替代这一裁决。"
    text=["# REP-11B　第一幕评价器的数据规模效应","",
        f"**{conclusion}** 在 8,192 个全新共同世界上，C-large 过幕 **{a['C-large']['clears']:,} 局（{pct(a['C-large']['rate'])}）**。相对 C-small-long 的同世界配对差为 **{delta(size)} 个百分点**，相对冻结 REP-11A C 为 **{delta(old)} 个百分点**。方括号为双侧 95% 区间。",
        "",f"仅延长小数据集训练，相对冻结 REP-11A C 的配对差为 {delta(pairs['C-small-long minus 11A-C'])} 个百分点。仅用扩大自然集训练的 B-large 得到最高点估计 **{pct(a['B-large']['rate'])}**；C-large 相对 B-large 为 **{delta(pairs['C-large minus B-large'])} 个百分点**。因此，这次实验支持扩大不同世界的经验覆盖，尚未确认在这个规模上按一半比例加入反事实样本能进一步提高通过率。", "",
        "## 独立原生确认","",
        "五臂共享同一批开局。开发 Best 封存后才运行确认。分母包括所有技术性截断或其他未决，死亡只计原生 Death。", "",
        table(["策略","Boss1 击破 / 8,192","全尝试通过率","未抵达 Boss1","Boss 前真实死亡","真实死亡合计","技术未决","相对 REP-5 配对差（百分点）"],
        [[names[k],f"{a[k]['clears']:,}",pct(a[k]["rate"]),f"{a[k]['pre_boss']:,}（{pct(a[k]['pre_boss_rate'])}）",a[k]["pre_boss_death"],
        a[k]["statuses"].get("Death",0),sum(n for s,n in a[k]["statuses"].items() if s not in ("Death","Boss1Clear")),
        delta(pairs[k+" minus A"]) if k!="A" else "基线"] for k in order]),"",
        table(["比较","只在前者通过","只在后者通过","净增过幕","配对差及 95% 区间（百分点）"],
        [[k.replace(" minus "," − "),v["gains"],v["losses"],v["gains"]-v["losses"],delta(v)]
         for k,v in pairs.items() if k in ("C-large minus C-small-long","C-large minus 11A-C","C-large minus B-large","C-small-long minus 11A-C")]),"",
        "每个世界贡献一个过幕指示量差，区间使用世界间标准误的正态近似。区间反映给定冻结权重下的世界抽样差异，未覆盖独立重新采集训练集或更换初始化的方差。各区间未作多重比较校正。所有权重、物理投影、非选牌决策和战斗策略均在确认期间冻结。[逐世界分片、全部两两配对及各 Boss 配对区间](../experiments/m1-rep-11b/confirm.json)","",
        "### 六种 Boss 的最终击破","",
        f"C-large 相比 C-small-long 少 {a['C-small-long']['pre_boss']-a['C-large']['pre_boss']} 局未抵达 Boss1；在各自抵达者中，击破比例为 {pct(a['C-large']['conditional_clear'])} 和 {pct(a['C-small-long']['conditional_clear'])}。六种 Boss 的全尝试击破数均有增加。下表按开局公开的 Boss 身份分组，每格为击破数和通过率，分母包含未抵达该 Boss 的世界。","",
        table(["Boss","共同世界",*[names[k] for k in order]],
        [[b.replace("_BOSS",""),a["A"]["boss"][b]["n"],*[f"{a[k]['boss'][b]['clears']} / {pct(a[k]['boss'][b]['rate'])}" for k in order]]
         for b in a["A"]["boss"]]),"","### 实际选牌与成本","",
        table(["策略","全部选牌决定","改选率","跳过率","回退率","毫秒 / 评价菜单","毫秒 / 开局"],
        [[names[k],f"{a[k]['decisions']['all_choices']:,}",pct(a[k]["change_rate"]),pct(a[k]["skip_rate"]),pct(a[k]["fallback_rate"]),
          f"{a[k]['inference_ms_per_menu']:.2f}",f"{a[k]['per_world_inference_ms']:.2f}"] for k in order]),"",
        "改选、跳过和回退使用本臂实际到达的全部选牌决定作分母；改选参照该状态下 REP-5 的原选项。A 的回退栏表示相同投影合同未覆盖的比例。耗时包含 CPU 特征打包、前向和原生工作器往返。[确认账本](../experiments/m1-rep-11b/confirm.json)","",
        "## 固定更新次数与开发 Best","",
        "三个新臂均由相同种子重新初始化同一 120,457 参数网络，批量 96，AdamW 与 REP-11A 配置一致。每 256 次在历史 2,048 世界开发面板上计算自然 BCE 和组等权反事实 BCE，以两者均值最低点选 Best。额外 6,144 个开发世界保留给训练后诊断。","",
        table(["新臂","分配训练世界","训练反事实组","Best 更新","开发选点分数","总更新 / 曝光"],
        [[k,f"{(data['old']['counts']['train/natural'] if k=='C-small-long' else data['counts']['train/natural']):,}",
          (data["old"]["counts"]["train/menus"] if k=="C-small-long" else 0 if k=="B-large" else data["counts"]["train/menus"]),
          model["checkpoints"][k+"/best"]["step"],f"{model['checkpoints'][k+'/best']['dev_score']:.4f}","8,192 / 786,432"] for k in ARMS]),"",
        f"旧数据重训到 2,048 步时，相对冻结 REP-11A C 的最大参数绝对差为 {model['small_2048_vs_archived_max_parameter_abs']:.4g}。历史开发面板自然预测的平均绝对差为 {reproduction['mean_probability_difference']:.3g}，{reproduction['same_top']}/{reproduction['historical_menus']} 个菜单首选相同。[重训对齐检查](../experiments/m1-rep-11b/small-reproduction.json)","",
        "为直接比较相同优化预算，另用固定的 1,024 个新开发世界，在每个里程碑从开局完整执行。以下为全尝试通过率，比较使用同世界配对。该面板没有参与选点。[固定更新点原生评测](../experiments/m1-rep-11b/milestone.json)","",
        table(["更新次数","REP-5",*ARMS,"C-large − C-small-long（百分点）"],
        [[step,pct(matched["arms"]["A"]["rate"]),*[pct(matched["arms"][f"{k}@{step}"]["rate"]) for k in ARMS],
          delta(matched["paired"][f"C-large@{step} minus C-small-long@{step}"])] for step in (2048,4096,8192)]),"",
        "### 预测、校准与排序","",
        "下面使用累计开发面板。自然状态每个已决世界固定抽两项。候选 BCE、Brier 和 10 箱 ECE 按候选计算；差值 RMSE 先在菜单内平均平方误差。异果对的排序正确率对预测同值计半分，菜单等权列只纳入观察到异果候选的菜单。",""]
    def nb(arm,step,panel):
        return dev[f"{arm}@{step}"][panel]["natural"]["all"]["bce"]
    keys=["11A-B","11A-C",*[f"{k}@best" for k in ARMS]]
    def devrow(k):
        r=dev[k]["combined"];n=r["natural"]["all"];c=r["cf"]["all"]
        return [k,*[" / ".join(f"{x[z]:.4f}" for z in ("bce","brier","ece")) for x in (n,c)],
            f"{r['value_difference_rmse']:.4f}",pct(r["pair_accuracy"]),pct(r["menu_accuracy"]),
            f"{r['top_pass']} / {r['menus']}",delta(r["paired"])]
    text.extend([table(["模型","自然 BCE / Brier / ECE","候选 BCE / Brier / ECE","差值 RMSE","异果对排序","菜单等权排序",
                        "首选续局通过","对 REP-5 差（百分点）"],[devrow(k) for k in keys]),"",
        "首选续局每个候选只在该历史世界确定性执行一次。排序与同根收益据此描述观察结果。所有模型的逐候选概率、观察结局、分层校准箱和预测首选均可由索引复算。[开发预测、分层与原生续局收益](../experiments/m1-rep-11b/development.json)","",
        f"旧数据联合臂从 2,048 步延长到 8,192 步，固定训练探针的自然 BCE 从 {nb(ARMS[0],2048,'common_train_probe'):.4f} 降至 {nb(ARMS[0],8192,'common_train_probe'):.4f}，新增开发世界却从 {nb(ARMS[0],2048,'additional'):.4f} 升至 {nb(ARMS[0],8192,'additional'):.4f}。相同 8,192 步下，C-large 的新增开发自然 BCE 为 {nb(ARMS[2],8192,'additional'):.4f}，B-large 为 {nb(ARMS[1],8192,'additional'):.4f}。这个差异表明扩充经验改善了终局预测泛化。下表的训练探针固定为 1,024 个历史训练世界。","",
        table(["更新","模型","旧训练探针自然 BCE","新增开发自然 BCE","新增开发组均候选 BCE","新增开发菜单等权排序"],
        [[step,k,f"{dev[f'{k}@{step}']['common_train_probe']['natural']['all']['bce']:.4f}",
          f"{dev[f'{k}@{step}']['additional']['natural']['all']['bce']:.4f}",f"{dev[f'{k}@{step}']['additional']['group_bce']:.4f}",
          pct(dev[f"{k}@{step}"]["additional"]["menu_accuracy"])] for step in (2048,4096,8192) for k in ARMS]),"",
        "![三臂优化与固定开发面板 BCE](../experiments/m1-rep-11b/training-curves.svg)","",
        "### 楼层与 Boss 分层预测","",
        "以下为累计开发自然状态的 BCE / Brier。各模型使用相同状态与标签。HP 分层、候选面板和各分层校准箱也在开发索引中。","",
        table(["分层","状态数",*ARMS],
        [[key,dev["C-large@best"]["combined"]["natural"][key]["n"],
          *[f"{dev[k+'@best']['combined']['natural'][key]['bce']:.3f} / {dev[k+'@best']['combined']['natural'][key]['brier']:.3f}" for k in ARMS]]
         for key in ["floor/0-5","floor/6-10","floor/11+",*sorted(k for k in dev["C-large@best"]["combined"]["natural"] if k.startswith("boss/"))]]),"",
        "### Boss 查询敏感性","",
        "从新增开发反事实菜单按实际 Boss 各抽 32 组。逐一替换 Boss 身份与配套公开招式词袋，固定所有候选的牌组、资源、阶段和整张地图。每组五次替换均与事实查询比较；候选价值差取两个预测概率之差。","",
        table(["模型","菜单 / 替换","首选改变","候选对逆序","价值差改变量绝对值均值 / P90"],
        [[k,f"{checks[k]['menus']} / {checks[k]['swaps']}",pct(checks[k]["top_switch_fraction"]),
          pct(checks[k]["pair_reversal_fraction"]),f"{checks[k]['mean_abs_pair_gap_shift']:.4f} / {checks[k]['p90_abs_pair_gap_shift']:.4f}"]
         for k in keys]),"",
        "这些替换没有对应的真实世界结局，首选变化只证明输出对查询敏感。各菜单的六组候选概率和首选已保存。[Boss 敏感性诊断](../experiments/m1-rep-11b/boss-sensitivity.json)","",
        "## 数据规模、分区与计算","",
        table(["数据","自然世界","训练 / 开发世界","反事实菜单","训练 / 开发菜单","候选续局","不同根构筑","出现的卡牌种类"],
        [[label,v["worlds"],f"{v['counts']['train/natural']:,} / {v['counts']['dev/natural']:,}",
          sum(v["root_boss"].values()),f"{v['counts']['train/menus']:,} / {v['counts']['dev/menus']:,}",
          v["counts"]["train/branches"]+v["counts"]["dev/branches"],v["distinct_root_builds"],v["distinct_offered_cards"]]
         for label,v in [("复用 REP-11A",data["old"]),("本轮新增",data["increment"])]]+
        [["累计",65536,f"{data['counts']['train/natural']:,} / {data['counts']['dev/natural']:,}",data["menus"],
          f"{data['counts']['train/menus']:,} / {data['counts']['dev/menus']:,}",data["branches"],data["distinct_builds"],data["distinct_cards"]]]),"",
        f"增量覆盖 4120016384–4120065535；确认独占 4140000000–4140008191。新数据沿用 U5313 战斗贪心、REP-5 局外贪心及整世界分区。每个入组菜单的全部可投影物理候选从同快照续局，其原选项的终局、资源和剩余步数逐组复核。构筑签名包括带公开属性的永久牌组多重集、遗物及药水。完整屏幕继续引用旧索引，新增部分保存原始公开转移、动作和缓存。[数据及逐根覆盖](../experiments/m1-rep-11b/data-index.json)","",
        f"累计记录 {data['counts']['decisions']:,} 次局外决策。反事实根覆盖第 {min(root_floors)}–{max(root_floors)} 层，每种 Boss 有 {min(boss_roots.values()):,}–{max(boss_roots.values()):,} 个菜单。新增自然经验有 6 次技术截断，新增反事实候选有 4 次技术截断；历史自然经验另有 1 次截断。所有候选覆盖与源文件 SHA-256 均在分片索引中。","",
        "小数据集有 14,335 个已决自然训练世界，扩大后有 57,338 个。B-large 只从已决自然世界抽样；联合臂每批各 48 个自然与反事实样本，每个来源分别按世界或菜单等权，再抽状态或已决候选。训练标签排除截断与其他技术未决，全部尝试通过率保留这些分母。架构、输入、投影及接管范围沿用 REP-11A；战斗及其他局外策略全程冻结。","",
        f"复用 1,024 个缓存分片，新增 3,072 个。三臂优化和间隔开发评分分别用时 "+ "、".join(f"{k} {comp['train_and_selection_seconds'][k]:.0f} 秒" for k in ARMS)+"。确认共 40,960 个原生开局，固定部署的里程碑诊断另执行 10,240 个开发开局。各阶段墙钟存在重叠。[计算账本](../experiments/m1-rep-11b/compute.json) · [历史、里程碑与 Best 模型索引](../experiments/m1-rep-11b/model-index.json) · [确认封存清单](../experiments/m1-rep-11b/sealed.json) · [预定合同](../experiments/m1-rep-11b/protocol.json)"])
    (REPO/"docs/m1-rep-11b-results.md").write_text("\n".join(text)+"\n",encoding="utf8")
if __name__=="__main__":report()
