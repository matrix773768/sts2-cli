# Codex 交接

## 固定战研究验证入口

[VERIFY-FAST-1 结果](verify-fast-1/REPORT.md) · [使用说明](verify-fast-1/USAGE.md) · [后续任务模板](verify-fast-1/TEMPLATE.md)。POR-3 W-safe@192 固定战按用途选择 DEV、TRAIN 或 FULL。TRAIN 只开放逐条独立重放的实走标签。独立确认保留 FULL。自然跑局未纳入本次资格，正式库和策略不变。

## 研究总账与当前停点

2026-12-23 修订 2。按问题编号查阅 [历史研究总账](research-ledger/2026-12-23-r2/STS2-Research-Ledger-2026-12-23-r2.md) 或 [离线检索页](research-ledger/2026-12-23-r2/STS2-Research-Ledger-2026-12-23-r2.html)。[版本索引](research-ledger/README.md)保留原始交接包、旧版总账和更新记录。

- **B14、P09**　[OUTER-DATA-1](outer-data-1/REPORT.md) 已封存 32,768 个合格训练世界，历史复用 5,032 个，新增 27,736 个。生产和临时调度均已结束。
- **B15**　OUTER-XL-1 手动暂停在 66/140。固定档完成至 8,192。16,384、32,768 与 512 组开发跑局仍未执行，保留原计划与断点。
- **B16**　[OUTER-XL-REF-1](outer-xl-ref-1/REPORT.md) 已封存。原权重与正式选牌在 592 根上完全一致。R1、R2、R3 属于历史菜单开发对照，未做连续接管确认，不计入 XL 进度。

交接记录不触发作业。XL、BV9 保持停靠，独立确认未开放。正式入口沿用下方 P2 配置。后续以用户新指令和本机最新回执为准。

## P2 已正式接管前两幕路线与普通营火

2026-12-19，基于 8017673。用户授权单独确认 P2 后接管。1,024 个独立自然开局中 281 个通过两幕（27.44%），742 个死亡，1 个第二幕战斗触及上限。未决状态须单列。见 [确认报告](outer-route-p2-results.md)、[运行和复核](../experiments/outer-route-p2/README.md)与[正式配置](../configs/rep-outer-official.json)。

默认入口为 `python engine/OuterBuild/official20.py SEED`。保留配置引用的权重、`engine-builds/official-outer-p2-v1`、原生桥、上轮规划表与标签及本轮确认证据。战斗核、选牌与升级对象沿用既有配置。后续抽样须纳入[本批排除表](../experiments/outer-route-p2/results/exclude.csv)。OUTER-LEARN-1 保持停止。

## OUTER-REPLAY-14 已封存

2026-12-17，基于 4c3b7fd。见 [14 报告](outer-replay-14-results.md) 和 [只读复核](../experiments/outer-replay-14/README.md)。L 档 24 条 BV64 轨迹全部完成，原有 95,968 条标签、原半量与两套宽密采样，未新增战斗。216 个检查点的 432 份原权重及 EMA 读数已独立冷载，全量私有清单复核通过。

117 个旧世界上，衰减加 EMA 的 D 相对固定学习率 A 末步降低去噪 MSE 13.50 HP² [9.39, 18.10]。其中共同项 13.26。以 A 开发早停作参照仅余 4.71。23 个三菜单世界 D 的全枚举比 A 平均省 0.23 HP [−0.17, 0.60]。两套宽密组选路方向相反。仅为历史面板候选，未确认自然收益。值得在新世界单独复验冻结 D 和 A 开发早停，保留 A 末步锚点。

本机同级资产库 `experiment-logs/outer-replay-14/main` 关闭 SHA-256 为 `20a70d2cba0f8b660a78034c5325ba91a3fb5f83eb29af6a6814cd1ad57cd734`。正式及局内策略冻结。未清理、晋级、推送或启动下一轮。

## OUTER-REPLAY-13B 已封存

2026-12-17，基于 54f9bbe。见 [13B 报告](outer-replay-13b-results.md) 和 [复核入口](../experiments/outer-replay-13b/README.md)。用户在确认前允许至多追加 45 分钟，仅用于跑完两组预登记验证。L 档四档三初始化，每次 4,499 步。正式策略、局内策略均冻结。

117 个新世界的校正 RMSE 为 8.07、6.98、6.55、6.84 HP。47,984 到 95,968 的主差为 −3.85 HP²，95% 区间 [−9.99, 2.36]。23 个另置世界的 64 路全枚举多省 0.36 HP [−0.32, 1.07]。当前预算未确认额外收益。需区分新增世界与同世界更多菜单，重点留意二幕精英共同偏移和 Boss 全死根。未开展自然接管。

私有资产位于同级资产库的 `experiment-logs/outer-replay-13b/main`。已完成逐文件深验。保留磁盘保护暂停与恢复证据，不重启旧任务。未清理历史、未推送、未晋级、未启动后续轮次。

## OUTER-REPLAY-13A 已封存，未启动 13B

[任务书](outer-replay-13a-contract.md) · [完整诊断与案例](outer-replay-13a-results.md) · [复核命令与表索引](../experiments/outer-replay-13a/README.md)

- 基点 `d5fc47ad203738fa66c356e9119cd47923a5e0e0`。零新战斗、零训练。RP12 单菜单 163 世界复现，V7 → Mix-Card 期望战损 RMSE 为 8.62 → 7.35 HP。
- RP12 三菜单 16 世界，去均值 MSE 22.71 → 13.46 HP²，排序 60.14% → 63.45%。同规则全枚举省 1.23 [0.04, 2.68] HP，其中第一幕 +2.75，第二幕 +0.05。固定 Mix-Card 全枚举相对逐步贪心 +0.26 [−0.03, 0.64]。分敌选择、标准化满血条件。未证明自然跑局迁移。
- 面板均已用于事后分析，只作后续开发资料。RP10/11 回看单列。封存收据 `55fc630627d95d68aea2381d7b80807234f75a6f267ce562b7e48f27013e9642`。保留 100 GB 底线，正式策略不变。13B 尚待另行决定。

## STORAGE-1A 与 OUTER-REPLAY-12 v3 已封存，单菜单主检验通过

[联合任务书](outer-replay-12-contract-v3.md) · [清理结果](storage-1a-results.md) · [实验架构](outer-replay-12-architecture.md) · [完整结果](outer-replay-12-results.md) · [只读复核](../experiments/outer-replay-12/README.md)

