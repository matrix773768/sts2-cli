# COMBAT-SOLVE-4

[结论与边界](../../docs/combat-solve-4/REPORT.md) · [接入](../../docs/combat-solve-4/ENGINE.md) · [复现](../../docs/combat-solve-4/REPRODUCE.md)

常驻库位于 engine/combat-math-engine。这里的 driver 以路径依赖链接库，保留研究控制器。survey4s 和 scope4s 负责授权入口复算及组合条件，drive4s、jobs4s 和 checks4s 处理先导与受控差分。freeze4s 锁版本后完成真实 U/D 执行，cold4s 另行重放。clean4s、perf4s 和 lineage4s 核查独立构建、成本及来源。tables4s、review4s 和 space4s 生成和复核轻表。

run01 已关闭。使用 sealed4s 校验，使用 replay4s 只读重放。run4s、cleanup.ps1 和 close4s 属单次交易，不得重放。原生输入、物理日志、二进制与监控保留在外置层。
