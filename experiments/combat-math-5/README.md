# COMBAT-MATH-5

本地研究，铁甲 A10 的 R、RB 与两类受控遭遇。见 [研究报告](../../docs/combat-math-5/REPORT.md)、[设计](../../docs/combat-math-5/DESIGN.md) 和 [复现步骤](../../docs/combat-math-5/REPRODUCE.md)。

- run5 与 open5 负责外置新目录、Windows 作业保护及别名排除。ctx5 复用只读父接口。
- forge5m、price.rs、solo.rs 和 transfer5m 构建候选。timed5m、isolate5m、reuse5m 分别负责主测量、固定片段与复用诊断。
- bounds.rs、bound5m、cross5m、rk5m 提供离线参照，不链接策略。oracle5m 做独立原语枚举。
- pairs5m、fork5m、native5m、units5m 和 cold5m 负责配对、原生见证与冷回放。
- report5m、review5m、resource5m、archive5m、sealed5m 负责制表、复核和单向封存。已封存的 run01 仅供读取。
