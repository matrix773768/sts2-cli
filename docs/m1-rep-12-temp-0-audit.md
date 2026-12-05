# REP-12-TEMP-0 · 新 C 架构工程可行性调查

2026-12-05，研究基点 `24dae68017ffffd8bc648fec4390453d4065392b`，分支 `research/m1-rep-9d2a`。本轮完成只读抽样、冻结源码核对和独立算术及 CPU 探针。T0/T1 的结构、宽度和验收建议均待另行确认。冻结 U5313、O96、旧 C、J-B、随机屏障和正式路径保持原身份，所有新增代码均在 `tools/` 下。按新版架构文档定义，T0/T1 共用双侧实体增强、旧全局通路、公开机制与固定 Query，T1 只增加共享残差时间递推。[架构设计](m1-rep-c-temporal-architecture-v0.1.md) · [人工复盘纪要](m1-rep-12j-human-review.md) · [12J 研究合同](m1-rep-12j-research-contract.md) · [12J 结果](m1-rep-12j-hard-learn-results.md)

## 1. 工程结论

- **直接复用 12J 的 O96 原始训练账本。** 其中 90,811 个 C 可以作为新版编码的第一批输入来源，现有记录保存原始牌区、费用修正、附魔、有限卡实例变量和公开敌人事实。另有同入口 A32 89,758 个 C 供续策对照。J-A 的 90,634 个困难 C 可用同一编码器，必须保留 A32 标签身份。
- **四窗口的精确性由公开条件决定。** 可直接输入当前意图，可为已解相位的循环生成基准后继。触发时机、实际未来修正、生成敌人随机属性和复杂抽牌使用掩码。历史资料没有独立保存完整敌人相位、下一轮抽牌请求或隐藏状态。低成本首发是从既有 C 离线重编码，再用少量原生恢复审计缺字段。
- **CPU 第一版使用逐实体线性读取。** 四头各 8×8 的局部核在单 C 时两种实现接近，在三个较大形状中逐实体读取更快。分组矩阵仍可作为同公式的可切换实现。这些测量未覆盖 C 编码、整网和 O96 吞吐。

下文标注“实测”表示本轮读取账本或运行了本轮探针，“源码”表示冻结代码的推导，“归档”表示既有实验结果，“估计”表示建议规模与算量。

## 2. 源文件和数据资产

| 用途 | 固定入口或资产 | 本轮用途 |
| --- | --- | --- |
| 12A 自然经验 | [生产和卡表打包](../engine/CombatValue/collect.py) · [C 原生采集构建](../engine/CombatValue/build.py) · [分片索引](../experiments/m1-rep-12a/experience-index.json.gz) | 抽取 U5313 的 train、dev。原始位置 `sts2-assets/trajectories/rep12a-v1/{train,dev}` |
| 12A.1 对照 | [12A.1 归档报告](m1-rep-12a1-results.md) · [冻结数据索引](../experiments/m1-rep-12a1/frozen-data-index.json.gz) · [特征覆盖](../experiments/m1-rep-12a1/feature-coverage.json) · [权重合同](../experiments/m1-rep-12a1/network-index.json) | 核对实现与报告。训练仍为 12A 原始分片有序前缀 |
| 12H A32 和 12I 分层 | [12I 库存与源定位](../experiments/m1-rep-12i-hard/inventory.json) · [12H 训练源分片清单](../experiments/m1-rep-12h-night/v-v_train-65536.json) | 由已存在索引的 `source/world_index/fight_index` 验证回指原始 `settled/cs` |
| 12I Natural 开发集 | [共同入口](../experiments/m1-rep-12i-hard/natural-panel.json) · [A32](../experiments/m1-rep-12i-hard/natural-A32.json) · [O96](../experiments/m1-rep-12i-hard/natural-O96.json) | 校验面板哈希，以 `(seed, offset)` 从入场面板补齐账本未重复保存的永久 deck。保留为开发用途 |
| 12J 新来源训练 | [O96](../experiments/m1-rep-12j-hard-learn/first/train-O96.json) · [同入口 A32](../experiments/m1-rep-12j-hard-learn/first/train-A32.json) · [训练入口](../experiments/m1-rep-12j-hard-learn/first/train-panel.json.gz) · [训练读取](../engine/HardLearn/fit.py) | `records[].C` 含完整公开卡事实，`records[].deck` 为展开后的永久构筑 |
| 12J 人工诊断 | [五场原生资产和指纹](../experiments/m1-rep-12j-hard-learn/review/archive.json) · [诊断](../experiments/m1-rep-12j-hard-learn/review/diagnosis.md) | 五场的原生公开意图示例。仅查看已有 C，不用相邻后继构造输入 |
| 原生 C、压缩与部署 | [FAST-1 构建指纹](../experiments/m1-infra-fast-1/first/build-compact.json) · [原生公共投影](../../sts2-assets/engine-builds/infra-fast-1/first/compact-source/rep12f-v1/src/public.rs) · [收集器](../../sts2-assets/engine-builds/infra-fast-1/first/compact-source/rep12f-v1/src/bin/collect.rs) · [紧凑卡表](../engine/InfraFast1/public_cards.rs) · [评分管道](../engine/InfraFast1/pipeline.py) | A32 用 `rep12a1_default.exe`，O96 用与 O64 共用的 `rep12f.exe`，SHA-256 分别为 `88b278e743d7d284590d44199dda76061b9e8e5c1ff0a342d3fe6720aa199453`、`eafc9c82a926c19950062d09a7b2c652681b807b6db0f18ad167103ca544ca01` |
| 原生规则 | [冻结 Cargo 依赖](../../sts2-assets/engine-builds/infra-fast-1/first/compact-source/rep12f-v1/Cargo.toml) · [战斗循环](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-core/src/combat_loop.rs) · [牌区与抽牌](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-core/src/cards.rs) · [效果钩子](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-core/src/hooks.rs) | 引擎按冻结 v0.113.0、铁甲战士 A10 第一幕运行。早期版本的源码注释数值要通过版本分支、难度缩放表和实际 C 复核 |

