"""Aggregate raw disjoint CPU/wall timers, paired trial curves and partial-engine counterfactuals."""
from host import HERE,REPO,OUT
import gzip,hashlib,json,statistics as st
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
def read(p):return json.loads(p.read_bytes())
def save(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=1),encoding="utf8")
def profiles(pattern):
    result={}
    for arm in ("U","A","K1","B"):
        data=[r for path in OUT.glob(f"{pattern}-{arm}-*.json") for r in read(path)]
        met=[r for r in data if r["instrumented"]];frozen=[r for r in data if not r["instrumented"]]
        if not met:continue
        totals={}
        for key in ("native","python"):
            d=defaultdict(lambda:[0,0,0])
            for it in met:
                for k,v in it[key].items():
                    for i in range(3):d[k][i]+=v[i]
            totals[key]={k:[n,w/1e9,c/1e9] for k,(n,w,c) in d.items() if n}
        w=sum(x["wall"] for x in met)
        c=sum(x["cpu"] for x in met)
        clean=lambda rows:sum(r["wall"]-r["python"]["verification_digest"][1]/1e9 for r in rows)
        w=clean(met);raw=clean(frozen);n=sum(r["worlds"] for r in met)
        sim=sum(totals["native"][k][1] for k in ["mechanism","probe_start"] if k in totals["native"])
        broad=sim+sum(totals["native"][k][1] for k in ["map","legal","copy_sites"] if k in totals["native"])
        audit=totals["python"]["independent_native_audit"][1]
        result[arm]=dict(worlds=n,wall=w,cpu=c,frozen_wall=raw,frozen_cpu=sum(r["cpu"] for r in frozen),layers=totals,mechanism_s=sim,expanded_s=broad,audit_s=audit,amdahl_narrow=w/(w-sim),amdahl_audit_upper=w/(w-sim-audit),amdahl_broad=w/(w-broad),counts=dict(sum((Counter(r["counts"]) for r in met),Counter())),audit_cpu=sum(r.get("audit_cpu",0) for r in met))
    return result
def curves():
    by={}
    for tag in [1,2,4,8,12,16,"P","E"]:
        data=[read(path) for path in sorted(OUT.glob(f"steady-*-{tag}.json"))]
        if not data:continue
        rounds=[v["rounds"][0] for v in data]
        n=sum(len(r["rows"]) for r in rounds);wall=sum(r["wall"] for r in rounds);cpu=sum(r["cpu"] for r in rounds)
        times=[row[1] for r in rounds for row in r["rows"]]
        by[str(tag)]=dict(trials=len(data),worlds=n,wps=n/wall,wps_each=[len(r["rows"])/r["wall"] for r in rounds],wall=wall,cpu=cpu,cpu_world=cpu/n,median_latency=st.median(times),p95=float(np.quantile(times,.95)),cpu_pct=100*cpu/(16*wall),cold=st.mean(r["cold_s"] for r in data),job_peak_mb=max(r["job_peak_mb"] for r in data),sustained=[len(q["rows"])/q["wall"] for v in data if len(v["rounds"])>1 for q in v["rounds"]])
    for k,v in by.items():v["efficiency"]=v["wps"]/by["1"]["wps"]/(int(k) if k.isdigit() else 4)
    return by
def plot(curves):
    try:
        import matplotlib
    except ModuleNotFoundError:
        import subprocess
        subprocess.run([Path.home()/"anaconda3/python.exe",__file__,"plot"],check=True)
        return
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cfg=[1,2,4,8,12,16];fig,ax=plt.subplots(1,2,figsize=(8.6,3.1),layout="constrained")
    for a,field,label in [(ax[0],"wps","Audited Act I runs / second"),(ax[1],"cpu_world","Job CPU seconds / run")]:
        vals=[curves[str(x)][field] for x in cfg]
        a.plot(cfg,vals,"o-",color="#145784")
        if field=="wps":
            for x in cfg:a.scatter([x]*len(curves[str(x)]["wps_each"]),curves[str(x)]["wps_each"],s=16,color="#ba6227")
        a.set_xticks(cfg);a.set_xlabel("Concurrent simulation lanes");a.set_ylabel(label);a.grid(alpha=.2)
    fig.savefig(OUT/"scaling.png",dpi=160);plt.close(fig)
