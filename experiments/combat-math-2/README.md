# COMBAT-MATH-2

本地研究目录。先读[报告](../../docs/combat-math-2/REPORT.md)、[等价条件](../../docs/combat-math-2/DESIGN.md)及[复核步骤](../../docs/combat-math-2/REPRODUCE.md)。原生入口与重资产留在本机，不在正式战斗策略内注册。

- build2.rules 为两臂延迟结算。patch2.tune 把 accelerate.rs 中的 Book、纯段直接计数、分层 DP、无剪枝和断言选项插入经核对的父版 Rust。生成文件和旧试验的实际版本见 run01/build。
- 使用已核对的公开帧时，machine2.Solver('w','wl') 为对照，Solver('fast','big') 为冻结候选。quote 计时至可执行下标。控制器只能向 solve 发送公开字典、公开状态和固定预算，遇停止必须记录，不使用部分值。只可用于已通过资格和时序门槛的状态。保持原生适配和逐步见证验证。使用后关闭进程。
- 面板访问使用 transfer2.inventory、cm2.guarded 与 real1.Bound，先审房型和权限，恢复前再次检查相符的入口和供体。仅供开发。MATH-1、PANEL-ACCESS-1 与旧资产不可写入。
- 虽然复核时调用旧规则，但不以候选策略生成参考答案。read2 和 replay2 为冷读者，forks2 找逐对首分歧，review2 核对分片、资格、名单与表格。外置 P 的详细日志很大，按 replay2.records 逐条读，避免同时展开。
- 封存后使用 sealed2.py 独立只读复核。生成脚本包含固定基点和独占写保护，不应在原目录重跑。manifest.json 只索引本轮重资产。