- 起点 `4af78131ea818f15a4a6d87201b07133112e4d85`。方案 A 共 37 个批次，按九份锁定清单实删 1,730 项，分配量 25.129 GB、项目净释放 24.956 GB。保留 918 项，含整个 S6。F1/F2 与保护项未处置。缺失的 644 份旧输出和 1,086 份中间状态不能精确恢复。旧 CAPACITY 全量校验预期缺件，使用独立精简核验。事务目录 `../storage-1a` 的关闭摘要 `72ed7febf4def64f8c2469caba8ceef39b83006bd42179e917798ee4af51b625`。不重复处置。
- L 档，1,742 个训练世界，两池各 11,996 题。预锁 192 个新世界，163 个有效、288 题。Mix-Card 对 V7 省 0.262 HP [0.129, 0.411]，两折 +0.295 / +0.230。收益主要在第一幕早段精英。主候选对纯自然 −0.041、对纯绝对损失 −0.004、对四键 +0.025，三项区间均跨零。16 个独立三菜单世界同向。不能换算为 NoSL 跑局胜率。建议先检验第二幕及晚段的监督可分辨性，保留自然微调对照。
- 186,428 场完整条件战斗含工程。两组 Entomancer 原生盘面分歧隔离。45 个受管作业 35.914 核时，工作器归零。联合最低 115.703 GB，封印时 129.250 GB，未放宽磁盘底线。独立复算、权重冷载、替换输入和 72,261 个文件深验通过。`../sts2-assets/experiment-logs/outer-replay-12/night-v3` 关闭摘要 `57d19c65a8782b5ea6fd7bab11d07b73f765a8a78e518bd92e81ee8b7bff424f`。保持策略和既有资产冻结，不重开、不晋级，用户手动推送。

## OUTER-REPLAY-11 已封存，M8 对 X8 主检验未通过

[任务书原文](outer-replay-11-contract.md) · [架构](outer-replay-11-architecture.md) · [结果](outer-replay-11-results.md) · [数据与只读复核](../experiments/outer-replay-11/README.md)

- 基点 `d13e83484f6a07e6cd6e05fee5d7ae8f9bea3b80`。36 个新世界，第一幕 23、第二幕 13。各一组三个已知菜单，一精英一 Boss，正常生命双折各 8 键。M8 对实测 X8 省 0.485 HP [−0.154, 1.102]，两个方向都正，第一项区间跨零，后续均为描述性。M8 对历史省 2.532，两敌共选省 2.492。分选精英省 4.896、Boss 省 0.168，15/36 道 Boss 题全路径双折全死。128 场下 L8 和 R8 对 M2 分别省 0.282 和 0.351。不能换算自然胜率。
- 牌数对局部残差的负关联在控制楼层后不确定，五例反转只同向复现一例。V7-M 比实测 M8 多损 1.923 HP。事后拆分的加法差中，双方都拿牌却拿了不同牌贡献 1.996 HP，跳过分歧贡献 0.014。RP10 旧世界配对仅微调读出层，AbsQ-M 对 Abs-M 为 +0.090 [−0.008, 0.278]。1,728 个 q 标签已归档，可在下一轮作为历史开发集。建议优先复验同菜单牌间排序，另划未见世界，未知未来只作合法条件采样。
- 78,336 场 FULL 含 2,048 工程和 2,560 真实前缀，技术未决 0。受管 9.615 核时，最低 114.864 GB，关闭余量 115.263 GB，工作器归零。5,399 份本机文件重哈希通过。`../sts2-assets/experiment-logs/outer-replay-11/main` 关闭，收据 SHA-256 `3278292486e8885dbc7b7b4801e380ac7bcac92a0044fef65c205e21cd90ce29`。沿用 100 GB 硬底线与 110 GB 提前停产，保留在途及收尾余量。历史资产、正式策略、旧权重只读，不重开、不清理、不晋级，用户手动推送。

## OUTER-REPLAY-10 已封存，建议在新世界复验按搭配均值选牌

[合同](outer-replay-10-contract.md) · [架构](outer-replay-10-architecture.md) · [结果](outer-replay-10-results.md) · [数据与只读复核](../experiments/outer-replay-10/README.md)

- 基点 `3ba1d925984639c62e0588412b5a48faede33b61`。24 个新世界各一组三菜单、各一精英一 Boss，正常生命双折各 8 键，全 84 节点实测。冻结 RP9 三种子。M999-N 三步比一步多损 0.105 HP [−0.383, +0.117]，比原动作多损 0.183。实测穷举 X 比实测贪心 G 省 1.682 [0.853, 2.508]，比原动作省 0.859 [−0.066, +1.910]。三组未来奖励已知，不能外推自然通关率。
- 主读出后另看 M。每个动作平均其余两组 16 种搭配的战损，三个菜单各取最低再组合。K=8 时交叉验收对原选牌省 1.719 HP [0.578, 2.822]，对 X 省 0.859 [0.066, 1.639]。建议**新世界事前冻结** M / X / G / 原动作并检验，分精英、Boss。先确认平均化的效果，再考虑低剂量与学习。没有新训练。四步仅两个新窗口，五步为历史工程。
- 共 69,472 场有效 FULL，含工程与扩展，技术未决 0。受管 8.326 核时，最低剩余 118.657 GB，工作器归零，4,965 份文件重哈希通过。`../sts2-assets/experiment-logs/outer-replay-10/main` 关闭，收据 SHA-256 `59b2babd599436a75419a9c2b41891e4b88540c812312077832b4c6eba835f5f`。已读来源全部转历史。保留 100 GB 硬底线、110 GB 提前停产。旧模型和资产不变，不重开、不清理、不晋级，推送由用户执行。

## OUTER-REPLAY-9 已封存，下一步建议检验同预算下增加独立键能否改善构筑学习

[合同](outer-replay-9-contract.md) · [架构](outer-replay-9-architecture.md) · [结果](outer-replay-9-results.md) · [数据与只读复核](../experiments/outer-replay-9/README.md)

