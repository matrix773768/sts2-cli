# PORTFOLIO-4A 复现与恢复索引

- `data-audit.json` 固定 3-NIGHT 父资产指纹、J-B 续策、U5313 与原生证明。外置 `features.pt` 保存 G/N 公共编码和固定开发组。`rollout-index.json.gz` 保存选用和未选用的同入口轨迹分片，`selected-trajectories.json.gz` 保存已选择的原生键、结算、保留 C 和步骤。
- `learning-plan.json` 保存每个剂量的完整匹配批次和采样状态。`dose-01.json`、`dose-02.json`、`dose-04.json`、`dose-08.json` 指向十三个模型的 CPU 部署权重、训练权重和优化器。训练恢复从最近两臂共同有收据的剂量开始，并核对数据、基权重和采样指纹。
- `initial-parity.json`、`native-initial-parity.json` 保留初始化评分、合法候选与原生动作带对照。`evaluation-plan.json` 固定开发和额外面板。`battle-evaluation.json` 与 `battle-*` 指向各场原生结算、真实动作、核验指纹和换权耗时；失败场和运行中断单列。
- 曾遇到实战或训练中断时，在同一绝对时钟内通过 `python engine/ExplorationLoop/special_portfolio_launch.py <stage>` 恢复。合法阶段为 `special_portfolio_data`、`special_portfolio_fit`、`special_portfolio_eval`。每个阶段都有 Windows Job 收据。已封存目录受启动器保护。
- 外置资产位于同级 `sts2-assets/experiment-logs/rep15-portfolio-4a/first`。`assets.json` 和 `archive.json` 保存当前证据指纹及进程回收。原始战斗数据保留在 3-NIGHT 父归档。
