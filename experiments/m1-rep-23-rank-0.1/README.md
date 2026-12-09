# REP-23-RANK-0.1

原生 FULL 见证复评、封存模型的地区分层和小规模同根反事实。 [研究合同](../../docs/m1-rep-23-rank-0.1-contract.md) · [结果](../../docs/m1-rep-23-rank-0.1-results.md) · [见证明细](witness-tables.md) · [地区明细](regional-tables.md)

在仓库根目录用项目 CPU Python 运行。结果存入相邻的 sts2-assets/experiment-logs/rep23-rank-0.1。示例用了独立运行 ID；每个阶段的 Windows Job 收据含墙钟、CPU 和工作器回收状态。

```powershell
$entry = 'experiments/m1-rep-23-rank-0.1/run.py'
$stop = (Get-Date).AddMinutes(55).ToString('o')
python $entry replay-probe witness --minutes 4 --deadline $stop -- --probe --workers 2
python $entry replay-witness witness --minutes 24 --deadline $stop -- --workers 12
python $entry replay-high reliability --minutes 10 --deadline $stop -- replay-witness
python $entry replay-regional regional --minutes 10 --deadline $stop
python $entry replay-counter-build rank01_build --minutes 20 --deadline $stop
python $entry replay-observe tactics --minutes 10 --deadline $stop -- replay-high --workers 6
python $entry replay-counter tactics --minutes 15 --deadline $stop -- replay-high --observe replay-observe --counter-build replay-counter-build --workers 6
```

见证计划先冻结每房型每折 32 个主键及少量固定次序的技术备份键。主运行三千余场全部通过。复现遇到不完整共同键时，可用 witness 的 `--reserve-from <主运行>` 取该折余量，并在 reliability 中指明 `--reserve <备份运行>`。

局内复盘先验收实际高精度对照中合同点名的两组精英差。追踪直接沿用原生搜寻及证明。对照只替换同一公开根的一次合法首动作，调试二进制与正式入口隔离。本文的 3 个对照根都被独立采样 16 次，每个键执行两臂。

```powershell
python experiments/m1-rep-23-rank-0.1/appendix.py reliability-v1 regional-v2
python experiments/m1-rep-23-rank-0.1/archive.py --verify
```

训练与确认的完整分层、逐卡按地区阶段选牌及原生成本均由 archive.json 与 external-index.json 指向。训练面板读取既有封存模型做打分，确认面板读取原确认的封存预测。