- 基点 `f5e8286c4a58e08417283f1ec03111228cccf25f`。原 RP8 的 14,932 对 N/H 按四动作成组，六臂与资源基线各重训三种子。48 个未见来源、82 个菜单、164 道逐敌题。M999-P 对 V7 首批省 0.025 HP [−0.296, +0.343]，换键多损 0.116。对原动作两批均多损。主假设未通过。无自然跑局部署结论。
- M999-N 对 M999 两批分别省 0.244、0.284 HP，三种子都同向，单批区间跨零。配对项再多损 0.066、0.168 HP。直接 H8 两敌极差归一化对原动作多损 0.383 HP。首批全死 43 题全为 Boss，换键 41 题仍全死，H 排序不能替代正常验收。后续优先比较多根单键与少根多键，保留正常目标。
- 新增 20,960 场有效 FULL。`1758263047-2-one` 首批 H 的 Entomancer 盘面断言未决，隔离整组，不回填。受管 3.425 核时，最低可用 121.98 GB，工作器归零，1,568 文件重哈希通过。`../sts2-assets/experiment-logs/outer-replay-9/main` 已关闭，收据 SHA-256 `cee4212e229f55eeae38abaa68cbf46fe715969fdc6fa071c9cd7ce2352007e0`。留出全部已读。保留 100 GB 硬底线与历史资产，不重启、不清理、不晋级，推送由用户执行。

## OUTER-REPLAY-8 已封存，下一步建议保留正常满血主目标，单测 Boss 辅助排序

[合同](outer-replay-8-contract.md) · [架构](outer-replay-8-architecture.md) · [结果](outer-replay-8-results.md) · [数据与只读复核](../experiments/outer-replay-8/README.md)

- 基点 `617938643e524803b1baa61d7432a026adf35765`。原全死 Boss 36 组中有 15 组两批唯一首选相同，换键交叉选优比四项均值少损 41.74 HP（H999）。共 227 个世界、5,962 个公开构筑输入，拟合 14,932 个 H 和等量旧 N。新增有效条件单战 50,420 场。
- 47 个未见世界，主确认 171 个完整菜单与敌人组合。正常满血下 V999 相对同量 V7 多损 0.748 HP [0.318, 1.212]，换键仍多损 0.629。相对原选牌首批多损 0.547，复测持平。V999-T 没有稳定迁移收益，方差分档失准。直接用每项 8 个 H 键选牌，两批 N 平均比原选牌省 0.790 HP，对同剂量 N 仅 +0.164 [−0.314, +0.596]。Boss 子组值得另开世界。这里没有自然跑局增益结论。留出全部已读，原策略冻结。
- 2085208713 第二幕 Entomancer 和 1825459728 第二幕 The Insatiable 共三组原生状态断言未决。`../sts2-assets/experiment-logs/outer-replay-8/main` 已关闭。49 个 Job 合计 10.03 核时，最低可用 123.76 GB，封存 124.06 GB。工作器归零，9,612 个文件重哈希通过。关闭收据 SHA-256 `c22cd94ffe6cd5e541593ca5f94f9574010c534784599a8714f63c02ca0ded10`。100 GB 硬底线，历史资产只读，不清理、不重启、不晋级，推送由用户执行。

## OUTER-REPLAY-7 已封存，下一步优先检验原策略分歧和资源继承

[长期研究设计原文](outer-replay-7-design.md) · [结果](outer-replay-7-results.md) · [实现](outer-replay-7-architecture.md) · [实验合同](outer-replay-7-contract.md) · [只读复核与数据重用](../experiments/outer-replay-7/README.md)

- 基点 `90df155f16a8a55882d5cdaa4f606f25054d08f3`。三幕 24 个精英与 Boss 入口，53,200 场新增单战另计连战。四臂 BV64 使用 227 个训练、30 个开发世界。40 个新世界满血单卡选择，主模型相对资源基线节省 1.21 HP [0.52, 2.00]，死亡差 −1.07 个百分点 [−3.70, 0.91]。收益集中于精英。相对原轨迹实际选择仅 +0.03 HP，未确认两步后代或深搜收益，未验证自然部署。原策略冻结。
- #92 与四个参照共用一个世界，Queen 首胜 64/160，真实末战 0/64，只补玩家 16/64，只恢复 Wuppy 2/64，两者都恢复 30/64。资源干预属于机制诊断。下一轮另开世界，跟踪跳过、原策略分歧、低血校准和真实资源。世界 2131379440 第二幕 Entomancer 一组原生断言未决。
- `../sts2-assets/experiment-logs/outer-replay-7/main` 已关闭，61 个 Job 用 9.42 核时，工作器归零。最低余量 128.17 GB，封存 128.44 GB。关闭收据 SHA-256 `e6ec47bd3495f96ec3b81c92af2fcf0139f7078ec566766e5ec9b7095af530a7`。留出已读出。保留 100 GB 底线，历史资产只读，不清理、不重启、不晋级，推送由用户执行。

## OUTER-REPLAY-6 已封存，保留固定菜单环境与配对训练数据

[结果与建议](outer-replay-6-results.md) · [架构](outer-replay-6-architecture.md) · [合同](outer-replay-6-contract.md) · [离线使用与复拟合](../experiments/outer-replay-6/README.md)

- 基点 `3bdcde51960e7e8341d83202a3f66b41df3d440b`。第三幕四菜单学习器 Q 用 12 个训练世界、48 菜单、288 对动作拟合，24 对有非零击破差。8 个留出世界每敌 16 键，三敌独立单战 Q 21/384，V 20/384，规则 21/384。Q 的 19 胜来自 2067541212。三搜索器确认各 21 胜，模型没有节约核时。4 个真实前缀三组都死于首战。无公平 NoSL 胜率或晋级结论。
- 五例 48 键中 93/240 进入末战，全部空药栏且未连胜。#92 满血 Test Subject 31/48，真实连战抵达后 0/27。父代保护未见净收益。下一步优先增加可区分选牌的训练来源，分开测标准化能力和真实资源继承。留出已读，后续改动另取世界。
- `../sts2-assets/experiment-logs/outer-replay-6/main` 已关闭，独立 FULL 和指纹通过，工作器归零。44 个 Job 用 6.74 核时，最低可用 130.24 GB，封存 132.19 GB。保留 100 GB 底线。旧目录只读，不重启、不清理、不晋级。复拟合用 `python -B experiments/outer-replay-6/refit6.py`。推送由用户执行。

## OUTER-REPLAY-5 已封存，保留 H，先研究如何避免淘汰强路线

[结果与建议](outer-replay-5-results.md) · [架构](outer-replay-5-architecture.md) · [合同](outer-replay-5-contract.md) · [只读复核](../experiments/outer-replay-5/README.md) · [存储盘点](outer-replay-5-storage.md)

