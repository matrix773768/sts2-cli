# COMBAT-POR-3

从 [研究报告](../../docs/combat-por-3/REPORT.md) 开始。原始任务书、预登记、数据列和只读入口见 [复算与续跑说明](../../docs/combat-por-3/REPRODUCE.md)。

- `recount.py` 只读轻量表格，依赖 Python 和 NumPy。`seal.py test` 另需能读取原本机外置资产。
- `pobase.py`、`pojob.py` 和 `polab.py` 实现独立命名空间、受控进程与原生接口。`patch3.py` 和 `admission.rs` 在复制的 POR-2 源树插入新准入规则。`spec.py` 保存策略档位、承诺和物理检查。
- `postart.py`、`oldcheck.py`、`p3test.py`、`p3dev.py`、`falsify.py`、`roster.py` 对应前置审查和工程试验。`tier.py` 与 `p3lock.py` 依据开发证据锁定无回看方案。
- `work.py` 负责原生执行和按祖先发布。`review.py` 重读 FULL 及价格凭证。`bind3.py` 从完整轨迹复原抽样、配对和开销。`coverage.py` 只做离线同根对照，`panel.py`、`study.py` 和 `bills.py` 汇总开发与验收指标。
- `restore.py` 和 `cases.py` 在独立进程冷载，另做不参与计时的提案追踪。`finish.py`、`audit3.py` 与 `seal.py` 分别导出、独立核计和封存。

仓库内副本只读。生产作业必须在另一个明确授权的研究目录使用新的运行身份，不能在已封存的 run01 上继续写入。未修改正式配置。
