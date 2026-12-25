# 第一幕普通遭遇调查

版本固定 V0_113_0。源码路径均相对资产 combat-por-2/run01/build/guarded/simulation/crates。open.json 按文件保存版本指纹。

## 分母与抽样

- [pool4.py](../../experiments/combat-optimal-4/pool4.py) 分别读取 sts2-core/src/run_room_gen.rs 的 ACT1、ACT1_UNDERDOCKS 和 sts2-content/src/encounters/act1_overgrowth.rs、act1_underdocks.rs。Monster 且 weak 为假的生成行须与 Normal 注册逐区同集。Overgrowth 12，Underdocks 10，共 22，重复、不可达、单边缺口均 0。弱池只进入前缀，精英、Boss 和事件走独立列表。regular 从新袋无放回挑选，沿用上一场的同名及标签限制与回退，V113 的标签调整不会把弱版收入普通池。这里枚举给定遭遇的条件分布，不推断自然到达频率。
- [ROSTER.csv](ROSTER.csv) 有 93 行有序编队或轮转。含盗匪五取三的 60 排列、Flyconid 两种同伴、普通史莱姆两种小怪顺序、Strangler 七种同伴组合、Slug 和 Rat 各三相轮转。Slug 的三只依次持有共同起点加槽号模三的动作，Rat 类似。Nibbit、Seapunk 的弱版是其他遭遇。Calcified Cultist 等跨编队共享角色，不能合并遭遇值。
- [survey4.py](../../experiments/combat-optimal-4/survey4.py) 逐槽枚举 A10 ToughEnemies 区间，见 sts2-core/src/monsters.rs 的 hp_roll_for、HP 测试向量和生成去重逻辑。对先前槽已抽到的 HP 逐项排除，余集空才回到全区间，按每步当前候选数的倒数相乘。V113 的 Axebot 例外与特殊分节体不在表内。每个编队行的 joint_probabilities 已乘编队概率，未乘后续意图概率。legal_entries 是这些 HP 行的总数，意图另列。重叠区间可能不等权。脚本逐行确认概率和及原生首帧可达。
- combat-night-20261224 的 bound-v12 只取 od1-fresh、第一幕、Normal 元数据，22/22 有覆盖。没有提取受保护供体，未用 DEEP 决策或未来信息。[NATURAL.csv](NATURAL.csv) 另取该封存 f5 的已核对矩阵，限同来源与历史 P，896 战。该面板只含已走到房间并活到入场的构筑，有药剂，指标为入场 HP 减结算 HP，允许负值。历史汇总没有牌数及回合字段，标 NA。历史 P 配置的 nshare 也不同。自然表只补充背景，不做正式配对、筛选或合并估计。
- [SURVEY.csv](SURVEY.csv) 的 44 行和 [SCREEN.csv](SCREEN.csv) 的 176 战采用指定战前 D0 和 H，各 4 个固定主种子。由原生规则发牌，入场 64/80 HP、11/12 张、无药。全部直达，死亡 3，无技术未决，保留死亡前损失。回合计已进入的玩家回合。每组首个入口展开一次完整原生动作菜单，含重复实体、目标及结束。状态按首帧与各结果的公开面板去重，reveals 计跨到下一轮的动作边，未穷举每个隐藏结果。运行时包含复位及传输，峰值为所用进程至当时高水位。这一层的数学界一律 NA。fixture 指向首帧与逐动作子帧，可用作未实现规则的最小入口。

## 选择依据和规则边界

候选锁见 [SURVEY-LOCK.json](SURVEY-LOCK.json) 和 [LOCK.json](LOCK.json)。先导中，D0 受控均损最高的是 Crawlers 54.75，其次为 Cultists 52.50、Seapunk 50.25。锁中 highest observed D0 group 表示高压力组，Seapunk 排第三。O0 双 Nibbit 42.00 为固定父锚。O1 Cubex 31.00 只需一个入口却有神器与成长。O2 Mawler 38.00 加入非独立的随机意图和易伤。O3 Seapunk 有另一区域的双槽、仪式与挡伤。对这组异构敌人已实际实现独立计时、失去一槽后的相位和格挡，而非只做成本估计。替补顺序为 Punch、Crawlers、Cultists，没有启用替补。选择未使用确认实战或边际收益。

规则原文见 sts2-content/src/monsters/act1_{overgrowth,underdocks,weak}.rs、ascension_scaling.rs 及 sts2-core/src/{monsters,combat_loop,hooks}.rs。表中 intent_rng、mechanisms、blocker、observed 分别列首动及后继、额外机制、最小缺口和实见一例。仅入选四种通过无限生命合同验证。其余 18 种维持原生 HP，未将缺字段、未验证机制或成本代理视作数学结论。未观察到四项中有玩家 HP 阈值、自伤、治疗、非胜逃离、反伤、复起、塞牌、留牌或待选动作。若这些条件改变必须重新建模。

几个会改变结论的例外如下。

- Corpse Slugs 有 3! × 3 = 18 个 HP 与相位入口，未按独立意图相乘。任一只死时，其余存活者逐只眩晕并获得 5 力量，恢复时重做原预告动作，后续死亡仍能再触发。只保留 HP 的双槽支配在此没有证明。
- Gremlin Merc 死后还有 Surprise 生成的后继生物。Living Fog 会召唤 Gas Bomb，需核对 Minion 胜负门。Rat 援军受空位、队友承诺及全场已召唤数限制。没有把清空首发当胜利。
- Fossil Stalker 的 Suck 3 按敌方攻击穿透的段数加力量，不能把等总伤看成同状态。Inklet 需维护逐击 Slippery，Shrinker 和 Vine 需分别处理伤害修正与费用。飞菇孢子的 2、3 是冷却长度，分支权重相等。Haunted Ship 和史莱姆令固定牌袋失效。
- Cubex 的独立初始格挡辅助函数有 13 点配置，但所冻结实战入口首个公开回合实见 0 点格挡。打击在此造成 6 点 HP 损失。采用该入口的逐步原生行为，不把结论外推到其他版本或入口。