- 基点 `53ad1f277be9f3bb9d84a9e120ccf79d49c107b3`。正式策略、O96-SF8 和原生 FULL 保持冻结。24 个旧世界 H / 联合首胜 162 / 122，连胜 1 / 2，每臂 1,152 条，z12 为 0.03554 / 0.02870。联合未过接入门槛。12 个全新世界仅 H 搜索，10 个有入口。建档后 H / 资源 / 联合独立确认分别连胜 2 / 1 / 0，每法 480 条，均无稳健交付。未进行在线 H/M 测试。
- 2067541212 #246 在联合评分排第 28/80，H 用历史发现第一席保留它，首胜 35/48，连胜 2/48。成长 node-38 中，四键淘汰的直接续跑复验首胜 24/48，选中后代仅 7/48。下一步优先保留旧父代与直接续跑对照，单列提名遗漏和短筛选误伤。P/Q 保持影子运行。RP4 报告中的末战入场 HP 已在 RP5 单列勘误。
- 本机 `../sts2-assets/experiment-logs/outer-replay-5/night` 保持只读，旧任务勿重启。实付 48.83 核时，计算期最低可用 131.45 GB，封存时 130.67 GB。存量 301.376 GB，无需外迁的候选 18.329 GB，归档验证后累计 129.695 GB。未清理、未迁移、未压缩历史资产，未推送。后续清理须另行授权。

## OUTER-REPLAY-4 已封存，保留 H 和完整连战门槛

[主结果](outer-replay-4-results.md) · [架构](outer-replay-4-architecture.md) · [合同](outer-replay-4-contract.md) · [只读复核](../experiments/outer-replay-4/README.md) · [长期设计](outer-replay-design-notes.md)

- RP3 基点 `ac00d0cb3bbfe9b22493f7ea555673fad2098944`。8 个新世界 H/M 每臂 1,680 核秒。M 以冻结 V 有限改选 225 次，首战入口从 1,361 增至 1,498，确认首战 H/M 分别 113/336 和 105/336，完整连胜均为 0/336，稳健交付均为 0/8。保留 H。独立原生核验、冷复演和封存复核完成，监督最低可用 142.90 GB，封存时 143.43 GB。
- 旧档案的原筛选、资源网络和完整网络均 0/528。旧发现标签只有 14/1,496 次过首战，无完整连胜。V 主要学首战血条进度，P 和 Q 只做留世界影子评分。暂不授予淘汰权。
- 已知世界 1813772708 从 #73 商店重新生长，买药 X #35、买牌 Y #16 分别筛选 8/16 和 2/16，确认 10/48 和 8/48。两者都达标。Y #16 的第一组刷新 0/24。注意复活可用性、精英与恢复组合。下一步优先在更多独立世界收集能传到第二战的配对后代数据。
- 本轮 `../sts2-assets/experiment-logs/outer-replay-4/main` 只读。旧任务勿重启。附属端到端对照只有资格折。保持正式策略和原生后端冻结。100 GB 为本轮临时底线，后续另核。未清理或推送。

## OUTER-REPLAY-3 已封存，历史失败后代首次达到稳健门槛

[结果与谱系](outer-replay-3-results.md) · [架构](outer-replay-3-architecture.md) · [合同](outer-replay-3-contract.md) · [复算](../experiments/outer-replay-3/README.md) · [长期设计](outer-replay-design-notes.md)

- 基点 `92d066acbd0e1def0192e6b4102f73983ee965b4`。沿用 O96-SF8 原生 FULL，正式策略冻结。H/R 都支持早期回退、退步保留、动态构筑分组和首胜后继续。R 付费测量会实际改变父代，原局结果与条件连战严格分域。
- 12 个空档案新世界，H/R 各 1,680 核秒，真实求解 0/12 对 0/12。两者均有 11 个世界抵达首战，末战原局入口 241 对 5。统一盲选的 48 键确认首战 54/528 对 15/528，连胜 0 对 1，均无稳健代表。R 的 1,496 条预算内发现测量只有 14 次首战胜、完整零胜，却改选父代 1,099 次。新世界证据支持继续以 H 为基线，先研究换键后再改选。
- 历史失败起点 1813772708 的 H #113 原局败，筛选 5/16，独立确认 14/48。96 个事后共同条件复测 #73 → #88 → #113 的连胜为 1 → 23 → 21。从退步后代回退第 33 层商店，随后两场精英带来 Pocketwatch、Cloak Clasp 等多处变化。不要把收益归给少拿一张 Anger。见[实际路径](../experiments/outer-replay-3/results/learning/shop-branch.json)和[同条件对照](../experiments/outer-replay-3/results/learning/failed-child.json.gz)。固定世界复盘结果不能外推公平 NoSL。
- 已封存 `../sts2-assets/experiment-logs/outer-replay-3/main`，全部工作器回收，勿重启。新增约 6.85 GB，封存余 150.63 GB。100 GB 是本轮临时底线，后续任务重新核实。未清理历史资产，未晋级或推送。

## OUTER-REPLAY-2 已封存，首次在等预算新世界找到完整胜路

[结果与逐世界表](outer-replay-2-results.md) · [架构](outer-replay-2-architecture.md) · [合同](outer-replay-2-contract.md) · [复算](../experiments/outer-replay-2/README.md) · [长期设计](outer-replay-design-notes.md)

- 基点 `0e08b2b75e3da244fdb6ef9b039480c796e2672c`。原 O96 未改，独立研究版 O96-SF8 合法解决两处长期停滞。38 对其余回归一致。新面板均用 SF8，旧胜路仍用 O96。无自动晋级。
- 新 12 世界每臂每世界上限 1,440 核秒。A 自然 0/12，C 简单档案 0/12，H 多父代 1/12。H 的 1926197246 第 404 号尝试经原生 FULL 与开局冷复演。H 末战覆盖 5/12 对 C 3/12。115 次中 83 次集中在一个世界。两臂均有水晶球菜单未决，不能宣布算法普胜。
- 全部 118 条末战轨迹换洗牌 0/472。从首战前各换 8 条运行流，只再过首战 16/944，完整胜 0。各世界再取一条高 HP 失败者，22/384 过首战，完整胜 0。后续重点是首战多种结局和资源继承。实战入口 HP 用 `mark.hp`，参考 [HP 两列](../experiments/outer-replay-2/results/chains/combat-hp.csv)。
- 旧世界 1813446130 从原失败父代追加两条真实胜路。24 条末战路线中，确认时 14 条完整赢过，其中 13 条原局失败、8 条初筛洗牌 0/4。没有达到事前稳健标准的构筑。保留退步谱系，避免早期零胜硬淘汰。新读出相邻方向 36/47，同阶段排序 12/27，未部署。
- 受监管作业全部回收，关闭目录 `../sts2-assets/experiment-logs/outer-replay-2/main`，不得重启。封存时剩余 157.86 GB。30 GB 新增和 130 GB 底线是本轮授权。下一轮重新核实资源。

