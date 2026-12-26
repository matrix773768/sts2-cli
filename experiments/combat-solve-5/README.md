# SOLVE-5 实验入口

仅用于授权的第一幕 DEV_ONLY 固定面板。先读[报告](../../docs/combat-solve-5/REPORT.md)、[复现说明](../../docs/combat-solve-5/REPRODUCE.md)和[常驻库维护说明](../../engine/combat-math-engine.md)。run01 封存后只读，勿覆盖或向原目录追加日志。

|入口|作用|
|---|---|
|ctx_s5、guard_s5|父锁、面板双键、流式读入、原子落盘、资源派发及进程树保护|
|open_s5、batch_s5、quote_s5|复算父版和 B0 判定，预选 39 个不同供体，执行服务、整战及逐入口首报价|
|evidence_s5、controls_s5|对隔离域重放 FightMe 和结束回合，检查药水槽、消耗权重、允许组合与必要拒绝|
|build_s5、fixed_s5|离线构建、B0 校验、B1 绑定和冻结。新增双槽只在本进程安装回调|
|cold_s5、replay_s5|独立冷读全轨和未选边，按案例复验原生轨迹|
|cost_s5、tables_s5、review_s5|同工计时、派生轻表、只读复算和逐份核对|
|space_s5、cleanup.ps1、close_s5、sealed_s5|本轮临时清单、一次性核销、封存及独立完整性检查|

B0 和 B1 均按父驱动实参执行，不传供体、参考答案或隐藏随机信息。库、驱动、外置服务以及行为证据按锁分开定位。仅 `sealed_s5.py`、无参数的 `review_s5.py` 和通过资源预检的单例 `replay_s5.py` 用于封存后复核。其余程序包含冻结时点和目录断言，新实验需要独立 run 和新的锁。勿通过关闭 Python 断言跳过校验。
