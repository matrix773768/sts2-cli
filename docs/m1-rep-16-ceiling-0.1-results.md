# REP-16-CEILING-0.1 · 真实历史战斗接管

**冻结的 24 个 Boss 物理入口在 v0.113.0 Rust 宿主全部双冷恢复。SpireNet 与 CombatSolver 的严格同版本、同物理 Boss 根准入均为 0/24。** Steam 曾在本机安装目标构建，当前拒绝历史清单请求。本机缺少成套的 v0.113.0 原版 .NET 程序集、资源及本地化。异版本结果单独入账。[本机与版本收据](../experiments/m1-rep-16-ceiling-0.1/environment.json) · [逐根准入](../experiments/m1-rep-16-ceiling-0.1/admission.json)

| 验收范围 | 结果 |
|---|---|
| v0.113.0 Rust 历史恢复 | 24/24，原始前缀共 3,597 个决策，保留六种 Boss 各两胜两负的冻结分层 |
| v0.113.0 .NET Boss 根 | 0/24，缺原版宿主资产 |
| SpireNet v2.2 严格配对 | 0 场。另复核 3 场原版 v0.114.0 工程对照 |
| CombatSolver 1.0.2 严格配对 | 0 次历史 Boss 导入或求解。另验收 v0.113.1 用药胜路和计划选牌 |

## 原版资产与前缀恢复