## OUTER-REPLAY-1 已封存，四条事后发现的完整胜路

[结果与逐种子对照](outer-replay-1-results.md) · [架构](outer-replay-1-architecture.md) · [合同](outer-replay-1-contract.md) · [复算](../experiments/outer-replay-1/README.md) · [逐段成长](../experiments/outer-replay-1/results/diagnostics/segments.csv) · [长期设计](outer-replay-design-notes.md)

以 `385ea67` 为起点。冻结战斗身份。1692417282、1813772708、1729382901、1813446130 的完整三幕 Victory 均从原始开局独立重算通过。后两条来自允许失败后代继续变异的多代搜索。四条都是已观察失败后追踪出来的，实际首战后资源下重抽末战合计 0/32。预分配 12 个新世界没有预算内完整通关。840 核秒时 C 和 G 各 10 个世界到终幕首战，分别 5 和 3 个击破。保留简单档案基线。当前结果没有证明学习提高了公开 NoSL 或新世界求解能力。

后续优先探索更广泛的失败父代和多种成长机制。双 Uppercut、复活保留、能力循环、牌表不变而资源剧变均有案例。两批阶段对照覆盖 11 个种子，另外有一条 8 键实测的商店胜路。建议区分首战能力、胜后资源和继承后的末战能力。两次 2,500 步截断已有分数压过满血终局的原生反例，尚未改动战斗评分。挖掘菜单、第三幕 C 计划、Decimillipede 及牌表投影未决仍隔离。

`outer-replay-1/first` 已关闭。57 个受监护作业回收后无存活进程，封存时余 164.75 GB，低于 180 GB 预警，高于 150 GB 停止线。未删除资产，未晋级或推送。原预算已结束，历史任务不重启。

## OUTER-REPLAY-0 已完成，固定世界尚无完整胜路

[先导结果](outer-replay-0-results.md) · [真实实现与验收](outer-replay-0-architecture.md) · [合同](outer-replay-0-contract.md) · [执行补充](outer-replay-0-execution.md) · [研究代码与复算](../experiments/outer-replay-0/README.md) · [长期设计](outer-replay-design-notes.md)

从 `a0ef953` 的正式配置起步，隔离研究入口已跨三幕、可回退、多步改选，并能独立复演。16 个开发世界中，首次参考无一通过第二幕。144 核秒时简单档案 C 有 14 个通过第二幕，实测战力引导 D 为 10 个。480 核秒时 D 和一步预览 E 均有 15 个通过第二幕，分别有 2、3 个击败第三位 Boss。四组没有完整胜路。8 个陌生世界、每世界上限 384 核秒，父版本 D 和学习版 L 均有 8 个通过第二幕、均无完整首胜，L 有一个世界被原生步数上限提前截断。固定世界可反复复盘，不能解释为公平 NoSL 胜率。

优先检查终幕第一战和连战构筑。开发实结的 674 次终幕第一战只击破 26 次，最后一战 0/26。临战构筑共同随机键下补满血只多赢 2/72 个受影响条件，来自同一世界。另 8 个高血量真实失败入口增加局内预算均未救回。建议先验证终幕专门测量能否在同一父节点下分辨不同成长方向，再用简单覆盖对照和全新世界检验效果。保留本轮未决和胜利正例缺口。

正式策略、模型和历史封存不变。本轮 `pilot01` 封存，不能重启。100 GB 停止线是本轮临时授权。OUTER-SEARCH 继续暂停，不自动晋级或推送。

## OUTER-SEARCH-1 已结题

正式策略与后端未变。仅在研究入口按公开选牌菜单搜索并学习可执行续策。两批各 8,192 个新自然开局中，相同持续规则分别净增 45、59 胜。合并 16,376 对共同实结开局，Legacy 1,820 胜，持续规则 1,924 胜，差 +0.635 个百分点，95% 区间 [+0.269, +1.008]。第一批封存后训练的四方案选择器在第二批比持续规则少 29 胜。另 1,792 对独立开局上，配对拟合打分没有胜过改选率相近的简化版。收益能归于完整规则，额外学习项的独立贡献尚不清楚。没有认证在线整幕条件搜索。

两批合计 104 个净增胜中，59 个来自首次分歧在第一幕 Boss 后选牌的开局。具体位置是事后发现，建议下一轮在新开局明确检验只接管这一处的作用。不要复用本批开局做新确认。外置 night01 目录已封存，100 GB 是本轮临时空间停止线，未清理历史资产。[合同](outer-search-1-contract.md) · [架构](outer-search-1-architecture.md) · [结果](outer-search-1-results.md) · [证据与复算](../experiments/outer-search-1/README.md)

## OUTER-SEARCH-0 已结题

局外研究转向高样本效率的搜索驱动学习。后续相关合同请引用[长期研究设计备忘](outer-search-design-notes.md)，重新声明使用的假设和验收边界。正式策略及后端未变。

第二幕最后普通营火已完成 210 个祖先、56,352 场独立 FULL 的新流标准化 Boss 对照。123 根独立确认中，K64 二选一的条件击破率从 25.927% 到 25.896%，差 −0.032 个百分点，95% 区间 [−0.127, +0.064]。两折候选差相关 0.952，只有一根两折均支持改选。全菜单小面板仅含 12 个受伤祖先。所有提取菜单的药水栏为空，真实移动还可能触发 Pantograph。未认证完整在线条件世界，未启动新自然开局或蒸馏。今后不能复用已读出的祖先做新确认。若另立研究，可优先验证满血或接近满血时不同具体升级的独立价值。[合同](outer-search-0-contract.md) · [入口](outer-search-0-architecture.md) · [结果](outer-search-0-results.md) · [证据与复算](../experiments/outer-search-0/README.md)

## OUTER-RL-3 已结题

