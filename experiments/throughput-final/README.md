# THROUGHPUT-FINAL 复核入口

[决策报告](../../docs/throughput-final-results.md) · [同负载计算预算](budget.json) · [诊断、配对区间及统计效率](results.json) · [资源与指纹账本](archive.json)

基点 `b99954313dd1da4eba8d0abf63f75092606c636c`。上游容量和源代码指纹来自 THROUGHPUT-8。原始收据、诊断证据、隔离构建和复评文件位于并列的 `sts2-assets/experiment-logs/throughput-final/`。本研究未向训练库存登记任何样本。所有入口均按新的作业目录写入，旧 Job ID 会被拒绝。已封存环境的首选复核命令是只读的：

```powershell
python -B experiments/throughput-final/seal.py verify
```

### 计算及证据范围

- `budget.py` 重读四个 5,760 场容量块的已验证标签、进程账及读验成本，生成同供给的资源敏感性估算。`common.py` 从封存索引验证 SHA-256，依据预先定义的来源哈希选择子样本。
- `run.py JOB smoke|panel` 在一个受监管 Job 内运行独立 stream 收集器和 S 证明器。`probe.py` 对相同入口运行真实前向、按实测输入回放输出、固定动作和自由贪心。原始证明以诊断身份保留。
- `run.py JOB proof-floor` 在固定实际轨迹上重建历史菜单、重新证明全部已发生条件短带，再发布完整证据。`run.py JOB dense` 在四个完整菜单上检查重复评分输入、实体行、候选与输出位。
- `build_oracle.py` 以冻结源码和已安装离线工具链构建一次隔离诊断程序。`joint_oracle.py` 使用封存的 `build-01/binary.json`，在 stream 模式下记录、消耗并核对搜索分支动作排序，交错切换评价器回放。常规原生池沿用历史二进制。
- `load_run.py JOB ARM [--panel mixed|natural|menu]` 使用真实 Default-12、阻塞池、S 证明和 D 发布。可选臂为 `o96`、`actor`、`o8`、`o8-bc`。诊断策略差异只在本目录的 `load_probe.py` 内生效。`mixed` 是 720 条共同入口，`natural` 是 256 个不同 seed 的第二幕普通实际 HP 战斗，`menu` 是分幕抽取的 24 个完整祖先菜单、每菜单 80 场。该入口会检查磁盘余量和本轮既有资产，不得复用已有输出目录。
- `analyze.py` 使用独立旧读器重建证据，检查条件键、合法选择、终局及语义摘要。按祖先重采样，并在两个来源折之间评估仅看幕次和房型的派发方案。`correction.py` 估计低成本续策配对校正的统计效率，分开计算绝对 HP 和同菜单相对跳过的收益。
- `seal.py` 绑定归档与上游指纹、Windows Job 退出收据、空间预算和代码身份。重测应在独立的新外置根中复用这些入口与基点资产。归档验证使用原相对路径。

### 计量约定

主预算以千位制 GB、kB 和 CPU ms/场计算，内存按 MiB 或 GiB。Windows 角色 CPU 计时有量化误差，按面板汇总。宿主角色已含写线程，分项时先扣除。固定轨迹与排序回放允许使用该场事后记录，仅用于计算归因。廉价策略如有实际 B/C 样本，全部通过独立重放。两个策略各自有 FULL 收据时，它们的能力和训练目标依旧需要分别报告。
