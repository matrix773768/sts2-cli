from report import main,tab,read,save
from host import REPO,HERE,OUT
from pathlib import Path
from collections import Counter
import hashlib,json,re,time,statistics as st,gzip
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for buf in iter(lambda:f.read(1<<20),b""):h.update(buf)
    return h.hexdigest()
def finish():
    doc,results,scaling=main()
    switch=read(REPO/"experiments/m1-rep-12c/formal-seal.json")
    archive=REPO.parent/"sts2-assets"
    policies=read(REPO/"experiments/m1-rep-12b-night/final-seal.json")
    pins=dict(switch["frozen"])
    pins.update(K1_actor=policies["configs"]["K1"]["actor"],K1_exe=policies["configs"]["K1"]["binary"],greedy=policies["configs"]["A"]["binary"])
    assert all(sha(archive/v["path"])==v["sha256"] for v in pins.values())
    assert sha(archive/"engine-builds/rep12c-v1/target/release/rep12c.exe")==switch["new_exe"]
    def binding(p):return dict(path=p.relative_to(REPO.parent).as_posix(),size=p.stat().st_size,sha256=sha(p))
    micro=read(OUT/"engine-micro.json");small=read(OUT/"map-public-micro.json")
    assert min(Counter(r["engine"] for r in micro).values())>=3
    sample={r["engine"]:r for r in small}
    assert sample["mentor"]["states"]==sample["spireborn"]["states"]==sample["project"]["states"]
    assert sample["mentor"]["points"]==sample["project"]["points"]
    matches=sum(a==b for a,b in zip(sample["mentor"]["points"],sample["spireborn"]["points"]))
    cfg=read(OUT/"batch-inference.json")
    inputs=sorted((archive/"experiment-logs/infra-fast-0").glob("*"))
    bins=list((archive/"engine-builds/infra-fast-micro/target/release").glob("micro_*.exe"))+list((archive/"engine-builds/infra-fast-meter-v1/target/release").glob("*.exe"))
    bins.append(archive/"engine-builds/infra-fast-meter-v1/pipe.exe")
    docsroot=archive/"engine-builds/infra-fast-spireborn"
    refs=[docsroot/f for f in ["docs/perf.md","docs/specs/perf-plan.md","docs/research/rln24-sim-speed-review.md","Cargo.toml","crates/sts2-core/src/lib.rs"]]
    source=REPO.parent/"infra3a-src/sts2-rs";snapshot=json.loads((REPO.parent/"infra3a-tools/manifest.json").read_bytes())
    exact=[];different=[]
    for name,oid in snapshot:
        if not any(name.startswith("sts2-rs/crates/"+k+"/") for k in ["sts2-core","sts2-content","sts2-srchash"]):continue
        path=source.parent/name
        if not path.is_file():continue
        b=path.read_bytes();found=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        if found==oid:exact.append(name)
        else:different.append(name)
    save("provenance.json",dict(base="9d31e872fbcff9e74ecdfe2aae79d9aa178125d9",models_and_tools=pins,probe_exe=switch["new_exe"],bulk=[binding(p) for p in inputs if p.is_file()],binaries=[binding(p) for p in bins],external_sources=[binding(p) for p in refs],mentor_tree="7d6d9e97d5a21e307c4afcd0b2d3eca1c4fecbbb",mentor_manifest=binding(REPO.parent/"infra3a-tools/manifest.json"),mentor_source_matching_blobs=len(exact),mentor_different=different,corpus_seed_range=[4290300000,4290300047],no_training=True))
    hosts={p.stem:read(p) for p in OUT.glob("*-host.json")}
    for name,receipt in hosts.items():
        assert receipt["drained"] and (receipt["exit"]==0 or name=="engine_micro-host"),name
    resources=[]
    for path in sorted(OUT.glob("steady-*.json")):
        cfg=read(path)
        for i,r in enumerate(cfg["rounds"]):
            samples=[s for s in hosts["final_suite-host"]["samples"] if r["start"]<=s["epoch"]<=r["start"]+r["wall"]]
            g=[item for s in samples for item in (s["gpus"] or [])]
            resources.append(dict(trial=path.stem,round=i,wall=r["wall"],cpu=r["cpu"],average_job_cpu_pct=100*r["cpu"]/16/r["wall"],samples=len(samples),system_available_ram_mb=[s["ram_mb"] for s in samples],gpu_device_util_pct=[z["utilization_pct"] for z in g],gpu_device_memory_used_mb=[z["used_mb"] for z in g],gpu_temp_c=[z["temperature_c"] for z in g],cpu_package_temp_c=None))
    save("per-config-resources.json",resources)
    doc+=["传感器按各热配置的起止时间重新关联，保留每段可用内存、设备利用率、显存与温度的原始观测。作业内存峰值为该监督器存续期间累计记录的最高值。[分配置资源样本](../experiments/m1-infra-fast-0/per-config-resources.json)",""]
    topo=read(OUT/"map-topology.json")
    assert topo["mentor"]==topo["project"] and len(topo["mentor"])==256
    equal=sum(a==b for a,b in zip(topo["spireborn"],topo["mentor"]))
    doc += [f"地图另做可达图复核。由起点沿子边遍历，按起终坐标排序边集，再比 SHA-256。Mentor 与项目 256/256 一致，Spireborn 与 Mentor 为 {equal}/256。仅比较连通结构，房间种类及 RNG 后继仍需独立比对。Spireborn 的 points() 排除独立存放的起点与 Boss 点，原始容器计数不能代替图等价检验。[逐种子可达图摘要](../experiments/m1-infra-fast-0/map-topology.json)",""]
    doc += [f"A 和 B 的原生未细分残项分别占 {results['A']['layers']['native']['all_native_other'][1]/results['A']['wall']:.1%} 和 {results['B']['layers']['native']['all_native_other'][1]/results['B']['wall']:.1%}。其中包含收集器控制、临时对象构造、日志组织及未设探针的调用。后续优化这些区间需要更细采样。",""]
    doc += ["16 个共同世界上，从 Rust 发往 Python 的实际请求量为 "+
        "、".join(f"{k} {r['counts']['request_bytes']/2**20:.1f} MiB" for k,r in results.items())+
        "。这些字节还未包括写入 episodes.json 的完整原生见证。两份 Mentor 驱动在跨引擎短带及地图试验中显式设置 v0.111.0，以匹配 Spireborn 文档的机制基准口径。正式策略剖析保留 v0.113.0。",""]
    time_end=time.time()
    from datetime import datetime
    beg=datetime.fromisoformat("2026-12-04T13:39:51+08:00").timestamp()
    breakdown=["# 每策略的互斥计时","",
        "四个共同分片合计 16 个完整世界。原生和 Python 的墙钟分别沿本语言的调用栈排除嵌套时间。跨进程等待可能同时出现在两侧。线程 CPU 秒由 Windows 或 Python 的线程时钟读取，子进程重放的 CPU 另列。",""]
    for arm,r in results.items():
        breakdown+=["## "+arm,"",tab(["端","计时区间","调用数","累计墙钟秒","线程 CPU 秒","墙钟 µs/次"],[[lang,k,n,f"{w:.5f}",f"{c:.5f}",f"{w*1e6/n:.1f}"] for lang,data in r["layers"].items() for k,(n,w,c) in data.items()]),"",f"含子进程的独立重放用去 {r['audit_cpu']:.3f} 作业 CPU 秒。",""]
    (OUT/"layer-timings.md").write_text("\n".join(breakdown),encoding="utf8")
    rpc=read(OUT/"pipe-and-codec.json")
    groups=[[q for q in rpc if q["arm"]==k] for k in ["U","A","K1","B"]]
    at=doc.index("## 硬件扩展")
    doc[at:at]=["### 固定消息上的通信拆分","",
        tab(["策略","往返数","平均请求加回复 KiB","预序列化往返 µs","往返作业 CPU µs","离线 JSON 解/编码 µs"],[[rr[0]["arm"],sum(q["calls"] for q in rr),f"{rr[0]['bytes']/rr[0]['calls']/1024:.2f}",*[f"{1e6*sum(q[k] for q in rr)/sum(q['calls'] for q in rr):.1f}" for k in ("pipe_wall","pipe_job_cpu","codec_wall")]] for rr in groups]),"",
        "Rust 从内存逐条重发实际请求，Python 收整行并逐字节核对，回写预先保存的原答案。每臂最多 48 条实际消息，循环 10 次，三轮正反序。传输行含 Python 收行和字节比较。JSON 列另外在内存里解原请求并编码原回复。实际 RPC 还含 Rust 侧构造 JSON、背压和模型计算。它们不能再加到生产计时上。[逐层调用及实际 CPU](../experiments/m1-infra-fast-0/layer-timings.md) · [通信原始计时](../experiments/m1-infra-fast-0/pipe-and-codec.json)",""]
    rev=read(OUT/"batch-reverse.json")["results"]
    at=doc.index("## 三引擎同机调查")
    doc[at:at]=["GPU 在独占环境再按反向顺序复测。192 个实际菜单上，CPU 单请求、CPU 四请求、GPU 单请求和 GPU 十六请求处理全部输入的热中位耗时依次为 "+
        "、".join(f"{st.median(rev[k]['repeats'])*1000:.1f} ms" for k in ("cpu-1","cpu-4","cuda-1","cuda-16"))+
        f"。GPU 十六请求改选 {rev['cuda-16']['selection_flips']} 个菜单。若仅按新分数的前两名相差至多 0.0001 HP 标记 CPU 复算，需标记 {rev['cuda-16']['near_top_1e4_hp']} 个菜单，阈值外仍有 {rev['cuda-16']['flips_outside_near_top']} 次改选。此诊断没有测量混合服务的耗时或给出误差上界。独立服务的调度和凑批仍需另测。[反序复核](../experiments/m1-infra-fast-0/batch-reverse.json)",""]
    save("compute-ledger.json",dict(start=beg,deadline=beg+2700,archived_at=time_end,elapsed_s=time_end-beg,supervisors={k:{i:v[i] for i in ("start","end","exit","drained")} for k,v in hosts.items()},cpu_accounting="Job accumulated child user+kernel, not wall multiplied by lanes. Native thread CPU sampled with Windows GetThreadTimes. See layers-* and steady-* for per-block totals. External factory stage was stopped after three complete rotated repeats.",limitations=["Initial failed affinity trial and earlier rebuild attempts reused supervisor summary names. Their complete CPU histories cannot be reconstructed.","Package CPU temperature unavailable (ACPI access denied).","No coalescing service was deployed. Cross-device numerical differences observed."]))
    def impact(policy,lang,keys):
        r=results[policy];secs=sum(r["layers"][lang].get(k,[0,0,0])[1] for k in keys)
        return f"{secs/r['wall']:.1%}，若减半 {r['wall']/(r['wall']-.5*secs):.3f}×"
    leaders=[]
    for k in ["A","K1","B"]:
        r=results[k]
        for lang,skip in [("native",{"all_native_other","python_wait","rpc_render_write"}),("python",{"wait_native_and_read_pipe","verification_digest","process_start","independent_native_audit"})]:
            name,vals=max(((name,v) for name,v in r["layers"][lang].items() if name not in skip),key=lambda pair:pair[1][1])
            leaders.append([k,lang,name,f"{100*vals[1]/r['wall']:.1f}%",round(vals[1],2)])
    doc+=[f"同机核对了 96 个公开观测（32 个种子 × 3 个时点）。在 256 个相同拼写的地图种子上，Spireborn 与 Mentor 的节点数相同 {matches} 次。不同引擎的节点容器、边界点及游戏规则口径需要逐图对齐。两个 Mentor 血缘实现的五项公开观测和节点计数全部吻合。上游保留源与本地来源清单对上 {len(exact)} 个 Git blob，存在 {len(different)} 个内容差异，见来源索引。","",
    "## 优化优先级","",tab(["策略","位置","最大已命名计算阶段¹","占该臂墙钟","累计秒"],leaders),"",
    "¹ 排除等待、其余原生、进程启动、独立核验和专用于核对的摘要。RPC 写管道含背压，单独列账。下表均为敏感性估计，假定该部分耗时减半、其余耗时不动。跨方案共享的部分不能相加。","",
    tab(["方案","工程成本 / 语义风险","本轮证据及潜在端到端收益"],[
      ["U5313 原生前向与特征共用","中 / 中","U5313 已在 Rust。A 前向占比 "+impact("A","native",["actor_forward"])+"。先复用同一公开状态的输入、图和结果，逐个核对排序和平局。"],
      ["紧凑消息与原生 C 评价","中高 / 中高","A 上 C 模型、构造行与打包 "+impact("A","python",["base_C_forward","base_C_public_rows","base_C_batch_pack_unpack"])+"。先对冻结值做单菜单对齐，消除跨语言重复构造。"],
      ["Rust 原生化组合组织","中 / 中","K1 纯提案组织 "+impact("K1","python",["combo_organize"])+"。提案排序和浮点阈值敏感，应包含释放次序比对。"],
      ["前缀共享及公开实体缓存","中 / 中","A 原生帧、战斗投影和 Actor 编码 "+impact("A","native",["frame","board","encoding"])+"。已有旧网公开缓存 48 个配对跑局比较从 73.20 降至 70.33 CPU 秒。跨根缓存需绑定版本、公开信念、牌实例和实际局面。"],
      ["跨工作器 GPU 批处理","高 / 高","离线合批有真实改选，实际队列及延迟未测。B 全部 C 前向 "+impact("B","python",["base_C_forward","probe_C_forward"])+"。先验证近似平局时原 CPU 路线重算。"],
      ["预演后继去重及增量编码","中 / 中","B 仅预演 C 输入构造与打包 "+impact("B","python",["probe_C_public_rows","probe_C_batch_pack_unpack"])+"。原版已按完整后继去重。新键需包含完整机制和缺失标志，核对原输出。"],
      ["状态复制和外部引擎局部移植","低至中 / 中高","K1 已计时复制点 "+impact("K1","native",["copy_sites"])+"。先测可复用缓冲区，禁止用部分公开观测代替物理状态等价。"],
      ["地图生成优化","中 / 高","A 原生地图生成 "+impact("A","native",["map"])+"。优先避免重复构造；移植增量段索引需逐种子比对节点、边、房间和 RNG 推进。"],
    ]),"",
    f"建议下一轮先以 {max((k for k in scaling if k.isdigit()),key=lambda k:scaling[k]['wps'])} 通道作为该硬件的吞吐对照，同时保留 1 和 8 通道测单位 CPU 成本。第一项工程试验应缩减 A/B 候选从公开状态构造到传输的重复工作，并保留原 U5313 数值路径和所有核验。对 K1 单列提案组织、Actor 与前缀缓存的调用负载做消融。通过共用硬件获得的扩展不计作算法加速。固定硬件和合同下 3–5 倍的端到端收益尚无实测支持。","",
    "## 复现、核验与证据范围","",
    "在基点的独立工作副本和对应 sts2-assets 快照上使用 engine/InfraFast。host.py 用 Windows Job 隔离每个工作树并执行绝对截止。复验时设置本次自己的 INFRA_FAST_DEADLINE（含时区的 ISO 时间），使用单独的输出工作区。按顺序运行 host.py 加 fetch_external、build_meter、engine_micro、map_public、batch_inference、fixed_roots、scale、final_suite、post_confirm、map_topology，最后运行 archive_study.py。GPU 微测使用既有 CUDA venv。16 个热配置重复分片和四臂正式剖析在编译、GPU 测试及外部微基准结束后串行完成。早期带并发编译的探索性曲线使用 scale-*，热曲线采用 steady-*。","",
    "初次绑核调用传入了错误宽度的 Windows 句柄，相关工作器已回收，修正后重测。原生计时的 Windows 线程时钟只存在于独立构建。初次 CUDA 环境缺 orjson，改为在该环境直接加载同一冻结网络类与权重。外部基准三轮全部完整后按机时收回工作器，中断的下一轮没有进入统计。早期失败或重试的监督器摘要复用了名称，无法逐次还原它们的全部 CPU 采样。正式结果保有逐段原始账本。","",
    "[P01–P10 架构偏差和判别性检验](../experiments/m1-infra-fast-0/issues.md) · [源、权重、二进制及物理账本索引](../experiments/m1-infra-fast-0/provenance.json) · [计算账本与停机收据](../experiments/m1-infra-fast-0/compute-ledger.json) · [复现入口](../engine/InfraFast/host.py)"]
    out=REPO/"docs/m1-infra-fast-0-results.md";out.write_text("\n".join(doc)+"\n",encoding="utf8")
    for link in re.findall(r"\]\(([^)]+)\)",out.read_text(encoding="utf8")):
        if not link.startswith("https://"):assert (out.parent/link).exists(),link
    assert time_end<beg+2700
if __name__=="__main__":finish()
