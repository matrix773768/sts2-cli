# THROUGHPUT-4 复现和恢复

研究基点 `a39367f699ed15c5e99f5261c15ddec1b6a5ae79`。外置目录 `../sts2-assets/experiment-logs/throughput-4/` 保存独立原生源码副本、二进制、阶段收据、FULL 证据、计量和失败现场。仓库中的 `archive.json` 与 `external-index.json.gz` 记录完整 SHA-256。复现时使用独立 Job ID。

| 入口 | 用途 |
| --- | --- |
| `state.py` | 以约定研究基点开立唯一根目录和预算。已有目录时沿用现有 `study.json` |
| `supervise.py JOB build -- BUILD` | 用现场离线工具链从封存 EK 源材料构建隔离候选 |
| `run.py JOB baseline fixed` | 12 车道 EK + S + D 基准 |
| `run.py JOB pool fixed --build BUILD --executors 12 --slots 32` | 原生池有限线程、共享冻结权重，宿主原评分 |
| `run.py JOB pool fixed --build BUILD --direct --blocking-reader` | 去掉中央转发的继承私有管道 |
| `run.py JOB compact holdout --score-shadow --score-capture 192` | 独立共享 CPU 和紧凑输入逐值核对，附有界实际输入与到达记录 |
| `supervise.py JOB faults -- BUILD` | 延迟、取消、逆序、身份、截断和退出夹具 |
| `supervise.py JOB inference_bench -- CAPTURE_JOB cpu` | 按真实到达时间离线 CPU 合批，设备可替换为 `cuda` |
| `production.py run holdout sustained capacity` | 按 `production-plan.json` 唯一 Job ID 执行，重复启动时核查既有收据 |
| `supervise.py JOB natural -- BUILD pool` | 基于历史自然种子的双幕回归，按冻结配置可加 `--direct --blocking-reader` |
| `metrics.py NAME PREFIX... --figure` | 持续吞吐、角色计时、阶段和 P/E 计数 |
| `supervise.py JOB audit -- OUTPUT PREFIX...` | 独立旧读取器比对完整语义和 FULL 发布记录 |
| `seal.py verify` | 复核外置证据、源码和输入指纹 |

断流后先看 `checkpoint-*.json`、`production-plan.json`、各 Job 的启动身份及 Windows 退出收据。退出收据已确认正常且当前配置、证据与指纹全部一致的块会被复用。活动和异常 Job 都保留原始目录。对于缺收据或技术未决的块，先检查原进程及已发布完整资产，新的运行使用另一 Job 号。 [合同](../../docs/throughput-4-contract.md) · [架构](../../docs/throughput-4-architecture.md) · [结果](../../docs/throughput-4-results.md)
