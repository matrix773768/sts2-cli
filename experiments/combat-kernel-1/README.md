# COMBAT-KERNEL-1 复算与重建

从本机工作区的隔离工作树执行。脚本沿父目录查找 sts2-rep 及 sts2-assets。所有依赖使用原有 Windows Python、NumPy、orjson、PyTorch、离线 Rust GNU 目标和 n12 运行环境。不要加 -O。进入 experiments/combat-kernel-1 后执行。原始数据在 sts2-assets/experiment-logs/combat-kernel-1/run01。没有结果缓存参与测速。

## 已封存数据的读回

```powershell
$repo=(Resolve-Path ../..).Path
python -B -X utf8 recheck25.py "$repo" combat-kernel-1
python -B -X utf8 holdcold25.py held
```

首行检查索引中所有数据及源文件和报告，若同机轻量包在场也逐件对比。第二行按供体并行重读三臂全部回执，在原表存在时仅断言逐字节一致。请保持原读者和依赖版本。旧版 replay 复核文件引用该分区的 initial-reader.py，首版只对无 NumPy 标量的 replay 可用。cuts 的表生成修复了 NumPy JSON 输出，原生运行未重做。

## 复现流水

以下为原次序，供另一份空输出域重建。需要完整本机历史依赖、已通过 STORAGE-4 复核的目录和冻结开关。run01 已封存，不能原地重跑。复制到另一个工作区时保留 sts2-rep 及原资产相对关系，研究输出根应为空。开机状态、功耗和启动成本都会影响时间。setup25 锁定名单。release.json 记录清理本地提交后的六文件差异、清理收据和运行依赖的复验，用复现机的实际重新计算。诊断分支与开发、保留分开。

```powershell
$env:PYTHONUTF8='1'
python -B setup25.py
python -B qualify25.py legacy n12
python -B kbuild25.py fast
python -B kbuild25.py audit --profile
python -B qualify25.py qualify fast
python -B bench25.py replay audit proof 64 1 N,RC
python -B cold25.py replay
python -B bench25.py cuts fast cut 64 1 P,N,R,C,RC
python -B cold25.py cuts
python -B poolbuild25.py heap
python -B poolbench25.py qualify
python -B poolbench25.py poolcuts heap cut 64 1 P,N,M,RC,RCM
python -B cold25.py poolcuts
python -B poolbench25.py pilotfight heap fight 64 6 P,N,RC,RCM
python -B cold25.py pilotfight
python -B poolbench25.py devfast fast fight 64 11 P,N,RC
python -B holdcold25.py devfast
python -B tier25.py devfast fast cuts replay
python -B poolbench25.py held fast fight 2048 11 P,N,RC hold
python -B holdcold25.py held
python -B detail25.py detail
python -B probe25.py probe detail
$docs=(Resolve-Path ../../docs/combat-kernel-1).Path
python -B action25.py probe "$docs"
python -B metrics25.py "$docs"
python -B supplement25.py "$docs"
```

只有实际锁表仍为 2048 且各资格通过才能按上述数量执行。复现时 supplement25 在原读者快照缺席时检查随包冷读者身份。pooltest.rs 在隔离目录用与 builds.json 同一工具链的 rustc --edition 2021 -O 编译后执行，检查每个活跃分配、清零和每线程缓存上限。只用于实验，未纳入发布构建。

封存前完成全部读者、中文报告和索引，执行 seal25.py combat-kernel-1 工作树绝对路径。封存文件区分原始证据、可重建源码副本、未列入内容索引的私有构建缓存和 work 临时目录。无变动的旧模型等由 open.json 和 release.json 引用。分片按原开局独占，同名重启先核身份，再跳过存在的分片。禁止覆盖故障、未决或更换名单重抽。