正式策略未变。三份模型采用 0.10 先验部署，在相同 2,048 个新开局上分别通过 241、229、234 局，原策略 239 局。开发集优势未能复现。路线专项只完成 659 局，第二幕专项和最终候选确认未启动。用户已要求结束，保留停止标志。新实验请区分训练先验、部署先验和同分处理，避免复用已看过的确认种子。[结题报告](outer-rl-3-resume-results.md) · [研究资产与复核](../experiments/outer-rl-3-resume/README.md)

## research/m1-rep-9d2a 的正式战斗策略

REP-20-OUTER-0 将 v0.113.0 Ironclad A10 NoSL 的正式战斗身份更新为 B2-NBC。普通房沿用 J-B-2048/O96 并启用 B/C 类 P-A/K2。精英与 Boss 使用 B40@98,304/O96 和 B 类 P-A/K2。未知房使用 J-B-2048/O96。Actor 保持 U5313，局外保持 B-XL@32000 与 REP-5。历史终局保障另有独立身份。 [正式配置](../configs/rep-battle-official.json) · [局外研究与复现](m1-rep-20-outer-0-results.md)

REP-20 的长期构筑评价设计、机制语义及后续研究边界见设计备忘。OUTER-1 的当前实现和差异记录见架构说明。 [设计备忘](m1-rep-20-outer-design-notes.md) · [BV64 架构](m1-rep-20-outer-1-architecture.md)

OUTER-2 扩展到合法局外探索、自然战斗资产、失败构筑满血 Boss 测试及 OV64 多时间尺度预测。候选能力以冻结续策下的一次动作诊断为证据范围。正式局内及局外路线继续沿用上面的配置。 [OUTER-2 报告](m1-rep-20-outer-2-results.md) · [架构](m1-rep-20-outer-2-architecture.md) · [研究索引及可复用资产](../experiments/m1-rep-20-outer-2/README.md)

OUTER-3 在隔离的 BV64 固定库存中复用 OUTER-1 合法训练、OUTER-2 自然战斗与满血 Boss 测试，并新增广覆盖原生查询。相同主体和原两个任务用于 DATA 与 PROGRESS 的比较，后者增加连续 Boss 进度。冻结的 OUTER-1 Best 和正式策略继续保留独立身份。 [OUTER-3 报告](m1-rep-20-outer-3-results.md) · [架构](m1-rep-20-outer-3-architecture.md) · [外置资产与验证索引](../experiments/m1-rep-20-outer-3/README.md)

OUTER-4 完成首次 OV64 局外接管、BV64-PROGRESS 历史重标注与 Direct/Growth 匹配训练。1,024 对新独立世界中，正式策略通过 799 局，OV1/Direct/Growth 的路线接管分别通过 862/853/863 局。两套新版均按开发主损失选中 2,048 步，确认采用胜率读出。Growth 与 Direct 的配对区间跨零。正式策略继续冻结。 [先导简报](m1-rep-20-outer-4-pilot.md) · [最终报告](m1-rep-20-outer-4-results.md) · [研究与外置资产](../experiments/m1-rep-20-outer-4/README.md)

REP-21-PERF-0 冻结 BATTLE、RUN、BUILD、RELABEL、LEARN 五个回归面板。BATTLE 调查确认 O96 原生分支生成是当前最大的具名实跑开销，BUILD 的独立复验约占服务工时一半。后续用相同名单和证明合同对比，先区分执行窗口、老证据预读和 Windows Job 总工时。 [性能结果](m1-rep-21-perf-0-results.md) · [优先验证方向](m1-rep-21-performance-roadmap.md) · [统一入口与收据](../experiments/m1-rep-21-perf-0/README.md)

REP-21-PERF-1 已验收 BUILD 独立证明入口缓存和 RELABEL 版本化公开库存。512 条固定 BUILD 的完整证明服务减少 24.4%，6 工作者吞吐增加 8.3%。六个公开库存分片在更换封存 BV64 权重后重算全部预测及标签，耗时从 60.71 降至 5.57 秒。O96 排他剖析中 Actor 前向和编码合计 53.5%。其根内精确前向缓存为可选研究路径，在 128 局吞吐对照中提高 1.2–1.6%。保留正式 B2-NBC、NoSL 和原局外身份。第一幕专项性能研究至此关闭。 [结果及复用条件](m1-rep-21-perf-1-results.md) · [可执行入口与归档](../experiments/m1-rep-21-perf-1/README.md)

REP-22-ACT2-0 建立自然前两幕 FULL 跑局。1,024 个共同开局三臂均完成独立核验，Legacy、OV1、Growth 两幕通过率为 11.43%、10.64%、10.94%，配对差区间均跨零。第二幕延续 B2-NBC，并为 Crystal Sphere 使用原生固定盲挖兼容身份。旧 B40 对第二幕 Boss 平均高估终局 HP 14.02 点，旧 BV64 的第二幕 Query 入口仍不兼容。第一幕 TRACE 10% 在隔离对照中有吞吐收益，SAMPLE 仍属研究状态。正式策略与正式数据验证入口继续按冻结配置运行。 [研究结果](m1-rep-22-act2-0-results.md) · [验证制度](m1-rep-22-verification-policy.md) · [复现与资产](../experiments/m1-rep-22-act2-0/README.md)

REP-22-ACT2-1 复用 14,252 场第二幕自然战斗并训练 A2-H40-N。Hard 历史开发 RMSE 从 18.08 降到 11.53 HP，64 个独立同根的 Boss 候选差误差也下降。256 对自然困难战斗中 Boss 赢 36 → 29，512 对两幕确认赢 61 → 52，配对区间均跨零。正式战斗身份为 B2-NBC。Hive 已有 21 个遭遇的原生目录，以及 36 条 FULL Query 和三个 Boss 的连续进度见证。后续优先诊断 B 准入边界的同根反事实。 [研究结果](m1-rep-22-act2-1-results.md) · [复现与归档](../experiments/m1-rep-22-act2-1/README.md)

REP-22-ACT2-REVIEW 准备了 12 局分层抽样的 Legacy-A2 FULL 人工材料，包含开局到终止的构筑、171 个原生卡奖、263 个终战动作及 289 条已证实的确定性候选展示。先用 case-01 的卡奖与 Boss 开局作独立判断，每个原生步可以由封存动作带恢复公开题面。正式策略身份为 B2-NBC。 [复盘入口](../experiments/m1-rep-22-act2-review/README.md) · [首例全文](../experiments/m1-rep-22-act2-review/case-01-complete.md)

