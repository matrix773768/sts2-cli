# M1-REP-0　冻结 Rust 规则的离线机制提取

v0.113.0 名录列出 720 个 CardId，717 个安装了出牌函数。717 个都能从实际注册入口追到源码定义。当前 613 / 3,857 个直接调用点已归入公共算子，主要缺口移到了辅助函数、钩子链和选择恢复。线上原型用连续数组和表引用编码了 137 个 A10 观察。战斗状态 P50 为 1.018 µs，FW5 为 20.375 µs；原型每个战斗状态平均输出 1,055 B，FW5 为 150 B。速度和输入体积要分别评价。

## 规则身份与复现

| 项 | 本轮实值 |
|---|---|
| 仓库与父提交 | matrix773768/sts2-cli，4c1c10526c4fa7d3965a249c9172304709f15eed |
| INFRA 对照 | e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61 |
| Spire Mentor 对照 | 7d6d9e97d5a21e307c4afcd0b2d3eca1c4fecbbb |
| 实际输入 | 相邻 fw5-build/crates 及 fw5-build/spire-engine；FW5 prepare.py 从 FW4A 构建目录复制后叠加 setup、environment 和 FW5 程序 |
| 实际规则 | setup.rs 调用 solo Ironclad、ascension 10、GameVersion::V0_113_0，包含 Neow 起点。FW5 特征使用 repair 合同的可见牌组目标序号 |
| 本地源码清单 SHA-256 | 48aa831ac882b5c3272ef25fa4ec378dd09beefd61780168c03763ebbd6c3b97 |
| 基础设施成本 | 独立构建目录，离线 vendor，首次 release 编译约 3 分 08 秒，后续探针增量编译约 5–7 秒 |

清单覆盖此次调查的 999 个 Rust、SpireEngine 源文件与构建清单。将上游树及冻结 INFRA 的 Git blob 与本地字节或 LF 规范化字节比较，969 个匹配，11 个存在内容差异，19 个是本机附加文件。差异包含 core 的 combat_loop、lib、run_manager、Ironclad specs 和 SpireEngine 的 setup、environment、lib。实验直接链接这些 FW5 文件。探针所用依赖的包名和版本均在 FW5 Cargo.lock 中。相同输入两次生成的目录、规则、样例、覆盖率、静态表、来源与验证记录逐文件哈希一致。

唯一完整重跑入口是 `./engine/MechanismIR/reproduce.ps1`。源码归属、编译和测试均在研究分支外置探针中完成。解压普通 gzip 即可读取大资产。目录、证据和差异比较命令见 [工具说明](../engine/MechanismIR/README.md)。[实验资产](../experiments/m1-rep-0)

## Rust 资源与可信边界

以下路径相对于 fw5-build，C 表示 crates/sts2-content/src，K 表示 crates/sts2-core/src。

