# REP-12H-NIGHT 实验合同、资产与复现

实验基点为 `e8b405a09f0a9da00f8841fefb40c2995a9a9754`。正式时钟使用北京时间 2026-12-04 23:42:13 至 2026-12-05 08:42:13。独立确认预留从 07:12:13 开始，最后 45 分钟留给核验、归档和停止。用户允许最大限度利用现有硬件。没有启用上一轮夜间的 CPU 上限、能效核绑定或低优先级。原生与 CPU 推理复用冻结模型路径。

各阶段从 [`protocol.json`](protocol.json) 读取冻结策略、原生构建和来源世界范围。12D、12F、12G 尚未打开的确认世界保持封存。训练、开发、离线独立复评、战斗独立确认和整幕确认各用不同来源范围。扭动虫回放沿用历次诊断种子。

## 复现入口

从本仓库根目录执行。要求已有原研究布局的相邻 `sts2-assets`、`infra3a-tools`，以及 REP-12G 使用的 Python 3.10 和 PyTorch CPU 环境。先选一个从未使用的复现编号。复现采用固定实验种子，新编号单独写资产、二进制和账本。

```powershell
$env:REP12H_REPRO_ID = 'recheck-01'
$env:REP12H_REPRO_START = (Get-Date).ToString('o')
$night = 'engine/NightValue/night_host.py'
python -X utf8 $night build
python -X utf8 $night reveal pilot 64 96
python -X utf8 $night h0 gate
python -X utf8 $night h0 cost
python -X utf8 $night h0 inputs
python -X utf8 $night h0 historical
python -X utf8 $night future_probe
python -X utf8 $night future_probe review
python -X utf8 $night future_probe cost
python -X utf8 $night reveal produce r_train 1280 1024
python -X utf8 $night reveal produce r_dev 256 224
python -X utf8 $night reveal fit 1024 224 2048
python -X utf8 $night value collect v_train 16384 14
python -X utf8 $night value collect v_dev 1024 12
python -X utf8 $night value fit 16384 1024 8192
python -X utf8 $night h0 encoders
python -X utf8 $night h0 resume
python -X utf8 $night campaign
python -X utf8 $night evaluate diagnose h2
python -X utf8 engine/NightValue/report.py --final
```

测试准备时可分别并行原生生产和 R/V 训练，正式账本按实际启动和结束时刻计费。各工作组写入自己的日志和 Windows Job 存活收据。归档冻结 SHA-256 和字节长度，并见证全部 Job 活跃数归零。主训练的 `latest` 保留优化器、采样器和覆盖统计。恢复同一运行时，在同一复现编号内重跑原阶段命令。模型和原生续策的冻结身份须匹配。主目录里的最终结果记录由本次正式时钟生成。

## 账本入口

- `h0-*.json` 保存原生门槛、历史病例和基线耗时。`build.json` 保存原生源文件和二进制字节身份。
- `r-roots-*` 和 `r-label-*` 保存原始随机动作调查、参考路线、标签索引、真实续战与排除理由。`r-pilot-noise.json` 记录 1/4/8 次采样的独立复评差。`r-fit-*` 保存检查点、阈值、分类误差、曲线与曝光数。
- `f-development.json` 保存触发、对照、P10 单牌试验和真正条件下一个 C 的逐根账本入口。模拟试探仅用于计算分配，独立标签来自原有 12G 真结算。
- `v-v_train-*`、`v-v_dev-*` 和 `v-fit-*` 保存 A32 自然轨迹、来源世界、样本数量、故障状态、更新曲线及固定步权重。
- `battle-*.json`、`confirmation-seal.json`、`acts-*.json` 保存共同开发集和事前封存的确认合同。未打开面板另有判定收据。
- `asset-index.json.gz` 汇总外置数据、训练权重、原生重放、原始日志和恢复入口。`compute-ledger.json.gz` 记录各阶段 Job CPU 工时、绝对墙钟及传感器采样，进程树嵌套工时只汇总一次。`archive.json` 绑定本目录账本的字节身份。

[研究结果](../../docs/m1-rep-12h-night-results.md)