REP-23-RANK-0 从 1,022 个完整原生卡奖菜单训练共享结构的 Absolute、Rank、Delta。63 个独立菜单上，三臂相对 B-XL 的综合减损分别为 +0.27、+0.22、+0.15 HP，区间均跨零。用户在收到开发结果、尚未收到正式独立确认结果时修订自然准入，使用开发已封存的 Delta Best@512 跑完 512 对新 FULL 开局。两幕通过 60 → 49，第一幕通过 389 → 362。Delta 的普通和精英累计战损下降。第一幕 Boss 抵达后的击破率从 81.55% 降至 74.64%。正式入口继续使用 B-XL、REP-5 与 B2-NBC。 [结果](m1-rep-23-rank-0-results.md) · [复现及归档](../experiments/m1-rep-23-rank-0/README.md)

REP-23-RANK-0.1 完成六个历史卡奖的 3,072 场满血和 128 场实际 HP FULL。case-08 F25 的常规加牌劣势从四键 12.75–14.75 HP 缩小为 64 键 0.56–1.66 HP。K4／K32 的折间首选一致率为 29.8%／50.0%。密林相对暗港的攻击优势主要来自精英。12 场战术复盘定位若干防御候选覆盖问题，三个同根首动作复验的平均终局差为 −5.81、0.00、−8.06 HP。研究结果优先支持提升标签可靠性。 [结果](m1-rep-23-rank-0.1-results.md) · [复现及归档](../experiments/m1-rep-23-rank-0.1/README.md)

REP-23-RANK-0.2 验收了以完整原生键做区块双射的离线耦合。18 个自然菜单的首手原实例重合增加 0.63 张，综合差值方差比为 1.112，计入 CPU 后效率 0.887 倍。自适应分配的选牌兑现有所波动，固定剂量的候选差标签更稳。RANK-1 承接 Native-CRN 与固定剂量。 [合同](m1-rep-23-rank-0.2-contract.md) · [结果](m1-rep-23-rank-0.2-results.md) · [复现及归档](../experiments/m1-rep-23-rank-0.2/README.md)

REP-23-RANK-1 重启后接纳 704 个完整菜单并补齐 318 个。新增原生训练、开发和确认合计 190,208 场 FULL。两臂匹配训练至 3,072 步，开发封存 Absolute@1024。64 个独立菜单的保守接管兑现 +0.073 HP，区间跨零。512 对自然开局均通过 FULL，第一幕通过 400 → 403，两幕通过 70 → 61，两项区间均跨零。正式身份由 B-XL@32000、REP-5 和 B2-NBC 保持。 [结果](m1-rep-23-rank-1-results.md) · [复现与资源账本](../experiments/m1-rep-23-rank-1/README.md)

## REP-7B.1 正式夜训已完成

累计八小时从更新 36 推进到 8213。开发机制 Best 为 5056，战力 Best 为 5120。独立自然战斗面板上 Latest 胜 1,112/1,258，512 个新 A10 开局平均到达 18.94 层，完整通关 0 次。[正式报告](m1-rep-7b1-night-final.md) · [检查点索引](../experiments/m1-rep-7b1-final/checkpoints.json)

## REP-7B.1 夜训入口

推荐从 REP-7B 更新 36 继续，沿用原辅助前向和 readout 学习率 0.0006。两次反序吞吐复测合并收益仅 1.53%。新入口按实测最快速度摊分五个稀缺层，单根上限 64，保存机制、战力两个 Best。已从更新 37 恢复重做 38，此入口随后用于上述八小时正式训练。[夜训命令与验收](m1-rep-7b1-results.md) · [推荐索引](../experiments/m1-rep-7b1/recommended.json)

## REP-7B 有限训练验收

沿用 `research/m1-rep-7a1`。从 035bd9d 和 R3 Latest 完成 600 步辅助预热、36 代 100% C 类 PPO。机制学习候选为 rep7b-accept-v1/selected.pt。独立确认中单步伤害 MAE 5.30→3.80，160 场胜率 77.5%→72.5%。最终 Boss4 有 50,972 次可用曝光，八小时预测需求 55,520 次，夜训入口按代分配稀缺额度。等待夜间正式授权。[报告与启动命令](m1-rep-7b-results.md) · [恢复索引](../experiments/m1-rep-7b/recommended.json)

## research/m1-rep-7a1 工作树

REP-7A.1 从 39baaa8 冻结。512 个自然根、每根 128 转移的 D2+/D3+ 分别为 401/2,817 和 189/2,817。全身撞击的公开伤害预览正常，40 格挡时 R3 将可击杀的最佳全身撞击排第 7。复放、模型数值通路和外置资产入口见[研究报告](m1-rep-7a1-results.md)。下一步等待 REP-7B 训练授权。

## research/m1-rep-7a 工作树

REP-7A 冻结于 REP-6B 完成提交 8470099。512 个自然状态上的 128 转移预算得到 400 个 D2+、188 个 D3+ 组合候选。外置训练库 rep7a-certified-v2 可供独立辅助 minibatch 读取。下一步等待 REP-7B 正式授权。[研究结果](m1-rep-7a-results.md) · [资产管理](research-asset-management.md)

## research/m1-rep 工作树

REP-6B 正式训练已停止。R0 和 R3 分别完成 346 和 301 次更新，各用满原定 1,800 秒；第 300 次更新用于等有效决策比较。R1、R2 按用户指令分别暂停于第 190、13 次更新，已取消的预算留给下一阶段。等墙钟、共同战斗根、同动作序列重放和 A10 新开局结果见[研究报告](m1-rep-6b-results.md)，全部正式检查点见[恢复索引](../experiments/m1-rep-6b/archives.json)。后续工作等待研究决策。

REP-5.1 和 REP-6A 已完成，四臂的迁移点、一次更新中断点及两次更新工程终点均可恢复。性能测试使用独立副本，REP-6B 迁移使用归档的零更新起点。[工程报告与恢复命令](m1-rep-6-results.md) · [性能调查](m1-rep-6-performance.md)

REP-5 从 `7b26ccb` 及 REP-4B.1 ready-best 迁移，使用 v0.113.0 Rust 模拟器。训练、检查点身份、独立配对评测、未覆盖的动作预览和分叉命令集中在 [REP-5 报告](m1-rep-5-results.md)。既有 ready-best 保留在相邻 `rep4b1-work`；REP-5 工作产物位于相邻 `rep5-work`。继续运行前以归档 SHA-256 和恢复合同核对部署。C+2 等资源比较尚待独立运行。

