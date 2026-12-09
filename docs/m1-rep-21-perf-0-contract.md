# REP-21-PERF-0 性能基准合同

研究基点为 `475dcacc6a6991fd433441e2fbc8beb512a89e3c`，分支 `research/m1-rep-9d2a`。使用 v0.113.0 Ironclad A10、NoSL、U5313 和不带终局保障的 B2-NBC。普通房用 J-B-2048/O96 和 B/C 条件报价，精英及 Boss 用 B40@98304/O96 和 B 条件报价。P-A/K2、准入差值和搜索预算按正式配置。原局外用 B-XL@32000 和 REP-5。OV1 对照用原 OV64 Best@3072 及 OUTER-1 BV64 Best@3072，Growth 用 OUTER-4 Best@2048 和 OUTER-3 BV64-PROGRESS Best@12288。路线候选用原生合法菜单、ε=0 和胜率读出。[正式策略](../configs/rep-battle-official.json) · [冻结名单和资产](../experiments/m1-rep-21-perf-0/panels.json)

| 面板 | 固定来源与计量单位 | 工程复验 |
|---|---|---|
| BATTLE | 96 个 OUTER-3 已核验合法标准化战斗入口，房型各 32。先按房型和 HP 分层，层内按稳定哈希取样。另有 12 个按历史终局拒绝长度、C 根数和服务时长排列的专项见证。 | 动作、根与实际转移、候选评分、条件键与报价、结算与独立证明逐字段比对。 |
| RUN | OUTER-4 已开启确认分片前 128 个自然种子，Official、OV1、Growth 三臂轮换。同菜单专项复用 Official 路线菜单。 | 核对真实动作、公开轨迹、构筑及资源、所有战斗报价和局外回调分数。独立实际带、条件带及局外资源重放均执行。 |
| BUILD | 512 个 OUTER-3 已核验查询，按请求哈希取样。请求由归档世界、前缀、遭遇、HP 和随机键定位。并发用同一 96 条前缀。 | 计量原生查询、真实带与条件短带证明；合法失败结算也是有效监督，技术未决单列。 |
| RELABEL | OUTER-2 训练分片 0、37、74、111、148、185，共 192 个历史世界，沿用 OUTER-4 的 BV64-PROGRESS 在线编码与 Query 面板。 | 非 BV 字段及旧掩码逐项等值，新张量与封存 OUTER-4 张量按 `rtol=2e-5`、`atol=2e-4` 验证，并保存逐分片最大误差。 |
| LEARN | OUTER-3 `train_rows(probe=True)` 固定先导库存及 `battle-dev`，OUTER-4 4 个训练分片、1 个开发分片。批量 128，各运行 512 个计时更新，另有预热和分项诊断。 | 独立内存模型及优化器，保留有限损失、开发评价统计和临时检查点写盘及复载时间。临时性能检查点由作业回收。 |

名单来自已开启资产，供回归与性能诊断使用。BATTLE 同权房型采样，BUILD 随上游的标准化生产构成。当前 RUN 使用 OUTER-4 已通过 Official/Identity 验收的原生观测收集器，Official 走原局外基策。标准化查询使用 OUTER-3 原生收集器和其独立验证器。报告中分别列出已封存的正式二进制和实际测量的 Release 产物。[OUTER-4 身份验收](../experiments/m1-rep-20-outer-4/engineering-acceptance.json) · [OUTER-3 原生收集器](../experiments/m1-rep-20-outer-3/native-collector.json)

## 时间口径

- Windows Job 墙钟与 CPU 秒包含进程树、预读及观测收据。`wall_s` 的原生执行窗口自处理完历史输入开始，包含进程池初始化、实际执行、独立证明、结果处理及关闭。`input_s` 单独记录历史输入校验和比较摘要准备。整机吞吐使用执行窗口。Job CPU 秒同时给出预读口径。
- 每局/场服务时间单列平均值、中位数、P95、最大值。P95 使用最近秩。首个工作实例含冷进程调用，进程池初始化另有 `setup_s`。预热后的观测可能继续遇到新模型首次加载。
- Python `pipe_read_and_native_ns` 包含原生计算、管道等待和进程争用。原生写入可能与 Python 读阻塞重叠，C 短带评分可能嵌套于 Python `outside_ns`。C 网络 `C_shapes` 的第一维是前向候选样本，第二维是编码槽数。Actor、O96、B/C 的原生边界计时按实际包含关系解读。无法排他的部分列为剩余。
- GPU 前向和训练计量保留同步端到端窗以及 CUDA 事件的流经过时间。流计时可能包含调度空隙。GPU 利用率和显存取自 Windows Job 的 `nvidia-smi` 定期采样。
- 固定模型、策略和输入都按内容校验。程序只能向唯一新命名的性能目录落盘，使用绝对截止与 kill-on-close Windows Job。每个收据复核 `active_after=0`。基准不与历史资产共用输出目录。

[统一命令](../experiments/m1-rep-21-perf-0/README.md) · [调查结果](m1-rep-21-perf-0-results.md) · [后续验证](m1-rep-21-performance-roadmap.md)
