"""Generate the report from measured, isolated benchmark windows."""
import hashlib,json,re,statistics,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;repo=HERE.parents[1];out=repo/"experiments/m1-rep-11c1"
def read(k):return json.loads((out/(k+".json")).read_bytes())
def maybe(k,default):return read(k) if (out/(k+".json")).exists() else default
def table(cols,rows):
    return "\n".join(["| "+" | ".join(cols)+" |","|"+"|".join(["---"]*len(cols))+"|",*["| "+" | ".join(map(str,r))+" |" for r in rows]])
def link(k):return f"[{k}](../experiments/m1-rep-11c1/{k}.json)"
def med(rows,k):return statistics.median(r[k] for r in rows)
def fmt(x):return f"{x:.2f}"
def main():
    p=read("profile");base=read("exclusive");back=read("backends");cost=read("input-cost")
    eq=read("equivalence");beq=read("backend-equivalence");comp=read("competition")
    chosen=read("final-choice");control=maybe("deterministic-equivalence",{});ct=maybe("controlled-timing",[])
    bench_rows=base+cost
    h=p["host"];s=p["cuda_stream_span"]
    labels=dict(world_state_draw_cache_access_excl_decompression="世界/状态抽样及压缩分片索引",graph_decompression="地图解压与视图构造",cpu_pack="CPU 填充、打包与张量视图",h2d_inputs="九个输入传输",entities="实体交互和分类聚合",boss="Boss 读取",node_read="节点读取",dag="地图 DAG 递推",head="最终价值头",h2d_labels="标签传输",bce="BCE",backward="梯度清零与反向",clip="梯度裁剪",adamw="AdamW 更新",loss_read="损失标量读取")
    def row(name,rs,ref):
        return [name,len(rs),fmt(med(rs,"opt_updates_s")),fmt(med(rs,"e2e_updates_s")),fmt(med(rs,"dev_s")),fmt(med(rs,"save_s")),
                f"{min(r['total_s'] for r in rs):.2f}–{max(r['total_s'] for r in rs):.2f}",f"{ref/med(rs,'total_s'):.2f}×",
                fmt(med(rs,"sampled_peak_rss_mib")),fmt(med(rs,"gpu_peak_alloc_mib"))]
    cols=["实现","窗口数","纯优化步/秒","端到端步/秒","开发秒","保存秒","总秒范围","对组内基线","RSS MiB","GPU 已分配峰值 MiB"]
    original=[r for r in base if r["mode"]=="baseline"];baseline_s=med(original,"total_s")
    orig_kernel=[r for r in back if r["backend"]=="original"];ref=med(orig_kernel,"total_s")
    cpu=maybe("cpu",None)
    passages=["# REP-11C.1　局外评价器训练性能与数值等价性","",
        "在 229,345 个有效自然世界的完整压缩库存上，原始 CUDA 训练与自身复跑也超过了事先定义的 32 步参数容差。因此，默认 CUDA 环境下保留原训练入口。单次计时更快的实现单独列出，是否可采用以对应数值控制条件为准。","",
        f"历史路径独占时，256 步窗口的中位纯优化吞吐 **{med(original,'opt_updates_s'):.2f} 步/秒**，包含开发与保存的端到端吞吐 **{med(original,'e2e_updates_s'):.2f} 步/秒**。设备为 {p['cuda']}，矩阵乘精度设置 {p['precision']}，FP32 权重及张量。各窗口均恢复 REP-11C B-XL@8192 的参数、AdamW 状态和 Python RNG，批量 96，原始 BCE、范数上限 2、每批一次 AdamW 更新。仅写独立性能目录。"+link("protocol"),"",
        "## 连续训练分解","",
        "预热 16 步，再记录连续 64 步。表内为每步平均毫秒。宿主时间包括发射算子和原实现自身发生的等待；相邻 CUDA Events 测量同一流上的经过时间，其中可能含宿主发射间隙。仅在窗口边界显式同步，两列各自计量，不能相加。原始每步 loss.item() 仍执行。","",
        table(["阶段","宿主均值 ms","CUDA 流跨度 ms","宿主 P90 ms"],[[n,fmt(h[k]["mean_ms"]),fmt(s[k]["mean_ms"]) if k in s else "—",fmt(h[k]["p90_ms"])] for k,n in labels.items()]),"",
        f"前向五段的宿主时间合计 {sum(h[k]['mean_ms'] for k in ['entities','boss','node_read','dag','head']):.2f} ms。反向和 DAG 递推是主要测量项，AdamW 也占明显时间。标量读回的宿主跨度包括等待先行工作，仅凭利用率或这一处同步无法推断全部设备空闲。独占吞吐使用不带模块探针的完整历史网络。"+link("profile"),"",
        "## 逐项成本与收益","",
        "deferred 在设备上保留 256 个标量，窗口末一次读回并沿用原 NumPy 均值。transfer 额外将九个输入改为 non_blocking 传输。prefetch 在此基础上用单线程提前打包下一批，窗口末排空队列。RSS 为进程每 32 步及边界抽样的峰值，可能延续上一窗口的分配器缓存；GPU 值为 PyTorch 重置计数后的分配峰值。","",
        table(cols,[row(m,[r for r in bench_rows if r["mode"]==m],baseline_s) for m in ("baseline","deferred","transfer","prefetch") if any(r["mode"]==m for r in bench_rows)]),"",
        "DAG 试验将逐层切片改成一次 unbind，保持逆序递推；fused 仅切换 PyTorch AdamW 的 CUDA 实现。下表在相同输入路径中正序、逆序测试候选。不同窗口有时钟和系统负载波动，单次或区间重叠的加速不代表稳定增益。","",
        table(cols,[row(k,[r for r in back if r["backend"]==k],ref) for k in dict.fromkeys(r["backend"] for r in back)]),"",
        f"默认环境的验收选择为 {chosen['input']} / {chosen['backend']}。每个窗口计时包含 256 次更新、完整历史开发面板和一次真实临时检查点及曲线保存；开发指标创新低时另保存 Best。池加载和模型恢复在窗口外。原始缓存和开发面板加载耗时 {read('load')['elapsed_s']:.1f} 秒。"+link("exclusive")+" · "+link("input-cost")+" · "+link("backends"),"",
        "## 数值与恢复验收","",
        "统一使用绝对误差上限 1e−5，保持样本物理张量字节与顺序、终点 RNG 精确相同。第一步比较 logits、BCE、裁剪前逐参数梯度和更新后全部参数。连续 32 步后比较全部参数、AdamW 状态及固定下一批的概率。恢复试验在第 16 步排空预取并落盘，再载入至第 32 步。",""]
    def compare_table(groups):
        return table(["路径","输入及 RNG","首步输出/损失","首步梯度","首步参数","32 步参数","AdamW 状态","预测概率","通过 / 恢复"],
            [[k,"一致" if r["samples_equal"] and r["rng_equal"] else "有差异",*[f"{r['errors'][x]['max_abs']:.2e}" for x in ["first","grad","first_update","params","moments","prediction"]],
              ("是" if r["accepted"] else "否")+" / "+("是" if r["resume"]["accepted"] else "否")] for k,r in groups.items()])
    passages.extend([compare_table({**eq,**beq}),"","预测差虽小，仍按原设定同时评估参数差。原路径自身复跑的差异给出了本机默认 CUDA 的数值背景。各张量组的逐位检查保存在机器账本。"+link("equivalence")+" · "+link("backend-equivalence"),""])
    if control:
        passages.extend(["### 确定性 CUDA 对照","","额外启动独立进程，对两侧同时设置确定性算法及 CUBLAS_WORKSPACE_CONFIG=:4096:8。源检查点、样本序列和原先的容差相同。该对照仅适用于显式确定性设置。","",compare_table(control),"",link("deterministic-equivalence"),""])
    if ct:
        first=ct[0];end=ct[1] if len(ct)>1 else first
        def ident(r):return r["mode"]+"/"+r["backend"]
        cr=[r for r in ct if ident(r)==ident(first)]
        passages.extend([table(cols,[row(k,[r for r in ct if ident(r)==k],med(cr,'total_s')) for k in dict.fromkeys(map(ident,ct))]),"",link("controlled-timing"),""])
    cr=[]
    for name,r in comp.items():
        rate=r["rates"];a=rate["native"]["worlds_per_s"];b=rate["encode"]["worlds_per_s"]
        cr.append([name,r["native_workers"],r["encoders"],fmt(med(r["windows"],"e2e_updates_s")),fmt(a),fmt(b),fmt(min(a,b)),fmt(r["elapsed_s"])])
    passages.extend(["## 资源竞争","","固定同一训练路径，同时从历史世界重新运行自然轨迹，并对既有原始分片独立重跑规范编码及压缩。两个后台任务在隔离目录运行，已有原始输入使编码始终有工作可取。产率按同一计时区间实际完工的 16 世界分片计算；两者较低者表示相同供需下可持续交付的世界数上限。总墙钟包含两次窗口恢复。","",
        table(["分配","采集并发","编码进程","训练端到端步/秒","采集世界/秒","编码世界/秒","两者较低值","区间秒"],
            [["独占",0,0,fmt(med(orig_kernel,'e2e_updates_s')),0,0,0,"—"],*cr]),"",link("competition"),""])
    orig=comp.get("original_allocation");small=comp.get("reduced_allocation");balanced=comp.get("encoder_limited")
    if orig and small:
        passages.extend([f"并发从 12 个采集、4 个编码降到 4+2 时，每秒训练步数增加 {100*(med(small['windows'],'e2e_updates_s')/med(orig['windows'],'e2e_updates_s')-1):.1f}%，同时每秒可交付自然世界数降低 {100*(1-small['rates']['native']['worlds_per_s']/orig['rates']['native']['worlds_per_s']):.1f}%。若仍需大量新经验，应同时衡量两项产出。",""])
    if balanced:
        cap=lambda r:min(r['rates'][k]['worlds_per_s'] for k in ('native','encode'))
        passages.extend([f"根据编码产能过剩的首轮测量，追加 12+1 分配。相比 12+4，训练端到端吞吐变化 {100*(med(balanced['windows'],'e2e_updates_s')/med(orig['windows'],'e2e_updates_s')-1):+.1f}%，可交付世界吞吐变化 {100*(cap(balanced)/cap(orig)-1):+.1f}%。这些是相同样本上的短窗观测。",""])
    if not balanced:passages.extend(["本轮实测了 12+4 和 4+2 两种并行分配。保留 12 路采集、只降编码并发的第三种分配没有进入计时结果。",""])
    if cpu:passages.extend([f"同批次纯 CPU 路径（PyTorch 单线程）为 {cpu['opt_updates_s']:.2f} 纯优化步/秒、{cpu['e2e_updates_s']:.2f} 端到端步/秒。"+link("cpu"),""])
    passages.extend(["## 归档","","正式 B-long、B-XL 的固定里程碑、Best、Latest 及冻结战斗和局外基线在试验前后核对 SHA-256。所有更新使用独立临时检查点。"+link("frozen-before")+" · "+link("frozen-after"),""])
    trace=maybe("kernel-trace",{})
    if trace:
        timing=trace.get("busy_union_ms_per_update");events=trace.get("device_events",0)
        desc=(f"独立确定性对照的六步活动追踪捕获 {events:,} 个 CUDA 活动，合并重叠区间后每步 CUDA 核与传输实际占用 {timing:.2f} 毫秒。"
              if events else "当前 Windows 性能分析后端未返回可用 CUDA 活动记录，因此设备计时限于原始实验的流事件跨度。")
        pos=passages.index("## 逐项成本与收益");passages[pos:pos]=[desc+link("kernel-trace"),""]
    if ct and len(ct)>=2:
        a=ct[0];target=next((r for r in ct if (r["mode"],r["backend"])!=(a["mode"],a["backend"])),ct[-1])
        key=lambda r:(r["mode"],r["backend"])
        base_control=[r for r in ct if key(r)==key(a)];final_control=[r for r in ct if key(r)==key(target)]
        code="/".join(key(target));accepted=control[code]["accepted"] and control[code]["resume"]["accepted"]
        conclusion=f"显式确定性 CUDA 下，{code} 与原路径的 32 步参数对照{'通过' if control[code]['accepted'] else '未通过'}，其自身的中途恢复对照{'通过' if control[code]['resume']['accepted'] else '未通过'}。其端到端吞吐为 {med(final_control,'e2e_updates_s'):.2f} 步/秒，同设置原路径为 {med(base_control,'e2e_updates_s'):.2f} 步/秒（按窗口时长中位数计算速度比 {med(base_control,'total_s')/med(final_control,'total_s'):.2f}×）。"
        passages[2:2]=[conclusion,""]
    qualified=maybe("qualified-timing",[])
    if qualified:
        old=[r for r in ct+qualified if r["mode"]=="baseline" and r["backend"]=="original"]
        new=[r for r in qualified if r["mode"]!="baseline"]
        if new:
            route=new[0]["mode"]+"/original"
            assert control[route]["accepted"] and control[route]["resume"]["accepted"]
            qtime=med(old,"total_s")/med(new,"total_s")
            passages[2:2]=[f"**通过等价性验收的实现**为显式确定性 CUDA 下的 {route}。共比较 {len(old)} 个原始窗口及 {len(new)} 个候选窗口。中位纯优化吞吐 {med(old,'opt_updates_s'):.2f} → {med(new,'opt_updates_s'):.2f} 步/秒，端到端吞吐 {med(old,'e2e_updates_s'):.2f} → {med(new,'e2e_updates_s'):.2f} 步/秒，按窗口时长中位数计算速度比 **{qtime:.2f}×**。"+link("qualified-timing"),""]
            passages.extend([f"验收通过路径在确定性对照中的抽样峰值 RSS 为 {med(new,'sampled_peak_rss_mib'):.1f} MiB（基线 {med(old,'sampled_peak_rss_mib'):.1f}），PyTorch GPU 分配峰值 {med(new,'gpu_peak_alloc_mib'):.1f} MiB（基线 {med(old,'gpu_peak_alloc_mib'):.1f}）；对应训练进程中分配器保留峰值 {med(new,'gpu_reserved_mib'):.1f} / {med(old,'gpu_reserved_mib'):.1f} MiB。",""])
    (repo/"docs/m1-rep-11c1-results.md").write_text("\n".join(passages),encoding="utf8")
if __name__=="__main__":main()
