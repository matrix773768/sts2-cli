# COMBAT-SOLVE-8

[中文结论](../../docs/combat-solve-8/REPORT.md) · [适用范围](../../docs/combat-solve-8/DOMAIN.md) · [复现和证据](../../docs/combat-solve-8/REPRODUCE.md)

这是使用公共规则库 `engine/combat-math-engine` 的第一幕数学研究驱动。只使用已授权 DEV_ONLY，禁止用开发供体或其别名做独立确认。冻结研究臂为 end8 / r，模式 212。它不会启动自然跑局，也不接入线上策略。

|入口|职责|
|---|---|
|ctx8、parent8、census8、gates8|身份、父版连续性及公开构筑普查|
|observer8、life8、memory8、wire8、scope8|公开历史、规则绑定、完整动作、揭晓恢复与组合判定|
|driver/src/roll.rs、roll8、match8|终局模拟、同阶段复议、真实行动提交与新观察重规划|
|driver/src/cert.rs、lower.rs、tight.rs|离线严格包络、Bellman 非负下界、可恢复条件策略|
|priceold8、readold8、policy8、policyread8、exchange8|同根价格、整套条件图和反例复核|
|cohort8、pw8、timed8、clocks8|冻结顺序、原基线、同机实战和进程树计时|
|cold8、tally8、stats8、independent8|原生逐步复核、配对统计和第二套账|
|domain8、mix8、breakdown8、examples8|适用面、构筑去重、分层结果和首个分歧|
|primary8、strictopen8、opencheck8|迁移开局的离线求证与未结束模拟诊断|
|admission8、publishcheck8、sealed8|组合撤回、对应版本的只读复算与封存核对|
|retort8、bow8、reopen8、forks8|受控复现、模拟终点与候选复价诊断|

仅在相应的实验目录下写入新材料。历史过程命令、构建和关账器都绑定本次绝对时限、路径及资产指纹。归档后使用只读检查。未来工作需新的独立输出、作业限制与权限复核。仓库的 manifest.json 指向本机外置索引，ZIP 只含轻件。
