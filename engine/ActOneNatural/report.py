"""Render the committed experiment report directly from sealed analysis outputs."""
from settings import *
from report_scale import pct,delta,table
def ref(name,title):
    return f"[{title}](../experiments/m1-rep-11c/{name})"
def main():
    conf=read(OUT/"confirm.json");mile=read(OUT/"milestone.json");dev=read(OUT/"development.json")
    data=read(OUT/"data-index.json");model=read(OUT/"model-index.json");compute=read(OUT/"compute.json")
    seal=read(OUT/"sealed.json");audit=read(OUT/"historical-cache-audit.json")
    A=conf["arms"];pairs=conf["paired"];names={"A":"REP-5","B-large":"B-large@8192","B-long":"B-long Best","B-XL":"B-XL Best"}
    def verdict(x):
        if x["ci95"][0]>0:return "配对区间支持通过率提高"
        if x["ci95"][1]<0:return "配对区间显示通过率降低"
        return "配对区间跨过零，实际收益方向尚未确定"
    def gap(panel,a,b):
        z=panel["paired"].get(a+" minus "+b)
        if z is not None:return z
        z=dict(panel["paired"][b+" minus "+a]);z.update(mean=-z["mean"],ci95=[-z["ci95"][1],-z["ci95"][0]],gains=z["losses"],losses=z["gains"]);return z
    def newb(k,what):return dev[k]["independent"]["all"][what]
    def rows(z):return list(z["arms"].items())
    n=conf["n"];x=A["B-XL"];xl=pairs["B-XL minus B-long"];bl=pairs["B-long minus B-large"]
    sections=["# REP-11C　第一幕自然经验的规模与优化次数","",
        f"在 **{n:,} 个全新共同自然世界**上，B-XL 击破第一幕 Boss **{x['clears']:,} 次（{pct(x['rate'])}）**。相对冻结 B-large 的同世界配对差为 **{delta(pairs['B-XL minus B-large'])} 个百分点**。",
        f"在共同初始化及同一开发选点规则下，四倍自然库存的 B-XL Best 相对 B-long Best 为 **{delta(xl)} 个百分点**，{verdict(xl)}。在原库存上单独延长优化，B-long Best 相对 B-large@8192 为 **{delta(bl)} 个百分点**，{verdict(bl)}。","",
        "## 独立原生确认","",
        table(["策略","击破 / 全尝试","通过率","未抵达 Boss","Boss 前死亡","总死亡","技术未决","相对 REP-5（百分点）"],
            [[names[a],f"{v['clears']:,} / {n:,}",pct(v['rate']),f"{v['pre_boss']:,}（{pct(v['pre_boss_rate'])}）",v["pre_boss_death"],v["statuses"].get("Death",0),len(v["technical"]),delta(gap(conf,a,"A")) if a!="A" else "基线"] for a,v in rows(conf)]),"",
        table(["同世界比较","仅前者通过","仅后者通过","配对差及 95% 区间（百分点）"],
              [[k.replace(" minus "," − "),v["gains"],v["losses"],delta(v)] for k,v in pairs.items() if not k.endswith(" minus A")]),"",
        "每个共同世界贡献一个 0/1 通过指示量差。区间为配对差均值加减 1.96 个世界间标准误，覆盖冻结模型的开局抽样误差。训练仅一个初始化，各比较区间未经多重性调整。技术未决保留在全尝试分母，训练标签仅采用真实死亡与击破。"+ref("confirm.json","全部比较、分 Boss 配对及原生分片索引"),"",
        "### 六种 Boss 的全尝试通过率","",
        table(["开局 Boss","该 Boss 开局数",*names.values()],
             [[b,A["A"]["boss"][b]["n"],*[f"{v['boss'][b]['clears']:,}（{pct(v['boss'][b]['rate'])}）" for v in A.values()]] for b in sorted(A["A"]["boss"])]),"",
        "### 实际选牌和推理成本","",
        table(["策略","实际选牌菜单","改选率","跳过率","回退率","毫秒 / 可投影菜单","毫秒 / 开局"],
            [[names[a],f"{v['decisions']['choices']:,}",pct(v["change_rate"]),pct(v["skip_rate"]),pct(v["fallback_rate"]),
              f"{v['inference_ms_per_menu']:.3f}",f"{v['inference_ms_per_world']:.3f}"] for a,v in rows(conf)]),"",
        "改选率比较同一到达状态中实际物理动作与 REP-5 的贪心动作。跳过及回退分母均为该臂实际选牌决定。REP-5 的回退栏表示同一投影合同未覆盖的比例。耗时为原生计时器测得的评价请求往返，包含序列化、特征打包、CPU 前向及响应。其他决策沿用 REP-5，全部战斗沿用 U5313 贪心。","",
        "## 固定更新次数的规模诊断","",
        "独立于正式确认的 1,024 个共同开发开局用于里程碑诊断。B-long 第 8,192 步直接引用冻结 B-large 权重。下表同时给出等步数扩大数据和同库延长优化的配对区间。",
        "",table(["更新数","B-long 通过率","B-XL 通过率","XL − long（百分点）","long − 上个里程碑","XL − 上个里程碑"],[
            [f"{s:,}",pct(mile["arms"][f"B-long@{s}"]["rate"]),pct(mile["arms"][f"B-XL@{s}"]["rate"]),
            delta(gap(mile,f"B-XL@{s}",f"B-long@{s}")),delta(gap(mile,f"B-long@{s}",f"B-long@{s//2}")) if s>8192 else "—",
            delta(gap(mile,f"B-XL@{s}",f"B-XL@{s//2}")) if s>8192 else "—"]
            for s in [8192,16384,32768] if f"B-XL@{s}" in mile["arms"] and f"B-long@{s}" in mile["arms"]]),"",
        "这些开局进入固定里程碑诊断，确认模型的选择已先行封存。"+ref("milestone.json","全里程碑胜负与世界配对"),"",
        "## 预测、校准与同根排序","",
        "独立新增开发世界每个已决世界抽取两个自然状态。下表前三项来自这组新状态。后四项使用历史开发世界的同根菜单，差值 RMSE 先在菜单内平均平方误差，再在菜单间平均并开方。排序仅统计观察结果不同的候选对，平分计半分。",
        "",table(["检查点","新自然 BCE","Brier","十箱 ECE","同根差 RMSE","异果对正确率","菜单等权正确率","首选 − REP-5（百分点）"],
            [[k,f"{newb(k,'bce'):.4f}",f"{newb(k,'brier'):.4f}",f"{newb(k,'ece'):.4f}",f"{v['historical']['value_difference_rmse']:.4f}",
             pct(v["historical"]["pair_accuracy"]),pct(v["historical"]["menu_accuracy"]),delta(v["historical"]["paired"])] for k,v in dev.items()]),"",
        f"新增开发面板覆盖 {dev['B-XL@best']['independent']['all']['n']//2:,} 个有真实终局的世界。历史面板含 {dev['B-XL@best']['historical']['menus']:,} 个反事实菜单、{dev['B-XL@best']['historical']['discordant_pairs']:,} 个异果对。每个候选只观察一次冻结续局。完整记录包含各箱预测率和观察率、历史自然与反事实 BCE/Brier、逐世界预测及排序。"+ref("development.json","预测与校准账本"),"",
        "新增独立开发集的分层 BCE 如下。楼层取 0–5、6–10、11+，HP 比例取低于 40%、40%–75%、至少 75%，牌组规模按永久卡牌张数分层。",
        "",table(["分层","状态数","B-large@8192","B-long Best","B-XL Best"],[[s,dev["B-XL@best"]["independent"][s]["n"],
            *[f"{dev[k]['independent'][s]['bce']:.4f}" for k in ["B-long@8192","B-long@best","B-XL@best"]]]
            for s in sorted(dev["B-XL@best"]["independent"]) if s!="all"]),"",
        "## 数据、训练及复现","",
        f"累计 **{data['worlds']:,} 个自然世界**，其中 {data['prior_worlds']:,} 个及其原特征缓存来自 REP-11A/B，新增 {data['new_worlds']:,} 个。新增训练 / 开发分配为 {data['increment']['counts']['train']:,} / {data['increment']['counts']['dev']:,}，全程按自然祖先划分。新增世界均由冻结策略从开局运行，保存 {data['increment']['counts']['decisions']:,} 个局外决定。此前正式确认世界保持封存。"+ref("data-index.json","分区、状态、Boss、卡牌覆盖与数据索引"),"",
        table(["新增终局","训练","开发"],[[status,data["increment"]["statuses"].get("train/"+status,0),data["increment"]["statuses"].get("dev/"+status,0)] for status in sorted({s.split('/')[1] for s in data["increment"]["statuses"]})]),"",
        f"网络维持 {model['parameters']:,} 个参数的宽度 24 实体交互、Boss 与节点读取、逆拓扑地图聚合结构。训练均匀抽世界，同一世界有确定性选牌后状态时，以一半概率从该类状态抽样，其余从原自然状态蓄水池抽样；仅终局 BCE。每步 96 样本，AdamW 学习率与权重衰减均为 0.001，梯度范数上限 2，初始化与抽样种子 1117。B-long 原样继承 B-large@8192 的权重、优化器及抽样器，用旧库续训；B-XL 由相同初始化起训。总更新计数包括复用的 8,192 步。"+ref("model-index.json","权重与冻结二进制索引"),"",
        f"每 256 步按原 2,048 个开发世界的自然 BCE 和菜单等权反事实 BCE 的均值取历次最低。B-long Best 为第 **{seal['confirm']['B-long']['step']:,}** 步，B-XL Best 为第 **{seal['confirm']['B-XL']['step']:,}** 步。反事实菜单仅用于开发诊断和原选点规则。"+ref("sealed.json","开发封存记录"),"",
        "![训练与开发误差](../experiments/m1-rep-11c/training-curves.svg)","",
        ref("B-long-curve.json","B-long 逐 256 步训练曲线")+" · "+ref("B-XL-curve.json","B-XL 逐 256 步训练曲线"),"",
        "## 计算账本","",
        f"单张 {compute['device']}，自然采集 12 个原生工作器，增量编码和压缩 4 个进程。新增原始轨迹 {data['bytes']['raw']/2**30:.2f} GiB、规范特征缓存 {data['bytes']['cache']/2**30:.2f} GiB、新训练分片 {data['bytes']['packed']/2**30:.2f} GiB。压缩层保留原浮点地图、公开实体和抽样顺序。旧库重新核验原始分片与特征哈希，两代缓存共完成 {audit['full_tensor_draw_checks']+data['increment']['counts']['exact_draw_checks']:,} 次固定随机数下全张量逐项核对。"+ref("historical-cache-audit.json","历史缓存核验"),"",
        f"本轮实际执行 B-long {compute['new_updates']['B-long']:,} 次新更新，B-XL {compute['new_updates']['B-XL']:,} 次。含开发选点的优化时间各为 {compute['optimization_and_selection_seconds']['B-long']/60:.1f} 和 {compute['optimization_and_selection_seconds']['B-XL']/60:.1f} 分钟。正式确认实际运行 {n*4:,} 局，独立里程碑运行 {mile['n']*len(mile['arms']):,} 局。各阶段有并行重叠。"+ref("compute.json","时间、工作器秒数、磁盘及推理账本")+" · "+ref("protocol.json","预定实验规则")+" · "+ref("scale-point.json","四倍规模点的吞吐判断"),""]
    def trend(arm,first,last):
        previous=f"{arm}@{first}";latest=f"{arm}@{last}"
        d=gap(mile,latest,previous)
        return (f"{arm} 从 {first:,} 到 {last:,} 步，新开发集自然 BCE 从 {newb(previous,'bce'):.4f} 变为 "
                f"{newb(latest,'bce'):.4f}，固定开局的配对通过率差为 {delta(d)} 个百分点，{verdict(d)}。")
    ix=sections.index("## 数据、训练及复现")+2
    sections[ix:ix]=["候选状态沿用原生确定性投影，在后续随机揭示前构造。网络读取公开永久构筑、Boss 机制、资源、阶段与可达地图；世界编号只用于切分、抽样和配对。[网络与公开输入合同](m1-rep-11a-architecture.md) · [冻结基线研究](m1-rep-11b-results.md)",""]
    trends=[]
    if "B-long@32768" in mile["arms"]:trends.append(trend("B-long",8192,32768))
    terminal=compute["updates"]["B-XL"]
    previous=max((s for s in [8192,16384] if s<terminal),default=None)
    if previous and f"B-XL@{terminal}" in mile["arms"]:trends.append(trend("B-XL",previous,terminal))
    if terminal<32768:
        terminal_rate=pct(mile["arms"][f"B-XL@{terminal}"]["rate"])
        trends.append(f"B-XL 在预留确认窗口前完成 {terminal:,} 次更新，末步固定开局通过率 {terminal_rate}。32,768 步的 XL 检查点缺失，因此该步的等预算数据规模差及继续优化的收益仍未知。开发 Best 对比也包含实际选点与优化长度差异。")
    ix=sections.index("## 预测、校准与同根排序")
    sections[ix:ix]=[" ".join(trends),""] if trends else []
    full_audit=read(OUT/"increment-hash-audit.json")
    sections.extend([f"新增原始、规范和压缩分片共 {full_audit['verified_files']:,} 个，归档前独立重算全部 SHA-256，与增量索引一致。"+ref("increment-hash-audit.json","新增分片完整性复核"),""])
    receipt=compute["training_completion"]
    if receipt["continuation"]:
        sections.extend([f"B-XL 在原时间门限保存第 {receipt['step_before_gate']:,} 步后，恢复同一权重、优化器和抽样器，完成至第 {receipt['final_step']:,} 步。两段共用一条训练曲线。",""])
    statuses=data["increment"]["statuses"]
    eligible=sum(statuses.get("train/"+s,0) for s in ("Death","Boss1Clear"))
    sections.extend([f"纯自然训练有效世界为 B-long {audit['eligible_training_worlds']:,} 个、B-XL {audit['eligible_training_worlds']+eligible:,} 个。正式确认前，另在一个已采集开发世界核对了 REP-5 自然复演的终局与步数，并执行冻结 B-large 的在线选牌。"+ref("integration-check.json","原生入口核验"),"",
        f"是否增加第二批正式确认开局由剩余墙钟和首批时长决定，实际运行 {n:,} 个共同世界。归档时距起点 {compute['elapsed_to_archive_seconds']/60:.1f} 分钟。原预算 90 分钟，训练期间获准最多追加 30 分钟，确认与归档预留仍为 18 分钟。"+ref("panel-clock.json","确认规模时间门限")+" · "+ref("budget-amendment.json","预算追加记录")+" · "+ref("training-completion.json","训练终点"),""])
    (REPO/"docs/m1-rep-11c-results.md").write_text("\n".join(sections),encoding="utf8")
if __name__=="__main__":main()
