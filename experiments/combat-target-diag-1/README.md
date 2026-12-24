# TARGET-DIAG-1 复算入口

先看 [中文研究报告](../../docs/combat-target-diag-1/REPORT.md)、[方法](../../docs/combat-target-diag-1/METHOD.md) 和 [复演说明](../../docs/combat-target-diag-1/REPRODUCE.md)。仅用于研究，保留当前正式配置。

在本目录运行 `python -B -X utf8 tgstats.py` 会从轻量配对表重算主指标、配对区间和胜负翻转，断言与封存统计一致。运行 `python -B -X utf8 seal.py test` 会验证本地仓库和外置重资产的索引，需要完整本机依赖。

|入口|工作|
|---|---|
|`postart.py`、`pobase.py`、`pojob.py`|冻结身份、专用目录、主机与 Windows 进程树门禁|
|`tgpatch.py`、`observe.rs`、`measure.rs`|原生实例映射、敌人实际行动和真实损血采集|
|`bindpatch.py`、`restrict.rs`、`pobuild.py`|针对 POR-2 封存树的隔离构建、确定段记忆和目标绑定|
|`historical.py`、`oldcheck.py`、`census.py`、`tgmetrics.py`|物理重放、七例保护、宽窄口径、首处分歧|
|`tgsupply.py`、`tier.py`、`tgtrial.py`|供体排除、锁档与循环交错整战|
|`tgpanel.py`、`tgsuite.py`|公开候选合并、近分保留、分配对照|
|`tgpairs.py`、`tgproof.py`、`tgcase.py`、`tgprice.py`|承诺续战、独立重采样验真、事件分析|
|`third_index.py`、`tgthird.py`、`phase.py`|只读历史第三幕与机制迁移|
|`tgread.py`、`tgstats.py`、`tgverify.py`、`tgbind.py`|独立读回、统计、第二种原始记录复算、验收分歧|
|`catalog.py`、`tgcold.py`、`audit.py`、`seal.py`|开发案例、数据清单冻结、冷读、结账和双遍封存|

封存后禁止写回。生产入口只识别专用隔离目录，归档模块可以读证据。交付中不包含执行文件、未揭晓的私人随机序列或任何训练集副本。