| 级别 | 资源 | 结论 |
|---|---|---|
| A 运行时导出 | K/card_ids_generated.rs，C/cards/types.rs、spec_index.rs、v0111.rs、pool_order.rs | 对全部支持版本调用 all_for 取并集，再记录当前版本存在性。spec_for 叠加版本，card_pod_for 构造实体，Card::upgrade_for 应用实际升级门限及差量。导出生成许可、单人战斗生成池、版本池和多人限制。CardEffect 仅描述部分简单效果。 |
| A 实例关键词 | K/cards.rs、card_effects.rs | 初始 spec 位、实例覆盖值、注册关键词、实际 Exhaust/Ethereal/Unplayable 查询分别记录。registry_keyword_override 只覆盖引擎该表维护的位。可打出性还受费用、目标和事件钩子约束。DingyDagger 支持重复升级，目录保留最大等级及首次升级后的可升级性。 |
| B 注册与 AST | C/cards/dispatch.rs、各角色 install_pool；K/card_effects.rs | install_default_registry 的调用顺序决定最终映射，后注册可覆盖旧值。普通 typed tuple 和 Fool 的常量枚举、match 表及守卫注册分别处理，最后与运行时 lookup 对照。Fool 有 21 张共享 play_self_power。 |
| B 回调、独立模块 | K/relic_effects/{channels,kunai,strike_dummy,burning_blood}.rs，C/relics，C/potions/dispatch | 提取 108 个遗物身份的显式注册频道记录。Kunai 的出牌后、玩家回合开始前、战斗结束后三条注册可独立追踪。药水有 PotionKind 与 PotionEffectFn 注册，当前完成资源调查，全药水目录留在后续。 |
| B 上游工具 | xtask/src/split_cards.rs，split_potions.rs、split_relics.rs、classify.rs | 冻结树含 xtask，FW5 裁剪工作区未编译它。核查固定提交的 split_cards 实现，采用它的 syn 及 span-locations 读取方式。本工具只读源码；上游 split 命令会重写目录。 [固定提交源码](https://github.com/tfriedel/spire-mentor/blob/7d6d9e97d5a21e307c4afcd0b2d3eca1c4fecbbb/sts2-rs/xtask/src/split_cards.rs) |
| C 跨函数 | C/cards/preview.rs、live.rs、各角色 helpers 和 prelude，K/hooks.rs、card_effects.rs | resolving_preview 把函数引用传给计算器，伤害及格挡会再经过修正。技能费用覆盖、事件后追加伤害、伤害加法和乘法需要独立阶段。限定路径、同文件函数、已识别导入和部分 CombatState 方法可连接；宏、别名、trait 与间接回调需要进一步解析。 |
| C/D 选择和恢复 | K/lib.rs 中 PendingChoice、resolve_exhaust_from_hand、apply_post_choice_effect，K/fool.rs | 选择项引用具体实例。Burning Pact 先消耗所选牌，再处理 DrawCards。如果新选择打断抽牌，剩余抽牌可挂到 pending_draw_resume。Ki Chant 可能先等待洗牌产生的选择，完成后进入 ki_chant_pick。目录保留继续执行的入口和条件。 |
| B/C 敌人 | C/monsters、monster_dispatch.rs，D1.1 evidence/catalog.gz | D1.1 保留 move、next、条件、权重和重复限制。本轮复用 Knowledge Demon 的五节点图，CURSE_CHECK 有 counter 和 global 两条边。D1.1 记录的五个 act 源文件 SHA-256 均与 FW5 相同。分支谓词细节仍需从 Rust 回调展开。 |
| A/D 公开投影 | spire-engine/src/public.rs、environment.rs、bin/fw4_features.inc、fw4_rest.inc | Board 将未公开抽牌顺序折为多重集，只单列公开固定的顶底。牌、敌人、当前意图和合法菜单按公开观察投影；牌组操作用 offered_deck_index 解回实际牌组位置。 |
| E 未确定 | 单人可达闭包、完整 Hook 优先序、跨状态持续效应、全部预览的公开等价性 | 除已具备证明的字段外，保留未知依赖或不接入编码器。 |

## 覆盖率

分母随问题变化。调用点按卡牌归属展开，因此共用处理函数的不同卡牌分别计数。完整账本另列全版本并集统计。[覆盖率与未解析项](../experiments/m1-rep-0/coverage.json)

| v0.113.0 指标 | 数量 | 解释 |
|---|---:|---|
| 版本身份 | 720 / 720 | 四个版本并集 722；全并集 719 个已注册、全部定位 |
| 基础实体属性 | 719 / 720 | Generic 无可构造 POD。Dowsing、Sadness 有目录身份，二者与 Generic 均无出牌处理注册 |
| 升级 | 677 成功；42 仅基础形态；1 无基础形态 | 对可构造实体调用真实 upgrade_for。诅咒、状态及任务牌的升级限制保留 |
| 处理函数归属 | 717 / 717 已注册 | 其余三者登记为 opaque；缺少出牌函数不能解释为无被动效果 |
| 公共算子 | 613 / 3,857 个直接调用点（15.9%） | 466 / 717 个处理函数归属至少含一个直接算子。保留参数、目标、作用域和源码 |
| 调用依赖 | 1,543 / 3,857 个调用点（40.0%） | 已定位定义或经审计的方法入口。定位后仍可能需要递归和效果顺序分析 |
| 条件及控制流 | 774 个 if、match、for 有作用域；397 个其他控制节点保留为原表达式 | 此口径仅覆盖访问器单列的类别。完整 Rust CFG、短路、闭包执行次数、提前返回对后继块的支配关系均未获完整证明 |
| 单人 Ironclad 可达 | 4 个确认起始牌，564 个池内候选，152 个待定 | 候选含非 Ironclad；PrismaticGem 在允许修改池的卡牌奖励中纳入五个角色。Fool、特殊生成、诅咒及状态等保留在全表，不能由一次奖励池查询证明可达 |
| 代表性样例 | 22 张卡，3 遗物，3 能力，1 敌人 | 包含主动、事件、修改、计数重置、随机、分支、实例成长和延迟恢复。[样例证据](../experiments/m1-rep-0/examples.json.gz) |
| 定向验证 | 30 个 Rust 用例，另有 IR 与静态表断言 | 共触及 22 张卡（21 张样例牌及 Salvo）、3 个遗物及 3 种能力。KiChant 的多阶段组合和敌人条件图保留静态证据 |

## 从注册到效果

[IR schema](../engine/MechanismIR/schema.json) 保留 Entity、按实例归属的 Variable、Event、Rule、Expression 和 Effect。规则记录触发阶段、可空优先级及上下文。每个效果带顺序、守卫、来源、参数表达式和可解析的目标。规则的 opaque 余项记录已知字段访问、写入、影响范围及原因，未定的传递依赖仍可扩展。重复节点在闭包、匹配分支或循环内只表示语法位置。后续编译器可直接消费已审核子集。

- Body Slam 的动态基数来自当前玩家格挡。Perfected Strike 读取手牌、抽牌、弃牌、消耗和结算区的 Strike 标签数，基础每张加 2，升级每张加 3；离开五个区域的实例不参与计数。
- Feed 在伤害前读取致死许可，伤害后读取本击的 was_target_killed，再决定最大生命 +3/+4。测试覆盖致死、非致死、升级和 Minion 拦截。Rampage 的增长归属战斗内单牌实例，二者生命周期不同。
- Burning Pact 在空手路径直接抽牌，非空手路径暂停并等待选择。Armaments 验证单个可升级目标自动处理和手动选择。True Grit 的升级将随机消耗改为玩家选择，验证了两条路径对 RNG 流的不同影响。
- Sword Boomerang 按次重选存活目标；Whirlwind 读取本牌结算时所花 X。Offering 的 HP 损失在获得能量和抽牌之前。Power 卡先施加能力，能力的持续规则从单独的分发入口读取。
- Strike Dummy 在 MOVE 且非 UNPOWERED 等条件下修正原伤害。Kunai 在攻击后更新自己的计数器，每第三次获得敏捷，并有重置入口。Burning Blood 响应战斗胜利。Power 的零费覆盖和消耗触发单独归属，避免把附加效果计入原始伤害数值。

验证器复用冻结夹具，通过 actual dispatch 或钩子运行。验证清单还包含版本化 Salvo 基础伤害从 v0.111.0 的 12 到 v0.113.0 的 10，以及注册表修正前后 Strike Dummy 的 0/+3。check.py 把代表性运行结果与 IR 的算子顺序、来源、表达式及位图做交叉断言。剩余分支、排序交互和多人语义依然开放。[验证记录](../experiments/m1-rep-0/verification.json)

## 公开边界及缓存

live_attack.base 给出单次命中修正前的基数。calculated_value 对 Damage 走修正折叠，对 Block 走格挡修正，Hits/Count 返回计算计数；无显示值返回 None。live_attack.hits 对多敌随机目标返回该敌预期命中份额。部分 X 牌需要调用方补入所花能量。把这些量当成实际命中或将修正重复应用都会污染特征。

本轮在线编码器只接受 Observation、可见菜单目标和静态表，不持有 CombatState、随机流、未公开牌序或敌人未来动作。可由公开子集重建的候选包括 Body Slam 的 block 和 Perfected Strike 的公开区域标签总数。两个全状态预览入口都未直接接入；逐卡依赖审计及隐藏等价状态配对验证是接入条件。

静态数据按源哈希、schema 和规则版本加载；稳定 ID 由实体命名空间与身份名派生，并在全目录检查碰撞。稠密槽号只在同一静态表内有效。升级、附魔、费用变化、牌实例变量、状态或目标变化要求重算相关动态行，跨快照不可复用手牌位置。当前原型每观察重建动态行，不缓存预览。权重更新需使未来学习向量缓存失效，规则常量可保留。本轮查表载荷没有可训练参数。正式部署还需验证静态表与二进制的精确构建指纹；本探针核对目录源哈希与规则戳。

## 实际 A10 性能账本

同一 Windows 主机（Core i5-13500H），单一 Rust release 探针、opt-level 2。取 FW5 初始评测种子 84400448，从实际 Environment 运行一个优先合法出牌、其余取首项的轻量驱动，固定 102 个战斗观察、35 个局外观察及各自 484、155 个合法动作。panel.json 保存前缀及逐观察公开数据与牌组目标的指纹。验证该面板上 FW4A 无须屏蔽重复取消项。没有使用模型采样来挑选有利状态。

状态与动作分别计时。每个观察或动作热跑 16 次取均值，再跨样本计算分位数；批量吞吐为整面板循环 32 次，包含状态及整组合法动作编码。计数器另测一次分配，载荷按实际行或 token 字节统计。A 使用 FW5 的原特征代码；为了拆分计时，逐观察校验子函数和原入口输出一致。B 生成 8 列 i32 动态行，加一次静态表槽位引用；动作保留原生 RunAction、菜单序号及已支持实体引用。原公共投影为卡名字符串，边界上仍有一次哈希查找。

| 场景与编码 | 状态 P50 / P95（µs） | 单动作 P50 / P95（µs） | 状态含菜单 / 秒 | 状态 / 动作平均分配次数 | 状态 / 动作平均载荷（B） |
|---|---:|---:|---:|---:|---:|
| 战斗 FW5 | 20.375 / 34.475 | 2.506 / 4.356 | 28,504 | 207.37 / 19.85 | 149.7 / 18.0 |
| 战斗原型 | 1.018 / 1.756 | 0.025 / 0.037 | 719,339 | 5.57 / 0 | 1,055.4 / 80 |
| 局外 FW5 | 57.168 / 71.456 | 0.881 / 1.212 | 11,727 | 322.89 / 7.29 | 218.1 / 8.2 |
| 局外原型 | 0.956 / 1.156 | 0.006 / 0.012 | 795,850 | 4.63 / 0 | 530.3 / 80 |

静态 JSON 51,340 B，连续机制行 11,552 B，另有名称索引。一次文件读取 19.791 ms，构表 1.366 ms；文件系统缓存状态未控制。64 组已知卡名查表 P50/P95 为 31/37 ns；从驻内存字节重建表的 16 组 P50/P95 为 0.636/0.839 ms。FW5 的 token 哈希没有对应静态目录加载。更完整的分配字节及样本量见 [性能账本](../experiments/m1-rep-0/performance.json)。

这些计时只覆盖编码。原型尚未纳入完整地图拓扑、商店商品、敌人身份与意图、所有能力、附魔、牌实例变量及选择项的数值表示。80 B 原生动作行也还可以压缩。观察投影、目标查询、合法性计算、预览、网络融合、参数加载、仿真、训练和跨设备传输均在计时外。一个种子的重复热跑只支持当前载荷的工程判断，不能据此估计等语义加速或 A10 能力增长。

## REP-1 工程判断

1. **先闭合共享读取。** 按全版本已归属卡计，current_card_upgraded 涉及 179 张，current_damage 涉及 156 张，current_upgraded 涉及 75 张。优先实现带定义和版本条件的读取表达式及纯包装函数展开。expect 涉及 213 张，适合登记前置条件。估计 2–4 个工程日。
2. **打通选择及持续效果。** 补齐带类型的函数引用、let-else 支配、回调排序、暂挂后续队列和牌实例引用。先闭合 Burning Pact + Dark Embrace + 选择打断、Ki Chant 连续选择，再加入导致额外伤害和原伤害乘法修正的配对例。估计 4–7 个工程日。
3. **验证可见性与输入成本。** 将预览逐项推导为公开观察上的函数。增加同一公开前缀下隐藏牌序与未来随机结果变化的对照，覆盖多目标、牌组编辑、药水、事件和商店。测量包含公开投影与输入传输的多种子端到端成本。估计 3–5 个工程日。

以上是单工程师对限定子集的估算，工作可部分重叠。全卡可达性、全量语义等价、所有回调优先级及最终网络输入规模仍无可靠工期。当前交付足以支持离线增量提取、回归和差异比较。
