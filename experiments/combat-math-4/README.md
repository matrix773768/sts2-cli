# COMBAT-MATH-4

本地开发研究，入口见[短报告](../../docs/combat-math-4/REPORT.md)、[算法](../../docs/combat-math-4/DESIGN.md)和[复算步骤](../../docs/combat-math-4/REPRODUCE.md)。先用 `python -B experiments/combat-math-4/recompute4.py` 读取轻表。只读校验使用 sealed4.py。

* run4、ctx4 提供受监护的运行位置和构建。prepare4 与 judge4 分别锁定入口和计算脱机参考。
* compile4 取父版 x2 源码，加上 window.rs 的动作延伸和 local.rs 的单目标计算。local4 提供两遍和单遍接线。trial4 只将公开计数与预算送入 Rust。mode 2 为原始深度，5、6 为 A、B，8、9、10 为 C、B2、C1，11 为统一加深预算对照。
* chance4 是独立有理数实验。lock4 冻结普通根，chain4 独立锁定成对整战，cold4、oracle4、audit4、post4 和 verify4 负责核对及事后分析。tables4 和 resource4 汇总。archive4 单向封存。
* 只使用指定两种牌组和两种遭遇。不得将开发资料接入正式策略。封存后只读，禁止在原目录重跑写入器。