## port/v0.113.1 工程基线

- 仓库 `matrix773768/sts2-cli`，分支 `port/v0.113.1`。每次启动先执行 `git status -sb` 和 `git rev-parse HEAD`。稳定化起点为 `5043f95467ee88a9e41375c51278a651b93ad14d`。
- 正式全量验收基线为 Solver `0.51.5-iik.3b`、II-K.4B 战斗宿主、常规 Headless `logs/iik5-main-host/bin/Debug/net9.0`、STS2 v0.113.1 Build 26660232 与 CoreCLR 9.0.7。战斗宿主部署在 `logs/iik4b-host-final/Headless/bin/Debug/net9.0`，五项产物 SHA-256 与运行身份见 [II-K.5 报告](m1-nosl3c-iik5-integration.md)。
- E3 战斗认证 `sts2.nosl.iih3.enemy-side-exact-combat.v1`。保留 II-G Completion 死亡等价合同 `sts2.nosl.iig.completion.enemy-death-window.v1`。

## 工程状态

- II-K 语义修复专项正式关闭，专项范围以本次验收为界。固定套件 16/16、59/60，原认证和终局戳全部保留，唯一剩余 Axebot 为 128 动作预算下的合理策略截断。16/16 与 59/60 衡量固定回归套件的严格认证覆盖率，不能据此推断通关胜率或新根泛化能力。覆盖边界沿用 II-K.5，包含多人语义、One for All 无出牌记录的费用分支及 Rolling Boulder 图形路径等尚未独立验证的行为。 [累计验收](m1-nosl3c-iik5-integration.md)

- II-K.4B 独立战斗宿主修复 Rolling Boulder 的 Godot ABI。pair16 `0:000001` 原 37 步复放精确，原预算重采获严格胜局。Axebot 保留策略截断。累计验收使用 II-K.4B 战斗宿主及重新部署的常规 Headless，Solver 仍为 `0.51.5-iik.3b`。 [定向验收与部署](m1-nosl3c-iik4b-rolling-boulder-host.md) · [II-K.4A 诊断](m1-nosl3c-iik4a-residual-diagnosis.md)

- II-K.3B 候选 `0.51.5-iik.3b` 补齐 Sneaky、One for All、Tank 和 Blade Symphony。四条冻结路线精确越过原阻断，同根重采均获严格认证（三胜一败）。多人行为尚未跑局认证。 [定向验收](m1-nosl3c-iik3b-card-effects.md) · [II-K.3A 诊断](m1-nosl3c-iik3a-unsupported-diagnosis.md)

- II-K.2.4 候选 `0.51.5-iik.2.4` 对齐 Fossil Stalker 致死后的 Strength。holdout `0:000023` 冻结复放精确，同根重采获严格败局。II-K.2 五条终局见证均通过 II-K.5 累计验收。 [定向验收](m1-nosl3c-iik24-fossil-stalker.md)

- II-K.2.3 候选 `0.51.5-iik.2.3` 对齐末敌死亡后同批 Glass Orb 被动衰减。holdout `1:000021` 原边界精确匹配，同根重采获严格胜局。 [定向验收](m1-nosl3c-iik23-glass-orb.md)

- II-K.2.2 候选 `0.51.5-iik.2.2` 对齐 Lightning Rod 挤出球体致胜后的层数。holdout `1:000020` 原边界精确匹配，同根重采获严格胜局。 [定向验收](m1-nosl3c-iik22-lightning-rod.md)

- II-K.2.1 候选 `0.51.5-iik.2.1` 修复球体致胜后漏锁玩家回合终局的问题。两条 E3 冻结路线终局戳精确匹配，同根重采均获严格胜局。三个关联首差仍在原索引。 [定向验收](m1-nosl3c-iik21-orb-terminal.md)

- II-K.1 候选 `0.51.5-iik.1` 修复预测奥斯蒂跨回合攻击计数。pair16 `0:000009` 原差异边界精确匹配，同根重采获严格胜局。 [定向验收](m1-nosl3c-iik1-rattle.md)

- II-J.5B 保留冻结 42/65 的严格认证及终局戳，风险同根重采 8/8，固定套件 12/16 与 52/60，v4 冷跑与恢复一致，主测试 164 通过、1 跳过。 [全量验收](m1-nosl3c-iij5b-integration.md) · [II-J.5A 定向验收](m1-nosl3c-iij5a-targeted-acceptance.md)

- 历史正式基线包括 Solver `0.51.5-iij.4`（II-J.5B）、`0.51.5-iii.8`（II-I.9B）及更早版本。 [II-J.5B 验收](m1-nosl3c-iij5b-integration.md) · [II-I.9B 验收](m1-nosl3c-iii9b-integration.md) · [项目状态与历史证据](PROJECT_STATUS.md)

- 奖励和地图处置由独立原生流程负责。战斗审计的私有字段不进入 Actor。 [II-H.3 稳定化报告](m1-nosl3c-iih3-stabilization.md)

## 保留数据

- `logs/nosl3c-iic-random-final`、`logs/nosl3c-iid-release-independent`、`logs/nosl3c-iie-broad` 三份冻结账本。
- `logs/m1-nosl3c-iih2-candidate`、`logs/m1-nosl3c-iih-reward-build`、`logs/m0-v5/dotnet9` 和 `lib`。
- II-H.3 审计、原生宿主失败目录、唯一模型检查点和 SQLite 训练事务账本均保留。不要重用旧输出目录。历史实验文件的删、移、压缩或清理需单独授权。 [存储审计](local-storage-audit.md)

## 额度节约

- 先读本文和当期报告，再查看相关源码。优先用 `rg`，限制搜索到需要的源码目录，不递归扫描整个 `logs/`。
- 大日志仅读失败摘要和相关尾部。用只读查询从 JSON、SQLite 提取根、阶段、分类及哈希，不将完整内容输出到上下文。
- 先定向测试，仅在重大里程碑做全量集成验收。保留已确认实验的版本和证据，避免每次修改都全量复跑。
- II-J.5B 首轮跨套件并发导致宿主超时，分阶段串行复验通过。后续大型验收默认分阶段串行调度。失败时记录首个异常、命令阶段、宿主日志路径和退出码。重试必须保留首次结果。
