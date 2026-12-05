# FAST-1 复现与账本

基点 `3565da2b56b2918f2d10d34ab36f5976051f6d53`。工作目录使用 sts2-rep 仓库根目录，旁边保留 sts2-assets、infra3a-tools、rep3e-build。CPU 用历史 Python 3.10 和 CPU PyTorch，独立 CUDA 服务使用 rep3e-build/venv。两个环境只加载项目的冻结 C 权重。原始研究运行编号为 `first`。

## 开发面板与计时

32 个连续开发种子 4294800000 至 4294800031。每个世界从原生 A10 铁甲初始状态出发，在第一幕 Boss 通关或死亡时结束。原版、优化版、各通道和反序重复使用同一面板。条件续战另取 12G/12H 已打开的 pilot 轨迹。权重、预算、局外策略和原生核验入口由 [12H 合同](../m1-rep-12h-night/protocol.json) 固定。

每个配置启动新的 Python 池。1/8 通道使用 1/8 个进程，16 通道使用 8 个进程各两条线程。每个通道拥有独立的收集上下文，从共同任务队列领取下一个世界。冷态从进程启动之前起算，暖态紧接第一遍完成。每遍计到最后一个已独立核验、压缩落盘并返回摘要的世界。单世界服务延迟从通道开始处理起算。冷态整机墙钟另包含启动、载入和等待空闲通道。第二次按相反的预算、通道及后端顺序测量。正式曲线独占研究作业时段。

## 运行

选择新的运行编号。所有阶段共用同一含时区的绝对截止。下列命令需在同一 PowerShell 会话执行。生成二进制时并行度为 4。随后只运行一项性能试验。

```powershell
$env:FAST1_RUN = 'recheck-01'
$env:FAST1_DEADLINE = (Get-Date).AddMinutes(120).ToString('o')
$guard = 'engine/InfraFast1/guard.py'
python -X utf8 $guard failure_review
python -X utf8 $guard review_replay
python -X utf8 $guard review_book
python -X utf8 $guard build
python -X utf8 $guard build --pre-actor
python -X utf8 $guard measure accept --lanes 8
python -X utf8 $guard batch_study capture
python -X utf8 $guard batch_study micro
python -X utf8 $guard batch_study online
python -X utf8 $guard score_pairs
python -X utf8 $guard diagnostics conditional
python -X utf8 $guard diagnostics layers
python -X utf8 $guard diagnostics transport
python -X utf8 $guard measure formal
python -X utf8 $guard ablation
python -X utf8 $guard proof_study micro
python -X utf8 $guard measure accept-proof --lanes 8
python -X utf8 $guard build --compact
python -X utf8 $guard measure accept-compact --lanes 8
python -X utf8 $guard compact_study
python -X utf8 $guard measure produce --arms O96 --lanes 1 --n 1
python -X utf8 $guard validate
python -X utf8 $guard report
python -X utf8 engine/InfraFast1/archive.py
python -X utf8 engine/InfraFast1/archive.py --verify
```

收集器从 CREATE_SUSPENDED 状态加入 Windows Job Object 后恢复。推理服务、原生收集、独立核验和进程池子进程继承 Job。守卫在截止时终止进程树，退出时读取内核 Job 活跃数。阶段输出和失败日志均有运行编号。复现遇到失败时保留首次收据，在同一编号内可以继续尚未完成的配置。

在新运行编号内完成 `build --compact` 后，可直接生产一次固定面板经验。下面以 O96 为例，每个世界均由独立冻结原生引擎核验，并在该编号的 `experience/produce-O96-16-32/pass-0` 下生成逐世界压缩包。

```powershell
python -X utf8 $guard measure produce --arms O96 --lanes 16 --n 32
```

首轮矩阵每个版本、预算、通道都有两次独立冷启动，各附带一遍暖态。紧凑版追加矩阵在 16 通道每个进程池连续四遍，首遍为冷态。可选的 `proof_study sustained` 另测常驻核验的贡献，每池连续五遍。归档程序在最后一个 Job 回收后生成索引，并核对过程回执。封存后可直接执行最后一条只读校验。复现时两篇复盘和 docs 结果沿用同一交付文件名，需要留存首轮工作文本时使用独立检出。外部原始资产和每轮性能账本以运行编号区分。

首轮绝对截止为北京时间 12:48:10，用户追加 30 分钟后为 13:18:10，先前启动的作业保留原截止。追加构建使用独立二进制和源码目录。紧凑 C 在每个菜单内绑定完整公开 CardFact，维持原生去重及独立重放。额外矩阵优先 16 和 8 通道，然后是 1 通道，逐配置根据已测墙钟保留归档时间。各配置的经验与单通道原版逐份比对。

## 实现与资产

- [构建入口](../../engine/InfraFast1/build.py) 从两份冻结原生源码生成隔离的搜索收集器。[U5313 特化](../../engine/InfraFast1/actor.py) 包含逐位对照入口。
- [原生和 Python 流水线](../../engine/InfraFast1/pipeline.py) 保留逐菜单 CPU 评分与实际物理部署。优化传输协议由这个入口还原菜单。独立原生核验仍读取物理动作带。
- [批量服务](../../engine/InfraFast1/service.py) 与[紧凑传输](../../engine/InfraFast1/batch_client.py) 使用每通道专用的继承管道。请求携带序号、候选行数、实体宽度、分组数、FP32 行表和 int32 索引。返回时按原切片、序号和候选顺序拆分。终局评分留在原通道。
- [原生卡牌事实表](../../engine/InfraFast1/public_cards.rs) 和[分支所有权及实体投影](../../engine/InfraFast1/row_fast.py) 是紧凑版的改动入口。Python 通道可用 `Lane('O64', 'compact')` 持续领取同一预算的既有开发作业。正式测试使用固定面板，所有实际动作另由[冻结独立核验进程](../../engine/InfraFast1/proof_worker.py) 重放。
- [测量入口](../../engine/InfraFast1/measure.py) 生成冷暖曲线。[共享服务试验](../../engine/InfraFast1/batch_study.py) 分开记录张量微测、在线影子评价、研究选择和经验性回算。服务账本中的排队时间从完整请求抵达服务端起算，客户端往返另计编码与管道开销。
- `first/jobs` 记录每次启动的参数、CPU、系统与 GPU 采样、进程退出码和回收数。其他 `first/*.json` 给出配置、每世界摘要和阶段计时。原始经验、验收双臂、张量、参考源码和工作器日志位于相邻 `sts2-assets/experiment-logs/infra-fast-1/first`。隔离编译源码与二进制位于 `sts2-assets/engine-builds/infra-fast-1/first`。
- [12H 十例入口](../m1-rep-12h-night/failure-review.md) 由已有公开证据导出。[七个现场的中文战斗记录](../m1-rep-12h-night/physical-decision-review.md) 使用原生公开帧、同根续战和双评分。[物理恢复](../../engine/InfraFast1/review_replay.py) 和[战斗记录生成](../../engine/InfraFast1/review_book.py) 可独立复现。[结果报告](../../docs/m1-infra-fast-1-results.md) 给出各吞吐口径与部署资格。
