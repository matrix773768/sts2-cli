# REP-15-PORTFOLIO-0 复现

[总计划](../../docs/m1-rep-15-portfolio-plan.md) · [冻结合同](../../docs/m1-rep-15-portfolio-0-contract.md) · [能力与终局结果](../../docs/m1-rep-15-portfolio-0-results.md) · [遭遇路由](../../docs/m1-rep-15-portfolio-1-preliminary-results.md)

`catalog.json` 指向外置 `portfolio-matrix.json.gz`，键为源世界与完整物理入口前缀摘要。矩阵包括入口资源、策略完整合同、C/终局证据索引和每格状态。各子面板的互补事件、未解入口和救回集合在 `analysis.json` 的 `detail` 中。终局事件及规则源指纹在 `terminal-analysis.json`。外置路径以相邻目录 `sts2-assets` 为根。

用新的 `PORTFOLIO_RUN` 和带时区的实验时钟复现。以系统 Python 分别执行 `portfolio_launch.py portfolio_data`、`portfolio_launch.py portfolio_stats`。小样本原生验证通过 `portfolio_launch.py portfolio_probe` 恢复；矩阵和原生探针均落盘后运行 `portfolio_launch.py portfolio_terminal`。这些程序位于 `engine/ExplorationLoop`，运行工作目录为仓库根。用 `portfolio_plot.py` 重建曲线，并在报告写入后用 `portfolio_archive.py` 核对指纹和 Job 回收。第一版读取使用错误的本地战斗偏移口径，其失败收据随修订后的正式读取保留。
