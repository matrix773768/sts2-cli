# COMBAT-OPTIMAL-2

单卡干预与普通双 Nibbit 的离线精确实验。参见 [中文报告](../../docs/combat-optimal-2/REPORT.md)、[规则](../../docs/combat-optimal-2/RULES.md)、[复核](../../docs/combat-optimal-2/VERIFY.md) 和 [复算入口](../../docs/combat-optimal-2/REPRODUCE.md)。

在仓库根运行下面一条命令可不依赖外置资产重算完整矩阵。使用 Windows、Python 3.10+、orjson 和支持 Rust 2021 的编译工具链。

~~~powershell
python -B -X utf8 experiments/combat-optimal-2/cold2.py --all
~~~

kernel.rs 为公开信息整战求解，reverse.rs 为另一路逐动作下界，reader2.py 复核全策略图。saved2.py 使用本地封存证书进行只读复算。生成工具保留父提交、输出目录和磁盘检查，不用于修改已封存实验。