目标为 Steam Windows 构建 `26625880`，depot `2868841`，清单 `5756684179086186957`。本机 Steam 内容日志确认 11 月 13 日曾安装该构建。本次向独立目录下载，Steam 于 12 月 7 日 15:27:03 返回 `Access Denied`，目标目录没有生成可用版本。当前安装为 `26909018` / v0.114.0，旧项目另保存 v0.113.1 原版 managed DLL。本轮保存了本机资产指纹。[目标 Steam 构建](https://steamdb.info/patchnotes/26625880/) · [Windows 清单](https://steampeaks.com/patchnotes/26625880) · [Steam 公开分支](https://steamdb.info/app/2868840/depots/)

Rust 探针逐步执行 5C 原生动作号，两次从空进程恢复入口，保留有序手牌、抽牌、弃牌、消耗与出牌区，及卡实例、升级、附魔、动态字段、命名 RNG、敌人相位和意图、遗物、药水原槽和待选。与 CEILING-0 私有快照比较时，只规范化 Debug 字串中的函数地址。原阶段已经核验同一 24 根的 JB 结算，以及全部 788 个失败 Boss 的入口恢复。[Rust 双冷账本](../experiments/m1-rep-16-ceiling-0.1/rust-prefix.json) · [CEILING-0 原生结果](m1-rep-16-ceiling-0-results.md)

官方 RESET 的 base-34 种子传输上限是 12 字符，5C 的 canonical seed 为 17 字符。隔离宿主把原字符串交给 `EpisodeSpec.Seed`，沿用游戏自身的规范化和 RNG 初始化。v0.114.0 工程对照的 24 个开局都接收完整长种子，可达地图、Neow 合法遗物全部对齐。每根比较 12 个跑局和 4 个玩家 RNG 流的四个内部字及计数，合计 384/384 一致。Rust 全量地图表内含可达图之外的残留节点，两端 Neow 楼层编号分别为 0 与 1。这些表示差异单列。

跨版本对照按公开遗物 ID 和地图坐标执行 38 条原始动作，另执行接口对齐所需的 14 次 Proceed。14 根到达首场普通战斗，已对比的起手、按序抽牌、敌人身份与 HP、公开资源一致。另 10 根停在决策索引 1，分别缺少 5 个奖励领取、2 个卡牌奖励和 3 个含其它合法按钮的 Proceed 界面绑定。未遇到经确认的模拟物理分歧，完整前缀仍未走到目标 Boss。同版本 .NET 的首次差异尚无实测。[跨版本逐根收据](../experiments/m1-rep-16-ceiling-0.1/control-prefix-diff.json)

## SpireNet 公开编码与动作

三个已打开的 v0.114.0 工程局使用 Advisor v1.7.4 官方 32 表、Calc5/6 和铁甲战士冻结 EMA。独立公开评分进程没有私有恢复或 Oracle 通道。58 个决策的公开帧在排除计时字段 `HOST_US` 后逐字节一致，绑定、CPU FP32 贪心选择和所比合法动作概率一致，最大绝对概率差为 0。冷执行的战后 HP 分别为 61、66、52。官方测试通过 390 帧 RNG 扰动和 255 帧适用的真实抽牌顺序扰动。

新版 Advisor 驱动器在 v0.113.1 编译时因缺少 `CreatureCmd.GetDamageResultsPreview` 报 CS0117。该途径尚需同版本的原生伤害预览实现。v0.113.1 对应的 SpireNet v1.1 已在 CEILING-0 验证旧官方词表与权重加载，配套本地化和同根完整运行仍待核验。

Rust 公共桥验收了 183 个根菜单动作，包括出牌 130、结束回合 24、用药 15、弃药 14。分别按公开手牌槽、目标和实际药水槽解析，与直接用原生动作号执行的物理副本对账。3 条用药路线打开待选，共验证 11 个选牌、3 个结束选择动作。向官方 32 表迁移仍需完整公开编码、Calc5/6 及目标预览，并用官方真帧逐项对照。[CPU FP32 与泄漏测试](../experiments/m1-rep-16-ceiling-0.1/sn-public-control.json) · [v0.113.1 ABI 收据](../experiments/m1-rep-16-ceiling-0.1/host-abi-1131.json)

## CombatSolver 活体对象与原生执行

独立 Oracle 进程按已有公开动作带进入三个 v0.114.0 工程局的首个活体 `CombatState`，直接调用 CombatSolver 1.0.2 `HotRootBuilder.BuildFromLive`。三个导入均报缺少 `ArrowSlot.get_DestroyAfterImpaled()`。失败发生于导入阶段，尚未进入求解。

在 v0.113.1 HK1A 上补齐原生 `UsePotion` 计划重放的槽位、药水身份和目标绑定。Haunted Ship 工程配方变体持一瓶 Flex Potion，10 秒预算求得胜路。独立冷进程实际消耗药水，锁定及战后均为 38 HP。替换路线药水 ID 后，原生执行前明确拒绝。另对已有 Turret Operator 胜路冷重放，18 个动作中执行两次计划选牌，复现 978 HP。替换计划卡牌实例后，选择器明确拒绝。真实历史根上的药水触发待选、战斗相位和 Boss 结算仍待验证。[活体导入收据](../experiments/m1-rep-16-ceiling-0.1/cs-live-control.json) · [用药、选牌及负例](../experiments/m1-rep-16-ceiling-0.1/hk-native-potion.json)

| 工程对照计时 | 实测 |
|---|---|
| Rust 24 根双冷、绑定及对账 | 约 9.4 秒，构建单计 |
| SpireNet 单线程 CPU FP32 | 冷加载 0.98 秒，58 次评分均值 161 ms，三局含启动各 7.6–8.1 秒 |
| CombatSolver v0.114.0 活体导入 | 三个调用约 11–16 ms 后报 ABI 错误 |
| CombatSolver v0.113.1 用药胜路 | 调用墙钟 12.48 秒，内部求解 7.56 秒，冷重放 5.15 秒，其中原生动作约 451 ms |

## 剩余工程范围

精确复验依赖可授权访问、经指纹核对的 v0.113.0 原版程序集、配套运行时及资源包。取得后可复用长种子恢复，补齐前缀的奖励、界面推进与战斗动作绑定。先在首个固定入口对齐跨宿主卡实例、完整 RNG、敌人内部相位和待选，再核对原定 24 根。SpireNet 的伤害预览实现需通过成对真帧对账。CombatSolver 需先确认同版本 HotRoot 导入，再按真实资源搜索并冷验所有返回胜路。

直接导入暂无完整生效路径。官方 `SerializableRun` 可作为战斗前房间边界的恢复候选，Rust 私有账本需要转换为原版格式并证明运行态和初始化顺序等价。现有证据覆盖两端有序牌区、状态和命名 RNG 的提取。若改做 Rust 官方观察适配，对象映射和动作绑定之后仍需重新实现及核对整套公开推导特征，工作量高于优先验证恢复宿主。

归档复核了 182 个外置资产指纹。27 个 Windows Job 全部退出，残留工作器为 0。正式 J-B-O96、历史账本和外部模型身份继续冻结。两个外部系统均未获得下一阶段的严格同根准入。[复现入口](../experiments/m1-rep-16-ceiling-0.1/README.md) · [指纹与回收](../experiments/m1-rep-16-ceiling-0.1/archive.json)
