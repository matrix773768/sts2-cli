# REP-13-SEARCH-0 证据与入口

原始分片、独立条件重放和标准输出位于相邻 `sts2-assets/experiment-logs/rep13-search-0/first`。路径在分片收据中以相邻资产根为基准。研究二进制独立构建于 `sts2-assets/engine-builds/rep13-search-0`。原 12I、12J、FAST-1 和历史机制资产只读。

- `census.json` 关联两份开发面板和逐场覆盖分片。
- `roots.json` 锁定 192 个代表性与 64 个定向根。补充 `reference-design.json` 锁定额外的 64 个 B 类根及其完整 D96 合同。
- `formal-contract.json` 保存先导验收与初始吞吐计划。`parallel-allocation.json` 如存在，以重复的先导根验证多进程方式后冻结正式根清单。
- `root-pairs.json.gz` 关联真实原生录带、完整候选和逐根主批／独立复评差，`partial-index.json` 收录未完整配对的原子分片。
- `archive.json` 绑定本报告、本地索引、源码与 Windows Job 回收证据。

工作路径设置和绝对截止位于 `engine/SearchAudit/search_study.py` 和 `clock.json`。在同一预留时段内恢复时使用同一个计划，沿用已原子落盘的候选和采样分片。每个根的成功结果按原物理身份识别，原失败记录单列。将完成归档视为只读，重复整个实验时在独立目录使用新的绝对截止。研究子命令从仓库根运行：

```powershell
python -X utf8 engine/SearchAudit/launch.py build
python -X utf8 engine/SearchAudit/launch.py search_census --lanes 12
python -X utf8 engine/SearchAudit/reference_design.py
python -X utf8 engine/SearchAudit/launch.py estimate pilot --lanes 12
python -X utf8 engine/SearchAudit/launch.py pilot_check
python -X utf8 engine/SearchAudit/launch.py estimate speed --processes 8
python -X utf8 engine/SearchAudit/parallel_allocation.py
python -X utf8 engine/SearchAudit/full_d96.py
python -X utf8 engine/SearchAudit/launch.py estimate formal --processes 8
python -X utf8 engine/SearchAudit/launch.py estimate full_d96 --processes 8
python -X utf8 engine/SearchAudit/report_search.py
```

各数据命令在 Windows Job 内运行。分析和归档只读取持久分片并验证指纹。统计口径见[结果报告](../../docs/m1-rep-13-search-0-results.md)。