## 3. 历史经验兼容性

### 3.1 字段与缺口

| 字段 | 能直接读到 | 重建方式与限制 |
| --- | --- | --- |
| 原始 C 与对齐 | `round, turn, phase, hp, max_hp, energy, max_energy, block, stars, gold, choice, terminal`，以及药水槽、能力与遗物 | `phase=PlayerTurnStart` 是 C 的实际原生位置。能量和费用是该帧读数，启动清理与开轮机制仍待执行。C 可在同一物理步先于终局出现。继续使用原标签 `H(C)−H_T`，后继结算只作监督 |
| 牌区与实例 | `hand, play, discard, exhaust, top, bottom` 的公共序列，`bag` 的 `(卡事实,数量)`。永久 deck 独立储存 | 对未知袋按数量创建局部可交换实例，保留已知区内位置。压缩 ID 标识相等事实，缺少跨 C 的 CardUid。不可用牌名把两个不同费用或附魔的实例合并。永久 deck 可用于旧 p、构筑和成长上下文 |
| 动态费用及牌面 | `cost, base_cost, cost_modifiers, enchantments, affliction, keywords, tags, damage, block, replay, level, card_type, target` | `cost` 来自 `effective_card_cost`，费用修正保存 `(amount,flags)`。基础负值与 X 费、不可打出须按原生规则单独处理。公开变量只白名单保留 `RampageDamage, ClawBuff, GeneticAlgorithmBlock, RitualDaggerDamage`。通用逐回合计数、完整钩子状态、下一轮有效费用需公开规则或恢复，不能直接沿用 C 费值 |
| 敌人与行动 | 当前 roster 顺序、HP/最大 HP、格挡、能力名及层数、当前可见意图列表、`attack=[有效每击伤害,段数]`、上一意图类别、连续次数 | 可直接给 t=1 初始可见摘要。没有稳定敌人 UID、内部 move ID、完整行动历史、能力内部 counter 或独立持续时间字段。若公开语义规定 amount 就是持续量，可据该能力规则解释。其他情况掩码。基础伤害、状态施加等从冻结的行动和实际 effect 函数重建 |
| 正常抽牌与启动 | 原始抽牌池、弃牌、初始保留手牌，及部分公开计数（遗物计数白名单） | 旧 C 未保存 `requested_draw`、开轮即时移动、完整保留规则计数。干净状态可按基础 5 抽和上限 10。受启动、抽牌修正或洗牌回调影响时优先依第 5 节掩码，必要时在同一个 C 上做只到抽牌前的公开探针 |
| 来源与标签 | 12A/12H 世界、入口偏移、动作带、战斗 HP，12J 则保存 已核验原始 C、物理步、来源入口与结算 | 测量、分区和可选历史前缀恢复可用这些身份。全世界种子、动作带、HP 结果及资产路径均不得输入模型。任何按前缀补的字段以该 C 为截止，恢复结果须过公开等价性检查 |

