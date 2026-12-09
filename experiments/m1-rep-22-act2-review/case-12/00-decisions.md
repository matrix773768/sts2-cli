# case-12 · 决策题

每题只提供指定原生步骤的可见状态和合法选项。按顺序独立作答后，可打开对应结果页。

## 卡牌奖励 · 步 15 · 第 1 幕 F1

HP 62/80，金币 99，药水 无，11 张牌 / 2 张已升级，2 件遗物。

**当前牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、防御（`DefendIronclad`）+〔费 1，格挡字段 8〕、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕

**遗物** · 燃烧之血〔计数 0〕、涅奥的护符〔计数 0〕

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 |
| --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 |
| 1 | 凶恶（`ViciousCard`）〔费 1〕 | [凶恶](../cards.md#card-viciouscard) · Vicious (Uncommon, 1 energy, Power). | 合法 |
| 2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 |
| 跳过 | 跳过 | — | 合法 |

[查看该卡奖的结果](01-build.md#s15)

## 战斗 · 步 159 · 第 1 幕 F11

公开遭遇为 骇鳗（`TERROR_EEL_ELITE`）。

HP 25/80，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 完美打击〔费 2，伤害字段 6〕、1号 防御〔费 1，格挡字段 5〕、2号 痛击〔费 2，伤害字段 8〕、3号 进阶之灾〔费 0，基础费 -1〕、4号 上勾拳〔费 2，伤害字段 13〕、5号 防御+〔费 1，格挡字段 8〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 战斗专注〔费 0〕 ×1、防御〔费 1，格挡字段 5〕 ×2、你好世界〔费 1〕 ×1、耸肩无视〔费 1，格挡字段 8〕 ×1、打击〔费 1，伤害字段 6〕 ×4、打击+〔费 1，伤害字段 9〕 ×1、上勾拳〔费 2，伤害字段 13〕 ×1
- 弃牌堆 · 无
- 消耗堆 · 无
- 正在打出 · 无
- 玩家状态 / 遗物 · 无 / BurningBlood=None、NeowsTalisman=None、Pendulum=None、OrnamentalFan=None
- 战场药水 · 无
- 敌人 · 0号 骇鳗（`TerrorEel`） 150/150 HP，格挡 0，意图 Attack 18×1，Shriek=75
- 0号可见意图组 `["Attack"]`，最近意图 `None`。

**永久牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、防御（`DefendIronclad`）+〔费 1，格挡字段 8〕、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 ×2、你好世界（`HelloWorldCard`）〔费 1〕、战斗专注（`BattleTrance`）〔费 0〕、耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕

**遗物及计数** · 燃烧之血〔计数 0〕、涅奥的护符〔计数 0〕、摆动球〔计数 2〕、精致折扇〔计数 3〕

| 原生 ID | 此刻合法动作 |
| --- | --- |
| 0 | 完美打击〔费 2，伤害字段 6〕（手牌 0，目标 0号） |
| 1 | 防御〔费 1，格挡字段 5〕（手牌 1） |
| 2 | 痛击〔费 2，伤害字段 8〕（手牌 2，目标 0号） |
| 3 | 上勾拳〔费 2，伤害字段 13〕（手牌 4，目标 0号） |
| 4 | 防御+〔费 1，格挡字段 8〕（手牌 5） |
| 5 | 结束回合 `EndTurn` |

[查看该步战斗结果](02-combat.md#s159) · [查看搜索证据](03-search.md#s159)