def formatrow(*v):return "| "+" | ".join(map(str,v))+" |"
def tab(labels,rows):return "\n".join([formatrow(*labels),formatrow(*(["---"]*len(labels))),*[formatrow(*r) for r in rows]])
def main():
    v=profiles("layers");scale=curves();assert len(v)==4 and len(scale)==8
    assert all(r["worlds"]==16 for r in v.values()) and all(a["trials"]==2 for a in scale.values())
    stock=read(OUT/"engine-micro.json");extra=read(OUT/"map-public-micro.json")
    engines={}
    for k in ["spireborn","mentor","project"]:
        vals=[r for r in stock if r["engine"]==k];other=[r for r in extra if r["engine"]==k]
        engines[k]=[st.median(r["ns"][i]/r["n"] for r in vals) for i in (0,1,2,4)]+[st.median(r[x+"_ns"]/r[x+"_n"] for r in other) for x in ("public","replay","map")]
    batch=read(OUT/"batch-inference.json")["results"]
    probes=read(OUT/"fixed-roots.json");rootn=len(probes["roots"])
    telemetry=read(OUT/"final_suite-host.json")["samples"]
    gpu=[g for r in telemetry for g in (r["gpus"] or [])]
    links="../experiments/m1-infra-fast-0/"
    # Percent shares and RPC blocking refer to single-lane metered processes.
    headers=["策略","世界","原版墙钟秒","原版作业 CPU 秒","插桩墙钟秒","机制占比","仅机制无限快","加上地图/菜单/已测复制","连核验墙钟也全免¹"]
    rows=[]
    for arm,r in v.items():
        rows.append([arm,r["worlds"],f"{r['frozen_wall']:.2f}",f"{r['frozen_cpu']:.2f}",f"{r['wall']:.2f}",f"{100*r['mechanism_s']/r['wall']:.2f}%",*[f"{r[k]:.3f}×" for k in ("amdahl_narrow","amdahl_broad","amdahl_audit_upper")]])
    rootrows=[]
    for arm in v:
        rr=[r for r in probes["rows"] if r["arm"]==arm]
        rootrows.append([arm,rootn,round(st.mean(x["wall"] for x in rr),3),round(st.mean(x["cpu"] for x in rr),3),rr[0]["queries"],round(st.mean(x["audit_wall"] for x in rr),3)])
    doc=["# M1-INFRA-FAST-0　搜索性能与高速引擎调查","",
    f"铁甲战士 A10 第一幕，开放搜索的机制执行和回合开始占已核验端到端墙钟的 {100*v['A']['mechanism_s']/v['A']['wall']:.1f}%，预演策略为 {100*v['B']['mechanism_s']/v['B']['wall']:.1f}%。在这个单通道工作负载上，让这部分耗时归零，对应 {v['A']['amdahl_narrow']:.3f}× 和 {v['B']['amdahl_narrow']:.3f}×。多通道可以提高经验吞吐。单位经验的计算开销与吞吐分别列于下表。","",
    "## 测试合同与时间口径","",
    "基点 9d31e87。U 为 U5313 贪心，A 为 REP-12A.1 开放搜索和旧 262,144 场 C 权重，K1 为封存中预算组合搜索，B 为同一开放搜索加 REP-12C α=0.1。局外 B-XL@32000 与 REP-5，项目游戏版本 v0.113.0。开放搜索每查询 32 转移，预演每个非终局候选最多 4 牌型、8 目标。FP32，无训练。逐臂在同一批 16 个世界上交替执行原版和插桩版，各 4 个四世界分片。每对检查全部公开请求、评分/提案、候选顺序、实际动作和终局。各世界在死亡或第一幕通关时停止。额外同根表将策略恢复到完全相同的物理前缀。","",
    tab(headers,rows),"",
    "表中墙钟扣除只为跨版本对照而计算摘要的时间，作业 CPU 保留测量本身开销。独立核验、加载、读写均计入。¹ 最后一列仅在主执行的已测机制耗时之外，再假定独立核验的全部墙钟均可省去，用于展示核验对理论结果的最大影响。正式能力实验仍需核验。各列从同一基点单独计算。微观计时会扰动执行，原版和插桩版的实测差可见表中。","",
    "采用 Amdahl 串行近似 T/(T−t)。机制口径包括 RunManager::take_action、combat apply 与被标记的 start_player_turn 的互斥区间，包括提前停止时的栈展开。扩大口径再计地图、合法菜单和已标记的搜索复制点。未独立标记的原生工作留在残项。这里估计替换所计时的范围，不能外推到整个引擎所有可能实现。","",
    "### 相同自然战斗入口","",tab(["策略","入口数","执行墙钟秒","执行 CPU 秒","查询/一轮","独立核验秒"],rootrows),"",
    "每臂两次、反序，包含四个来源世界以内的连续战斗前缀。核对入口 HP、遭遇、全部实际动作、真实胜负、结算 HP 和饮药。[同根前缀与逐场见证]("+links+"fixed-roots.json)","",
    "## 分层剖析","",
    "下两张表中每个单元为累计墙钟秒。Rust 用嵌套作用域相减，提前揭晓时由析构器同样结算。Python 侧用独立互斥栈。两侧等待有重叠，不相加。详表按每个策略和每个区间保存调用次数、累计墙钟秒、实际线程 CPU 秒，独立核验另有含子进程的作业 CPU 秒。Windows 线程 CPU 计数粒度较粗，小计可能为零。",""]
    translations={"mechanism":"机制执行","probe_start":"开始玩家回合","actor_forward":"U5313 原生网络","map":"地图生成","legal":"原生合法菜单","frame":"公开帧其余部分","board":"公开战斗投影","encoding":"Actor 实体编码","actor_prepare":"Actor 输入打包","graph":"Actor 图构造","copy_sites":"已标记状态复制","probe_other":"原生预演其余工作","python_wait":"读取 Python 回应","native_write":"终局 JSON 编码和写盘","rpc_render_write":"请求 JSON 构造、输出及管道背压","all_native_other":"其余原生、收集和日志组织","actor_scoring_other":"行动评分其余部分","native_load":"原生模型与规则加载","probability_best_single":"公开概率与竞争单牌期望","combo_forward":"组合 Actor 前向","combo_tensors":"组合 Actor 输入输出","combo_organize":"组合与近似偏序组织","C_judge":"菜单汇总与评分其余部分","independent_native_audit":"独立原生重放","wait_native_and_read_pipe":"读取管道并等待 Rust","compress_write_log":"菜单归档、压缩和写盘","process_start":"启动 Rust 子进程","python_models_load":"Python 模型加载"}
    for group in ["native","python"]:
        allkeys=sorted(set().union(*(set(r["layers"][group]) for r in v.values())))
        doc+=["### "+("Rust 调用" if group=="native" else "Python 调用与等待"),"",tab(["阶段","U","A","K1","B"],[[translations.get(k,k),*[f"{v[a]['layers'][group].get(k,[0,0,0])[1]:.3f}" for a in v]] for k in allkeys]),""]
    doc+=["原生打印计时包括串行化和向 OS 写管道，Python 的 readline 包含等待对端决策。没有把二者重命名为纯 IPC 延迟。probe 前缀的 C 计时专指假想后继，base 前缀是实际候选。公开行的编码包含查缓存和构建缺失行。[每层调用、CPU 和成本总账]("+links+"summary.json)","",
    "## 硬件扩展","",
    "i5-13500H，4 个 P 核提供 8 个逻辑处理器，8 个 E 核提供另外 8 个。主曲线采用未绑核的常规优先级。固定世界 4290300000 起连续 48 个，一世界一个收集进程和一个原生核验进程。持久 Python 工作器加载冻结模型，预热每条通道。1–8 通道每通道一进程，12 与 16 通道使用 6 或 8 个进程，各两条线程。两个反序重复。计入实际执行、菜单摘要和独立重放。延迟从该世界开始服务算起。冷启动列含 Python 进程启动、加载参考资料和每通道的预热世界；热墙钟每次仍含 Rust 子进程启动。","",
    tab(["通道/绑核","冷启动均秒","热吞吐 两次（幕/秒）","中位/p95 延迟秒","CPU 秒/幕","整机 CPU %","相对单通道效率"],[[k,f"{z['cold']:.1f}"," / ".join(f"{x:.2f}" for x in z['wps_each']),f"{z['median_latency']:.2f} / {z['p95']:.2f}",f"{z['cpu_world']:.3f}",f"{z['cpu_pct']:.1f}",f"{z['efficiency']:.1%}"] for k,z in scale.items()]),"",
    f"未绑核最快配置为 {max((k for k in scale if k.isdigit()),key=lambda k:scale[k]['wps'])} 通道。8 通道的连续四批热吞吐为 "+", ".join(f"{z:.2f}" for z in scale['8']['sustained'])+" 幕/秒。P、E 行各固定四个物理核，其中 P 核每核只用一个硬件线程。扩展效率按吞吐比除以通道数计算。","",
    f"整套独占曲线及随后的分层复核期间，可用系统 RAM 最低 {min(z['ram_mb'] for z in telemetry)/1024:.1f} GiB，作业峰值提交内存 {max(z['job_peak_mb'] for z in scale.values())/1024:.1f} GiB。RTX 4050 Laptop 的设备级观测为利用率 {min(z['utilization_pct'] for z in gpu):g}–{max(z['utilization_pct'] for z in gpu):g}%，显存 {min(z['used_mb'] for z in gpu):g}–{max(z['used_mb'] for z in gpu):g} MiB，温度 {min(z['temperature_c'] for z in gpu):g}–{max(z['temperature_c'] for z in gpu):g} °C。传感器约每 3 秒采样，反映系统上所有用户。Windows 热区接口拒绝访问，未取得 CPU 封装温度，持续吞吐不能归因于热降频。","",
    "![共同世界吞吐与每幕 CPU 工时]("+links+"scaling.png)","",
    "REP-12C 正式 1,024 世界的分片模拟与评分工时为 A 2.158、B 4.196 秒/幕，另有约 0.105、0.104 秒/幕的原生重放。此前 2.26、4.46 是中途统计。原 8% 限速的 912 对世界摊销 3.526 秒，剩余 112 对放开限速后为 0.476 秒。这里的两臂摊销、单局工作器耗时与上述开放搜索单臂延迟口径各异。[12C 正式计时](m1-rep-12c-results.md)","",
    "## 跨工作器评价","",
    "从实际开放搜索请求捕获公开张量、原始菜单及 FP32 参考输出。使用同一冻结权重。离线模拟独立请求合批，包含异形填充、表重编号、H2D、同步取回，四次热测中位数。未计在线等待凑批、排队和跨进程服务协议。","",
    tab(["设备×请求数","菜单","总毫秒","最大绝对误差 HP","改选","候选对排序/平局变化"],[[k,z['menus'],f"{1000*st.median(z['repeats']):.1f}",f"{z['max_abs']:.2g}",z['selection_flips'],f"{z['pair_order_or_tie_changes']}/{z['pairs']}"] for k,z in batch.items()]),"",
    "微小舍入差已能改变部分并列或接近并列候选的最终选择。GPU 批处理目前没有取得等语义部署资格；需保留原版逐菜单回算和同根验证。记录是性能调查，没有将 GPU 选择用于能力统计。[GPU 与 CPU 原始计时]("+links+"batch-inference.json)","",
    "## 三引擎同机调查","",
    "Spireborn 固定 4fccb0e，Spire Mentor 采用本机留存的上游 7d6d9e9 源树，项目采用 REP-12A.1 机制源。三个独立 release 驱动使用同一离线 Rust 工具链、opt-level 2 和 16 个 codegen units。没有加载外部权重或策略。比较 A0 初始铁甲、FUZZY_WURM_CRAWLER_WEAK、32 个 FAST 种子、两次合法结束回合。这里的基准是短动作带，含治疗或其他局外事件的完整第一幕只在前述本项目实验中测量。","",
    tab(["引擎","新克隆 ns","复用 clone_from ns","合法菜单 ns","原地 EndTurn ns","五项公开编码含菜单 ns","克隆＋两步重放 ns","第一幕地图 µs"],[[k,*[f"{x:.0f}" for x in vals[:6]],f"{vals[6]/1e3:.1f}"] for k,vals in engines.items()]),"",
    "克隆、菜单与原地转移每轮各 32,768 次。固定两步重放从已构造根克隆，单次地图从种子及地图 RNG 开始。另存从各自工厂重新建立战斗再重放的成本，Mentor 工厂创建 RunManager，这与 Spireborn 的轻量 CombatConfig 工作量有别。三轮轮换次序；地图与五项公开读数六轮。公开编码包含 HP、格挡、能量、手牌数和合法菜单长度，完整生产特征的成本见分层表。五项公开读数在 32 个种子的三个位置全部匹配。地图的原始节点容器定义不同，另按可达边集复核。地图微基准倍数不能直接估计搜索总收益。完整三幕搜索没有在此基准中执行。","",
    "Spireborn 的性能文档分别报告随机起手战斗、前瞻复制和完整跑局。可借鉴已有缓冲区的 clone_from、短列表内联、增量地图段索引以及每次变更后的摘要核验。其作者也测到优化可改善复用复制却拖慢新分配场景。Spire Mentor 的公开 59,400 战斗/秒来自 EPYC 7443P 单核、A0、22 个遭遇、均匀随机合法动作，平均仅 22 动作/战。其吞吐不含本研究的 U5313 搜索、C 评价、整幕局外决策和独立重放。[Spireborn 性能记录](https://github.com/ullnorse/spireborn/blob/4fccb0e1718041f56368b93ffb83af4d0a231eed/docs/perf.md) · [Spireborn 测试合同](https://github.com/ullnorse/spireborn/blob/4fccb0e1718041f56368b93ffb83af4d0a231eed/docs/specs/perf-plan.md) · [Spire Mentor 原始基准](https://tfriedel.github.io/spire-mentor/benchmarks.html)",""]
    high=scale["16"];one=scale["1"];eight=scale["8"]
    at=doc.index("## 跨工作器评价")
    doc[at:at]=["### 资源占用和单位经验成本","",
          f"从 1 条通道到 16 条，端到端吞吐提升 {high['wps']/one['wps']:.2f}×，每幕 CPU 工时从 {one['cpu_world']:.3f} 变为 {high['cpu_world']:.3f} 秒，中位服务延迟从 {one['median_latency']:.2f} 变为 {high['median_latency']:.2f} 秒。8 通道达到 16 通道吞吐的 {eight['wps']/high['wps']:.1%}。四个 P 核对四个 E 核，吞吐比为 {scale['P']['wps']/scale['E']['wps']:.2f}×，单位 CPU 秒分别为 {scale['P']['cpu_world']:.3f} 与 {scale['E']['cpu_world']:.3f}。绑核引起的单位成本变化仍属于硬件放置效应。个别相对单通道效率超过 100%，单通道是系统自由放置下的实测分母，两次重复不足以分离调度、频率与缓存贡献。",""]
    save("summary.json",dict(layers=v,scaling=scale,engine_ns=engines))
    save("scaling-curve.json",scale)
    plot(scale)
    return doc,v,scale

if __name__=="__main__":
    import sys
    if sys.argv[1:] == ["plot"]:plot(read(OUT/"scaling-curve.json"))