**源码和历史证据。** 12A `observe_c` 使用 `public::board`，可能保存已经从抽牌堆移走但仍挂在 pin 列表中的卡事实。12A.1 的 Bolas 首差已实际证实。其搜索修正改用 `boundary_board`，而复用的 12A 训练、开发及自然预测账本没有回写。12H 和 FAST-1 收集器在 C 调用 `boundary_board`，其顶底只保留仍在抽牌区中的 UID。12A 的旧 pin 无法靠压缩事实逐例证明有效。首发可给旧版本的非空 pin 标记 `pin_membership_unknown`，继续使用其旧通路及不依赖 pin 的输入。确需精确时间特征时只重放命中的根。不能把可疑置顶凭卡名补进未知袋。[12A.1 失效置顶核验](m1-rep-12a1-results.md#原生核验信息公平性与作废面板) · [过滤补丁](../engine/OpenCombatSearch/build_open.py) · [12H 收集器](../../sts2-assets/engine-builds/rep12h-night-v1/engine/src/bin/collect.rs)

### 3.2 分层抽样（本轮实测）

对各 12A split、两套 12J 账本、两套 12I Natural 账本分别按分片位置等距取 8 片。12H 从普通、精英、Boss 各按固定索引位置取 24 场。校验分片 SHA-256、原始定位、卡表引用及字段类型。普通合并 Weak 与 Normal，详细计数由脚本分别给出。房间和续策分开计，配对臂会重复计算所观察的世界。

| 来源 / 实际续策 | 房间 | 战斗 / C | 有顶 / 有保留 | 固定基础费差 / 有修正 / 附魔 / 变量 | 敌攻击预览 / 活敌 | 抽牌池 ≥5/10/20 | 旧五抽特征 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 12A 训练 / U5313 | 普通 | 349 / 905 | 19 / 25 | 25 / 23 / 118 / 30 | 851 / 1159 | 628 / 225 / 0 | 53 |
| 12A 训练 / U5313 | 精英 | 59 / 221 | 3 / 6 | 4 / 4 / 50 / 23 | 230 / 329 | 163 / 90 / 2 | 0 |
| 12A 训练 / U5313 | Boss | 51 / 326 | 5 / 12 | 9 / 20 / 77 / 34 | 282 / 360 | 249 / 153 / 3 | 0 |
| 12A 开发 / U5313 | 普通 | 342 / 898 | 14 / 25 | 39 / 39 / 119 / 45 | 835 / 1158 | 623 / 233 / 1 | 33 |
| 12A 开发 / U5313 | 精英 | 68 / 265 | 8 / 9 | 14 / 16 / 65 / 30 | 303 / 410 | 198 / 98 / 1 | 0 |
| 12A 开发 / U5313 | Boss | 49 / 312 | 11 / 1 | 11 / 19 / 99 / 33 | 277 / 364 | 241 / 153 / 7 | 0 |
| 12H 库存 / A32（含 J-A） | 普通 | 24 / 70 | 0 / 2 | 0 / 0 / 19 / 0 | 70 / 101 | 49 / 23 / 0 | 2 |
| 12H 库存 / A32（含 J-A） | 精英 | 24 / 97 | 3 / 4 | 2 / 2 / 12 / 2 | 114 / 147 | 66 / 31 / 0 | 0 |
| 12H 库存 / A32（含 J-A） | Boss | 24 / 174 | 3 / 2 | 5 / 7 / 44 / 10 | 174 / 225 | 129 / 81 / 2 | 0 |
| 12J J-B 训练 / O96 | 精英 | 35 / 145 | 5 / 0 | 5 / 5 / 35 / 8 | 182 / 239 | 105 / 57 / 1 | 0 |
| 12J J-B 训练 / O96 | Boss | 29 / 209 | 7 / 0 | 10 / 13 / 77 / 21 | 166 / 218 | 156 / 94 / 0 | 0 |
| 12J 同入口 / A32 | 精英 | 35 / 151 | 6 / 0 | 3 / 3 / 40 / 8 | 180 / 241 | 108 / 58 / 1 | 0 |
| 12J 同入口 / A32 | Boss | 29 / 207 | 7 / 0 | 10 / 13 / 75 / 21 | 165 / 216 | 158 / 96 / 1 | 0 |
| 12I Natural 开发 / O96 | 普通 | 40 / 103 | 0 / 0 | 0 / 0 / 0 / 0 | 94 / 128 | 71 / 22 / 0 | 0 |
| 12I Natural 开发 / O96 | 精英 | 10 / 41 | 0 / 0 | 0 / 0 / 0 / 0 | 37 / 41 | 30 / 17 / 0 | 0 |
| 12I Natural 开发 / O96 | Boss | 7 / 52 | 2 / 1 | 0 / 0 / 0 / 6 | 42 / 57 | 39 / 24 / 1 | 0 |
| 12I Natural 开发 / A32 | 普通 | 40 / 104 | 0 / 0 | 0 / 0 / 0 / 0 | 97 / 132 | 72 / 22 / 0 | 0 |
| 12I Natural 开发 / A32 | 精英 | 10 / 40 | 0 / 0 | 0 / 0 / 0 / 0 | 36 / 40 | 30 / 17 / 0 | 0 |
| 12I Natural 开发 / A32 | Boss | 7 / 48 | 1 / 1 | 0 / 0 / 0 / 6 | 39 / 53 | 37 / 23 / 1 | 0 |

合计 1,232 场账本记录、4,368 个 C。所有 C 均为 `PlayerTurnStart`，必需字段和卡事实引用通过。5,618 个活敌均有当前意图，5,584 个有上一意图，原始 move ID 保存量为 0。另有 2,003 个 HP 归零仍占槽的实例。样本中有顶 94、有保留 88、有弃牌 4,368、有消耗区 3,526，未遇非空底区或待选，不能据此断言它们在全库不存在。费用差只统计 `base_cost>=0`，避免把状态牌的负费哨兵误作动态减费。“≥5/10/20”为现有抽牌区大小，未证明正常额度或钩子安全。四轮只看当前抽牌池会漏掉大量洗入情形，12J O96 样本的 ≥20 仅 1/354。旧 `simple_draw` 在困难抽样均为 0，该数值对应旧白名单，新方案的可恢复比例有待测量。[只读抽样脚本](../tools/audit_temporal_c.py) · [旧白名单](../engine/CombatValue/encode.py)

### 3.3 兼容性与低成本补救

| 资产组 | 归档库存及续策 | 建议使用 |
| --- | --- | --- |
| 12A、12A.1 | 12A 训练库存 903,322 个已决 C，旧 C 与 12A.1 同前缀用 862,588 个 C，涵盖普通、精英和 Boss。续策是 U5313 | 静态基础特征可读。经过修正或掩码后才能使用置顶时间特征。适合作为独立预训练或对照，不能贴成 O96 标签 |
| 12H、J-A | A32 普通 131,731、精英 35,582、Boss 55,052 个 C。J-A 使用最后两类 | 原始卡表和 C 可直接编码。普通可留作独立 A32 语料，继续处理来源世界重叠 |
| 12J J-B 与同入口对照 | O96 精英 32,923、Boss 57,888。A32 精英 32,791、Boss 56,967。均为旧 C 引导的续策 | 优先 O96 单独试验。A32 同入口有独立标签，实际到达的 C 和轨迹数量不同，不能按逐 C 行号拼接。当前没有该新来源的普通训练组 |
| 12I Natural 和 Hard 开发 | A32、O96 等策略各保留原 C。Natural 账本需要入口面板补 deck | 按面板、预算和房间独立保留。用于已有开发诊断和普通护栏，不并入训练 |
| 12A.1、12I、12J 的条件候选与五场复盘 | 候选可能来自不同生成器，继续策略、抽样条件、真实未来标签数不同 | 可以重新评分和核验合法输入。保留在诊断或独立对照。五场只作为长期机制回归 |

首发建议做只读的版本化解码器，将公开 C 转为独立特征副本，键用资产指纹、房间/物理步、公开编码版本和正常参考合同。缺字段先计覆盖和原因，再按预计信息收益恢复小批原生前缀，用当步公开探针比对历史可重建项。对相位冲突或复杂启动保存掩码，能恢复时缓存公开字段。禁止把实际下一帧手牌、后续意图、真实牌序或未来 RNG 当补齐依据。[12A 库存与训练口径](m1-rep-12a-results.md) · [12I 库存](../experiments/m1-rep-12i-hard/inventory.json) · [12J 各续策生产](m1-rep-12j-hard-learn-results.md#经验生产与身份)

## 4. 敌人四窗口的公共提取

### 4.1 时间与 schema

`enemy_turn_end` 完成敌方结算、到期/死亡检查，再更新下一轮的意图。C 是 `start_player_turn` 入口的 `-12` tap，位于玩家启动重置、钩子和抽牌之前。后面的 `engine_resume_draw` tap 具有实际抽牌请求，不能混作 C。因而 t=1 是从 C 开始下一次玩家行动及随后的敌方结算。已公开的下一轮重击允许在该轮玩家窗口先行动，重击截止口径应包含这一窗口。若某场出现额外玩家窗口等偏离常规时序的规则，单独标记对应敌方结算的有效性。[原生战斗循环](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-core/src/combat_loop.rs) · [冻结 C 收集器](../../sts2-assets/engine-builds/infra-fast-1/first/compact-source/rep12f-v1/src/bin/collect.rs)

建议公开 sidecar 自带 `public_schema, game_version, ascension, dread, timestamp_kind`。每个敌人保留公共槽、角色、`alive`、现有属性，模板与条件事件为定长可向量化的字段加独立可变长明细。未知负载在序列中有 mask，数值零保留作有效真零。

| 数据层 | 建议字段 |
| --- | --- |
| 当前事实 | `slot, kind, role, alive, hp, max_hp, block, powers, current_intents, preview_per_hit, hits, previous_kind, consecutive` |
| 单窗口基准 | `t, enemy_act_valid, template_id, phase_status, action_tags, base_per_hit, hits, preview_per_hit, block_delta, heal, self_power, player_power, status_card, target_zone, quantity`。基准强度和当前预览分列，字段各自注明有效性和来源 |
| 条件事件 | `event_type, armed, threshold, comparator, applies_after, trigger_side, target_role, replacement_move, offset_after_trigger, spawn_kind/count/hp_support, severity_formula`。若不能求出发生概率则只给触发条件和支持域 |
| 置信与适用范围 | `observed / exact_rule / conditional / ambiguous / unsupported`，另有逐字段有效性、`survives_until_window` 等参考条件。歧义可保留多个公开相位候选，起步可直接掩去不可确定的逐轮值 |

模板读取冻结的 `create_*_ai`、难度缩放和实际 `effect`，后继图只用于公开可证的相位。现行 `public.rs` 下面的 AI 列表只在当前首意图匹配实际可见意图时提供同一动作的标签。新编码不直接抄内部 `current_move_id` 或内核 RNG。只有从公开动作规则、可见历史或已验证公共计数唯一可定才保留。识别不到模板时仍可使用当前聚合、当前意图和长期读出。原生 `effective_intent_damage` 已跑入攻防修正预览，可能含力量、虚弱、易伤等。它是未扣格挡的当帧预览。预测将来保留基础值/段数和条件修饰，不能再对当前预览重复乘易伤，亦不能将它当作实际 HP 损失。[原生公开字段](../../sts2-assets/engine-builds/infra-fast-1/first/compact-source/rep12f-v1/src/public.rs) · [意图伤害实现](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-core/src/combat_loop.rs)

### 4.2 五种遭遇覆盖

前两列为源码推导，最后一列是已归档十条路线的独立当前 C 观察，未将实际后继写入输入。A10 所列数字为行动基础量，当前读数可能包含状态与难度修正。五组 C 合计 69 个，其中同一物理前缀可重复出现。

| 遭遇 | 可展开的基准和语义 | 条件 / 真未知与所需 mask | 既有 C 观察 |
| --- | --- | --- | --- |
| 墨影幻灵 | `INK_BLOT` 8×1 → `INKY_LANCE` 7×2 → `DISMEMBER` 30×1、三伤口入弃牌 → `PREPARE` 自身 +2 力量（本冻结模式）→ 循环。四个可见标签组合各不相同。未被打断且仍存活时，四窗口可按相位展开 | 敌存活、伤害修正、未来力量变化与污染影响均为条件。滑溜层数直接可见，机制是正 HP 损失触发逐击限 1/消耗层数，不能当全局减伤或固定需几轮。重击窗口包含该轮玩家可行动机会 | 19 C，覆盖四种可见签名 |
| 鬼祟珊瑚群 | `ZOOM` 16×1 → `ZOOM_2` 16×1 → `INERTIA` 11×1、加 4 力量 → `PIERCING_STABS` 8×2 → 循环。硬化外壳 20，剩余上限是 `max(0, amount−counter)`，双方开轮重置 counter | 两个 Zoom 当前标签相同，`previous_intent` 和 `consecutive` 可提供约束，只有在未跳相位和证据唯一时才编号。对本方下一行动窗口可用已验证的重置规则，当前帧 counter 本身未保存。 `ceil(HP/20)` 仅在上限持续、正常受该伤害规则时给最早窗口下界 | 9 C，5 个仅有 Attack 标签，需相位消歧 |
| 骇鳗 | 基准 `CRASH` 18×1 ↔ `Thrash` 4×3、给自身活力 6。带 `Shriek` 时阈值读该层数（诊断为 75）。正的未格挡伤害结算后 HP ≤ 阈值，消耗一次资格，当场取消原行动并切到眩晕，执行后再 `Terror` 给玩家易伤 99，再回 Crash | 触发事件可精确表达。未来触发窗口和是否当场死亡由接下来行动决定。若当前已公开眩晕/恐惧，再从可见阶段续推。未发生时同时给未触发的循环与条件分支，不指定触发概率或把 t=1 当前攻击当必然落地 | 10 C，有普通、多段成长与 Debuff。已记录的人类关键根解释机制触发 |
| 瀑布巨兽 | `PRESSURIZE` → `STOMP`（16×1、弱化 1）→ `RAM`（11×1）→ `SIPHON`（治疗 15）→ `PRESSURE_GUN`（23×1 起，每次发射后 +5）→ `PRESSURE_UP`（14×1）→ Stomp。蒸汽首次 +20，其后常规动作 +3（本模式） | 多个行动同为 Attack+Buff。开局顺序、可认证公开前缀或等价计数可定相位和枪增量，只有当前预览时不应倒算。普通血条归零且携带有效蒸汽层数时立即强制 `ABOUT_TO_BLOW` 眩晕，捕获蒸汽量生成下一 `EXPLODE` 的单次临终攻击。相位切换时间由玩家行为决定，`999999999` 是原生阶段哨兵，不能当正常血量。已公开 DeathBlow 可用当前预览，终结后不继续展开攻击 | 21 C，有 11 个仅 Attack+Buff 标签、2 个已公开 DeathBlow |
| 异蛙寄生虫 | 主体仍活时 `INFECT`（三感染入弃牌）↔ `LASH`（5×4）。`Infested(4)` 在主体死亡后生成四虫，在玩家侧受到致死伤害时立刻展示出生眩晕。敌方侧触发时依规则错开一个敌方行动。已出现的扭动虫按出生槽从咬/蠕动开局，再交替，蠕动给自身 +2 力量、加一感染 | 生成是条件事件，公共 A10 HP 支持范围 18–22，未验证联合分布与每次随机调用。不得把实际未来四个 HP、槽上未来个体或揭晓后行动当输入。生成后立即以已公开 roster 重新评估，死亡本体保留槽但排除于活敌融合 | 10 C，同时覆盖主体与已经生成且可见的扭动虫。现有病例已定位屏障，不能断言 RNG 只来自 HP |

[墨影幻灵及异蛙实现](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/monsters/act1_overgrowth.rs) · [珊瑚、骇鳗及瀑布实现](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/monsters/act1_underdocks.rs) · [扭动虫](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/monsters/shared.rs) · [难度缩放](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/ascension_scaling.rs) · [原生伤害和阶段钩子](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-core/src/hooks.rs) · [五场原生实录](../experiments/m1-rep-12j-hard-learn/review/diagnosis.md)

显示与训练输入要分别验证。跃跃欲试在 v0.113.0 的实际格挡为固定 15（升级 20），并影响手牌攻击费用，旧本地化写的力量格挡属于旧版本。Nimble 加格挡，癫狂之触改实例费用，原始字段分别位于 `enchantments` 和 `cost_modifiers`。C 保留当帧数值和可认的修正标志，首发不硬写一个将来的费用。[卡牌版本分支](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/expect_a_fight.rs) · [附魔效果](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/enchantments.rs) · [人工复盘纪要](m1-rep-12j-human-review.md)

## 5. 时间资源与可计算范围

### 5.1 一阶正常抽牌

以可证明的有效正常抽牌额度 `d_s` 为起点。干净开轮可取 `min(draw_request, 10−pre_draw_hand)`，非负裁剪。保留牌按进入抽牌时的实际公开资格，若开轮有可改变牌区、额度或结束战斗的钩子，先证明其无影响或给原因 mask。首版静态参考只在常规玩家窗口上计。记 `D_t=Σ d_s`，当前抽牌为按顺序的顶区 A、未知中段 B、已知尾段 C（尾段按进入时的抽取顺序）。令 `a,b,c` 对应三个区大小。

| 区间 | 初次抽到的累计边际 |
| --- | --- |
| 已知顶第 i 张 | `1[D_t≥i]`，i 从 1 起 |
| 未知中段单实例（b>0） | `clamp(D_t−a,0,b)/b`，参考条件是均匀无放回 |
| 已知底第 i 张 | `1[D_t≥a+b+i]` |
| 原弃牌区单实例（d>0） | 仅在本次洗牌成员和洗牌规则均已知时，`clamp(D_t−a−b−c,0,d)/d`。适用于同一开轮耗尽当前抽牌并洗入已知弃牌的无钩子情况，以及明确固定池的静态参考 |
| 当前保留手牌 | 初始资源 `M0`，记录可用和保留标志。新抽 step 不计，累计可选择包含 `M0`，不会推定它以后仍留手或已合法打出 |
| 消耗、打出区与永久 deck | 正常抽取域外。已知能被恢复或返回的牌以独立机制事件表达。旧全局通路继续读永久构筑和其他公共实体 |

`a_j(t)=F_j(t)−F_j(t−1)`，两端有效才给差。 `M_step(t)=Σ a_j(t) v_j k_j^T`，逐轮累加得 `M_cum(t)`，初始可用另加 `M0`。同一次编码生成每实例 K/V，候选内用已知顶底的前缀和、未知袋的共享系数、可证洗入池的分组贡献。代数恒等在定义域内成立。当前还在手里和下一张会抽到是两个不同概念。

建议 `M_global` 只对 C 中独立的现存可循环战斗卡实例（手、抽、弃）累加一次，不乘 F。玩法中持续生效的能力、药水、遗物用共享 p 或独立资源通道，消耗和打出区仅作上下文。永久牌清单留在旧 p，避免永久 deck 与战斗实例重复计入。任何资源矩阵都是该 Query 的读取统计。能量、目标、不可打出、动态费用、保留、先用后抽、重复打出和组合约束仍要另行表达，F 不给实际可执行次数。

### 5.2 精确、参考近似与未知

- **精确参考。** 使用已校验的顶底/多重集，在额度、手牌上限、两次开轮之间的相关牌区移动和洗牌成员都明确时按上式计算。十张未知、两轮各抽五张给各实例 `F(1)=1/2,F(2)=1`。两个指定实例同一次从 N 张未知里抽 n 张均出现的概率是 `n(n−1)/(N(N−1))`，通常不同于边缘概率乘积。若同一牌种 k 张，至少一张概率为 `1−C(N−k,n)/C(N,n)`。一阶读取不提供通用联合分布或合法斩杀可达性。
- **实际常规清手也可能改变洗牌。** 前轮已抽的牌可能进入弃牌或保留，敌方能加入状态牌，后续洗入时分母和成员随路径改变。第一版可给进入该未知洗牌前的已证窗口及有效的部分统计，复杂后的参考采用显式 `static_only`，不要把上述原弃牌公式直接外推。守住有效窗口共同复制给 T0/T1。
- **复杂原因。** `NoDraw`、抽牌修正遗物或能力、回合开始自动打出、保留上限、PerfectFit 改洗牌、Stratagem 选择、额外抽牌、主动置顶/置底、牌区污染、造牌、消耗和循环再抽分别留原因位。普通抽牌参考可合法忽略玩家主动干预，但须记录适用条件。实际未来可得性留未知。终局只返回原生值。
- **低成本核验路径。** 离线白名单用于大多数迁移，边界易混的样本用 C 上原生启动探针裁到 `engine_resume_draw` 之前。冻结 `future.rs::probe_packet` 已展示如何克隆 C、替换随机流、用公开信念并在随机/选择处止步，可复用启动截断和抽牌配额核验思路。其分组报告有限且标 `approx`，其中单牌试探及假设动作分支不成为 T0/T1 的输入，也无需逐候选运行完整探针。线上路径稳定后可只输出只读 sidecar。涉及读取私有状态的字段必须先证明公开等价。

**实测。** 独立探针用精确分数与穷举静态小池对照 100 个实例×时间窗，覆盖已知顶底、空池、均匀中段、固定弃牌洗入、额度耗完以及 0 抽窗。十张牌例通过。四张牌的二抽对照也验证了相同单牌边际 1/2 可以对应 1/6 或 1/2 的两牌共现概率。它验证公式及逐步累计恒等，未验证任意原生洗牌钩子，也未实际恢复任何新区分世界。[探针](../tools/probe_temporal_c.py) · [冻结下一轮诊断实现](../../sts2-assets/engine-builds/infra-fast-1/first/compact-source/rep12f-v1/src/bin/future.rs) · [原生上限与置顶置底](../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-core/src/cards.rs)

## 6. 网络、性能与接入

### 6.1 12A.1 实际结果（归档）

在提交 `0b9ead6` 的实现中，旧网络的玩家组汇总回写给每个实体 `players=self.player(local)`。新网以每个敌人及敌群摘要生成单头 16 维 Q，对所有玩家组实体做掩码点积并经 Softmax，读取 40 维 V。每个敌人的旧 readout 中，玩家全局 p 的位置换成该 context。末端 head 仍直接读 p。它没有时间区分、step/cum、结构化未来行动或共享递推，且读域包含永久 deck 和活动牌区。参数 154,673→158,265。两网用 862,588 个同源 U5313 C 从头训练，正式可比选点均 20,736 步，batch 128，累计呈现 2,654,208 次。12A.1 的旧下一轮显式概率只覆盖训练 C 的 25,392（2.9%）。[历史实现](../engine/OpenCombatSearch/cross_value.py) · [正式实验及 CPU 测量](m1-rep-12a1-results.md)

| 历史度量 | 旧 C | 12A.1 交叉读取 |
| --- | ---: | ---: |
| REP-12A 开发集 MAE（等步） | 4.426 | 4.503 |
| 独立自然 6,055 C 的 MAE（等步） | 4.447 | 4.612 |
| 非终候选对差 MAE / 排序准确率 | 2.911 / 87.8% | 2.882 / 88.0% |
| 同为开放搜索，32 次转移上限，1,877 战 | 基线 | −0.067 HP，95% [−0.198,+0.063] |
| 单线程 CPU，批 8 / 55 个填充实体 / 2 槽，模型前向 | 1.157 ms | 1.591 ms |

候选对使用同一物理世界单次 U5313 续战标签，候选差 MAE 改善小，部署净战损收益未确认。它是简单双侧上下文及逐敌读取的直接历史对照，不能当作时间结构的对照。12J J-B 独立 Hard +0.670 HP/场也应作为冻结能力参考，来源和续策分布保持可追溯。[原始统计](../experiments/m1-rep-12a1/formal-2-ranking.json) · [历史实战](../experiments/m1-rep-12a1/formal-2-outcomes.json) · [12J 确认结果](m1-rep-12j-hard-learn-results.md#独立能力确认)

### 6.2 T0/T1 工程建议（估计，待冻结）

| 模块 | 首发建议 |
| --- | --- |
| 旧辅助宽度及双侧交互 | 保留原 40 维编码、同组池与 p 和旧读出。K/V 接每个真实卡实例的 `self.player(local)`，敌方先把自己的 Power 行归到该敌人，另以一层 `80→40` 将活敌全局摘要写回各敌人。新路使用 `hp>0` 加真实槽 mask，旧路径逐字保留原行为 |
| 共享 K/V/Q | 4 头、每头 `d_k=d_v=8`，K/V 各 `40→32`。Q 用 `[增强敌40, p40, 机制24, 时间8]→48→32`。固定早期尺度 `1/sqrt(8)` 或同量级有界缩放，记录各头范数与数量变化。无 Softmax 或实体数量归一化，实例数量仍可见。暂建议共享 t=1…4 及全局 Q |
| 机制窗口兼容 | Query 接收 `time_index, window_kind, start/end, applicability_mask`。首发只开固定逐轮和全局。将来可把同一套 step/cum 在公共截止窗口索引出来。选窗口必须来自公开规则，无学习型自选时间，也无隐藏分支或未来 Query 反馈 |
| 同窗口多敌融合 | 每敌的 step/cum 拼接为 64 维，保留所有 t 和全局 32 维原始读出。以共享 `176→40` 处理该敌、机制、时间和 p 后对活槽求和得到 `r_t`。先保留各敌读出再逐敌应用最终共享 MLP，输入包括有序 `r_1…r_4`、该敌原始时序读出、全局读出、敌表示和 p，最后池化贡献。按真实实体/槽分桶无需硬截到 5 槽 |
| T0 | 共享最终 `528→64→1` 聚合分支以残差加到原始 `L_old`。估计 208.6k 参数（旧基础 154,673，新增约 54k）。既检验新输入和读取，又保留旧头直通 |
| T1 | 共用 T0 的全部输入和特征路径。共享战场状态 40 维，`m0=[p,e_sum]→40`，共享 `g=[m,r_t,p]→40→40` 残差更新。拼入全部 `m1…m4` 给原直接融合头，Q 不依赖 m。估计 228.5k 参数，四步共有约 25.6k MAC，另加初始化约 3.2k、最后读出每敌约 10.2k MAC |
| 初始化和对照 | 复制旧路径每个参数，新增权重用共同固定种子。末端新增标量头零初始化或明确零门。用完全关闭新路的显式旁路验收旧评分及平局位级一致。预期零头初始化的首步梯度较集中，后续记录分支梯度。T1 相对同种子的 T0 可通过递推输入零列实现参数对应。正式公平对比的冻结起点需用户另定。优先在同 O96 标签下同时从旧 C 起步，冻结 J-B 独立旁路比较，并可设一个只用新 schema 的旧式聚合消融 |
| 接入 | 第一个原型先做 CPU FP32 PyTorch 与单菜单 `ExactScore` 参考，独立 `schema/arch/version + state_dict + dtype + SHA-256`，在线与离线共用公开编码。复用 FAST-1 紧凑公开候选和原返回格式，侧路接 `W=HP−L`，终局、死亡候选资格、原顺序、平局和参考回退沿用。按候选数、实体数、活敌槽形状做批量诊断，记录最大误差、菜单翻转和实际耗时后才考虑部署批次。要接 Rust 权重导出，另设架构头和小端 FP32 张量，逐层黄金张量、分数和排序核验后再接。现有 scorer 为 Python，现阶段没有可复用的同架构原生推理实现 |

参数估算按表内密集层与小型时间 embedding，不包括未来词表扩展、额外机制维度或额外归一化。原模型编码/聚合和新通路可共用中间张量。残局特殊状态、尸体槽、全空组和不同候选填充量须加入端到端对照。建议导出和改 score 的实验在独立模块进行，旧 C/J-B 的原模型和协议作冻结基线。[旧网络](../engine/CombatValue/train.py) · [编码](../engine/CombatValue/encode.py) · [ExactScore](../engine/ComboNight/exact_score.py) · [CPU 加载部署](../engine/BoundaryProbe/runtime.py) · [紧凑评分与部署选择](../engine/InfraFast1/pipeline.py)

### 6.3 逐实体与分组矩阵（本轮实测及算量）

设 H 为头数，N 为实际资源实体数，E 为敌数，T=4。共享相同 Q 的 step/cum 时，逐实体点积与归并约 `H*N*E*((T+1)*d_k+(2T+1)*d_v)` MAC。矩阵方案的外积/读出主项约 `H*(N*d_k*d_v+E*(2T+1)*d_k*d_v)`，还须加牌区归约、位置前缀和、构造矩阵和访存。N=24、E=3 的主项为 32,256 对 13,056 MAC，节省的算量未必抵消小型矩阵的张量调度和构造成本。

两次独立进程的单线程 CPU 测量，i5-13500H，PyTorch 2.12.0+cpu，FP32。每种核至少 0.18 秒，表中范围为两次进程内中位数。输入为合成的 4 头 8×8、4 窗口加全局，提前供给组权重和 Q/K/V。逐实体共享 qK，矩阵项计入 6 个组的构造。这个试验不包含编码、投影、递推、通信、完整搜索或完整网络，不用于推算实战加速。

| C 批量 | 每 C 实体 | 敌数 | 逐实体 µs/批 | 组矩阵 µs/批 | 最大绝对核差 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 16 | 1 | 66.85–71.74 | 65.86–65.95 | 1.49e−8 |
| 8 | 20 | 1 | 79.04–79.62 | 197.99–214.63 | 5.96e−8 |
| 24 | 24 | 3 | 187.09–192.57 | 699.38–702.54 | 5.96e−8 |
| 8 | 48 | 5 | 128.07–134.67 | 447.55–453.69 | 8.94e−8 |

首发先用简单逐实体读出，资源组矩阵保留相同公式与接口。将来需要比较融合归约或更高 Q/N 下的矩阵路径，单独测构造和读取。该样本只给观测误差，合批 FP32 可能改变近似平局，部署资格仍依原菜单核验。[独立 CPU 与算术探针](../tools/probe_temporal_c.py) · [FAST-1 近似平局与性能基线](m1-infra-fast-1-results.md)

## 7. 未决事项和建议的下一阶段合同

1. **冻结 schema 和预检。** 先做同一 C 的离线与线上公共载荷对照，明确 mask 及缺失原因。报告各来源、续策、房间的 `t=1…4` 相位解出率、真实数值有效率、跨抽牌/洗牌边界率。重点补原生底牌、多张同名不同修正、C 有手牌或直接终局、开轮触发、相位冲突与生成子敌人。12A 针对非空 pin 作小规模重放检验。12J 优先复用，12I 开发保留原 split。
2. **验证公共等价。** 对相同公开根扰动真实未知牌序或未来 RNG，公开 schema、Q、F 和 C 分数逐项保持。确认不读取实际后继、完整动作带或隐藏计数进行预测。相位抽取先交付五个机制和安全的默认 mask，其他第一幕遭遇按覆盖逐步加，保留状态施加和阈值同类共享的结构化字段。未知相位匹配率、遗物计数可公开性和真实启动探针成本均未测。
3. **只实现 T0/T1 与侧路性能验收。** 同旧预算、同合法菜单、同随机屏障，以实际候选验证旧模型逐分、搜索转移、平局以及独立物理重放。核验逐实体/组矩阵数值、掩码、数量信息、多敌共享状态、旧残差初始化和 T1 无 Query 反馈。按 1、实际 O96 菜单大小以及多通道典型负载测 CPU 编码、前向、打包、菜单延迟和完整吞吐。本轮未测整网和训练显存。先用已有开发面板和五场诊断做语义验收。
4. **另行审批训练合同。** 固定已有 O96 C 与真实净战损 MSE、世界互斥、精英/Boss 采样、Natural 普通能力护栏，T0/T1 使用同输入、同时间配置、同种子和可比训练量。记录训练续策与实际部署 O96 的区别。比较冻结旧 C、J-B 与可选的新输入旧式聚合。以后若用户另行授权训练与确认，事前冻结晋级和新面板规则，报告分房间净战损、聚类区间、死亡救回/新增、计算成本。此处仍为调查建议。

复核命令均从仓库根运行。两个脚本只读，抽样校验分片哈希，CPU 选项只运行小型合成张量核。使用仓库相邻的 `sts2-assets`。

```powershell
python -X utf8 tools/audit_temporal_c.py
python -X utf8 tools/probe_temporal_c.py --cpu
git diff --check
```
