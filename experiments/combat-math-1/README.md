# COMBAT-MATH-1

本地研究工具。先读 [结论](../../docs/combat-math-1/REPORT.md)、[调用图与规则](../../docs/combat-math-1/ARCHITECTURE.md)、[复算说明](../../docs/combat-math-1/REPRODUCE.md)。运行已封存。只读检查用 sealed1.py、measure_a.py verify。

## 后续研究调用

- G6 受控域使用 pair.Candidate('q1')。调用 quote((g,h,b,e,d),a,t,2,2000000,True) 询价，观察到新公开状态后才可查下一段，沿用 live5.choose 与 follow 保持父协议。首条新战斗报价置 reset，战后 clear，使用完 close。仅适用于文档列出的四敌七构筑。
- 宽域用 gate1.inspect_opening(frame) 返回资格和缺口。传入原生完整公开帧及已合法恢复的前缀计数。gate1.study(bound, request) 在已有授权绑定上运行，遇到未建模入口直接返回原因。此后置接口隔离涅奥之怒与狂怒共存，不改变原始证据。
- 每次恢复 b2 都必须重新加载 access.load_dev，以实际 entry_key、world_key 调用 require_dev，并检查房型和分组。使用 panel1.groups、real1.Bound 及 bind 维持约束。只允许开发面板所辖的第一幕两种房型。
- builder.compact 和 builder.wide 返回生成源码，可用于在后续独立输出目录内构建。冻结源及其依赖禁止写回。精确 DP 只在 roots1、diag 所列域验证。没有替换正式策略。

原始清单见 manifest.json。独立重演与计量由 review、cert_b、measure_a、measure_b 完成，后续诊断与门槛隔离独立于主测。
