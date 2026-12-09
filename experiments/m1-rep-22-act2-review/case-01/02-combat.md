# case-01 · 最终战斗结果

第 2 幕 F31，帝皇蟹（`KAISER_CRAB_BOSS`）。真实结算为胜利，入口 87 HP，终局 28 HP。

[决策题](00-decisions.md) · [构筑](01-build.md) · [搜索](03-search.md) · [原生证据](evidence.json)

## 入战

**永久库存** · HP 87/87，金币 201，药水 无，30 张牌 / 2 张已升级，11 件遗物。

**完整牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、岿然不动（`Impervious`）+〔费 2，附魔 Imbued=1，格挡字段 40〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、熔融之拳（`MoltenFist`）〔费 1，附魔 Sharp=2，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、原始力量（`PrimalForce`）〔费 0〕、战斗专注（`BattleTrance`）〔费 0〕、杀灭（`Exterminate`）〔费 1，伤害字段 3〕、笨拙（`Clumsy`）〔原生费用 -1〕、燃烧（`Inflame`）〔费 1〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、与我一战！（`FightMe`）+〔费 2，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕

**遗物及原生计数** · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 41〕、放电异虾〔计数 0〕、烛台〔计数 0〕、草莓〔计数 0〕、烦人机关盒〔计数 0〕、双截棍〔计数 —〕

Crusher 与 Rocket 是两只独立的必杀单位。Crusher 的 Bug Sting 同时施加虚弱和脆弱，Guarded Strike 带格挡，Adapt 加力量。Rocket 使用自己的行动循环。

战斗内牌区和资源以各时点的公开板面为准。结束回合后，先列归档中的 C 边界。下一回合的真实揭晓另列。

## 玩家第 1 回合

HP 87/87，格挡 40，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 挑衅〔费 1，格挡字段 6〕、1号 剑柄打击〔费 1，伤害字段 9〕、2号 突破〔费 1，伤害字段 9〕、3号 双重打击〔费 1，伤害字段 5〕、4号 打击〔费 1，伤害字段 6〕、5号 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、痛击〔费 2，伤害字段 8〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×4、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1
- 弃牌堆 · 无
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=0
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `None`。
- 1号可见意图组 `["Attack"]`，最近意图 `None`。

<a id="s411"></a>
### 步 411 · 挑衅〔费 1，格挡字段 6〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 87 HP，格挡 40，能量 3 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1 → 我方 87 HP，格挡 46，能量 2 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、打击〔费 1，伤害字段 6〕、全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕

<a id="s412"></a>
### 步 412 · 全身撞击〔费 0，基础费 1，费用修正 `[[0,13]]`〕（手牌 4，目标 0号）

执行原生 `7` / `PlayCard { hand_idx: 4, target: Some(0) }`。

我方 87 HP，格挡 46，能量 2 · 0号 碾碎爪（`Crusher`） 219/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 87 HP，格挡 46，能量 2 · 0号 碾碎爪（`Crusher`） 150/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、打击〔费 1，伤害字段 6〕

<a id="s413"></a>
### 步 413 · 突破〔费 1，伤害字段 9〕（手牌 1）

执行原生 `2` / `PlayCard { hand_idx: 1, target: None }`。

我方 87 HP，格挡 46，能量 2 · 0号 碾碎爪（`Crusher`） 150/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 209/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 46，能量 1 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、打击〔费 1，伤害字段 6〕

<a id="s414"></a>
### 步 414 · 双重打击〔费 1，伤害字段 5〕（手牌 1，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 86 HP，格挡 46，能量 1 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 46，能量 0 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、Vulnerable=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",1]]

<a id="s415"></a>
### 步 415 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 86/87，格挡 21，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、痛击〔费 2，伤害字段 8〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×4、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=3
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Attack`。

## 玩家第 2 回合

HP 86/87，格挡 0，能量 5/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 痛击〔费 2，伤害字段 8〕、1号 防御〔费 1，格挡字段 5〕、2号 与我一战！〔费 2，伤害字段 5〕、3号 无情猛攻〔费 2，伤害字段 14〕、4号 防御〔费 1，格挡字段 5〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=3
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Attack`。

<a id="s416"></a>
### 步 416 · 无情猛攻〔费 2，伤害字段 14〕（手牌 3，目标 0号）

执行原生 `5` / `PlayCard { hand_idx: 3, target: Some(0) }`。

我方 86 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 137/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 122/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 痛击〔费 0，基础费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、与我一战！〔费 0，基础费 2，伤害字段 5〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",1],["FreeAttack",1]]

<a id="s417"></a>
### 步 417 · 与我一战！〔费 0，基础费 2，伤害字段 5〕（手牌 2，目标 0号）

执行原生 `3` / `PlayCard { hand_idx: 2, target: Some(0) }`。

我方 86 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 122/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 5×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2
- 玩家状态变化后 · [["Surrounded",1],["Strength",4]]

<a id="s418"></a>
### 步 418 · 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号）

执行原生 `1` / `PlayCard { hand_idx: 0, target: Some(1) }`。

我方 86 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 5×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 190/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 → 我方 86 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕 ×2
- 玩家状态变化后 · [["Surrounded",1],["Strength",5]]

<a id="s419"></a>
### 步 419 · 防御〔费 1，格挡字段 5〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 86 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2 → 我方 86 HP，格挡 5，能量 0 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕

<a id="s420"></a>
### 步 420 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 64/87，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×4、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=5 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=6
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1
- 0号可见意图组 `["MultiAttack","Debuff"]`，最近意图 `Attack`。
- 1号可见意图组 `["Buff"]`，最近意图 `Attack`。

## 玩家第 3 回合

HP 64/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、1号 熔融之拳〔费 1，附魔 Sharp=2，伤害字段 10〕、2号 打击〔费 1，伤害字段 6〕、3号 打击〔费 1，伤害字段 6〕、4号 原始力量〔费 0〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=5 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=6
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1
- 0号可见意图组 `["MultiAttack","Debuff"]`，最近意图 `Attack`。
- 1号可见意图组 `["Buff"]`，最近意图 `Attack`。

<a id="s421"></a>
### 步 421 · 原始力量〔费 0〕（手牌 4）

执行原生 `8` / `PlayCard { hand_idx: 4, target: None }`。

我方 64 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 64 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 巨石〔费 1，伤害字段 20〕 ×4

<a id="s422"></a>
### 步 422 · 巨石〔费 1，伤害字段 20〕（手牌 3，目标 0号）

执行原生 `6` / `PlayCard { hand_idx: 3, target: Some(0) }`。

我方 64 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 110/219 HP，格挡 0，意图 MultiAttack 12×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 64 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 85/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 巨石〔费 1，伤害字段 20〕 ×3

<a id="s423"></a>
### 步 423 · 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 64 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 85/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 64 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 60/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 巨石〔费 1，伤害字段 20〕 ×2

<a id="s424"></a>
### 步 424 · 巨石〔费 1，伤害字段 20〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 64 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 60/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 64 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 MultiAttack 8×2，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 巨石〔费 1，伤害字段 20〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",6]]

<a id="s425"></a>
### 步 425 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 54/87，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、笨拙〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、燃烧〔费 1〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=6、Weak=2、Frail=2 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=9
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3
- 0号可见意图组 `["Buff"]`，最近意图 `MultiAttack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Buff`。

## 玩家第 4 回合

HP 54/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 打击〔费 1，伤害字段 6〕、1号 与我一战！+〔费 2，伤害字段 6〕、2号 燃烧〔费 1〕、3号 愤怒〔费 0，伤害字段 6〕、4号 笨拙〔费 0，基础费 -1〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=6、Weak=2、Frail=2 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=9
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3
- 0号可见意图组 `["Buff"]`，最近意图 `MultiAttack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Buff`。

<a id="s426"></a>
### 步 426 · 与我一战！+〔费 2，伤害字段 6〕（手牌 1，目标 0号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 54 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 35/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=1、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 54 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、燃烧〔费 1〕、愤怒〔费 0，伤害字段 6〕、笨拙〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",10],["Weak",2],["Frail",2]]

<a id="s427"></a>
### 步 427 · 燃烧〔费 1〕（手牌 1）

执行原生 `2` / `PlayCard { hand_idx: 1, target: None }`。

我方 54 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 54 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕、笨拙〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",12],["Weak",2],["Frail",2]]

<a id="s428"></a>
### 步 428 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 54 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 178/209 HP，格挡 0，意图 Attack 57×1，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 54 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 165/209 HP，格挡 0，意图 Attack 38×1，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、笨拙〔费 0，基础费 -1〕

<a id="s429"></a>
### 步 429 · 打击〔费 1，伤害字段 6〕（手牌 0，目标 1号）

执行原生 `1` / `PlayCard { hand_idx: 0, target: Some(1) }`。

我方 54 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 165/209 HP，格挡 0，意图 Attack 38×1，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 54 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、Strength=2、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Attack 38×1，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 笨拙〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",13],["Weak",2],["Frail",2]]

<a id="s430"></a>
### 步 430 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 22/87，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、战斗专注〔费 0〕 ×1、防御〔费 1，格挡字段 5〕 ×2、杀灭〔费 1，伤害字段 3〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕 ×2、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4、与我一战！+〔费 2，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕 ×2
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕、笨拙〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=13、Weak=1、Frail=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=12
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Sleep"]`，最近意图 `Attack`。

## 玩家第 5 回合

HP 22/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 飞剑回旋镖〔费 1，伤害字段 3〕、1号 战斗专注〔费 0〕、2号 杀灭〔费 1，伤害字段 3〕、3号 愤怒〔费 0，伤害字段 6〕、4号 预备打击〔费 1，伤害字段 7〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 进阶之灾〔费 0，基础费 -1〕 ×1、防御〔费 1，格挡字段 5〕 ×2、打击〔费 1，伤害字段 6〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕 ×2、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×2、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4、与我一战！+〔费 2，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕 ×2
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕、笨拙〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=13、Weak=1、Frail=1 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=12
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Sleep"]`，最近意图 `Attack`。

<a id="s431"></a>
### 步 431 · 战斗专注〔费 0〕（手牌 1）

执行原生 `1` / `PlayCard { hand_idx: 1, target: None }`。

我方 22 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 22 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、杀灭〔费 1，伤害字段 3〕、愤怒〔费 0，伤害字段 6〕、预备打击〔费 1，伤害字段 7〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",13],["Weak",1],["Frail",1],["NoDraw",1]]

<a id="s432"></a>
### 步 432 · 预备打击〔费 1，伤害字段 7〕（手牌 3，目标 1号）

执行原生 `5` / `PlayCard { hand_idx: 3, target: Some(1) }`。

我方 22 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 152/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 22 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 137/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、杀灭〔费 1，伤害字段 3〕、愤怒〔费 0，伤害字段 6〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",16],["Weak",1],["Frail",1],["NoDraw",1],["SetupStrike",3]]

<a id="s433"></a>
### 步 433 · 杀灭〔费 1，伤害字段 3〕（手牌 1）

执行原生 `1` / `PlayCard { hand_idx: 1, target: None }`。

我方 22 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 17/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 137/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=3 → 我方 22 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 71，意图 Sleep，BackAttackRight=1、Strength=9。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、愤怒〔费 0，伤害字段 6〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕

<a id="s434"></a>
### 步 434 · 飞剑回旋镖〔费 1，伤害字段 3〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 22 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 71，意图 Sleep，BackAttackRight=1、Strength=9 → 我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 29，意图 Sleep，BackAttackRight=1、Strength=9。

- 执行后手牌 · 愤怒〔费 0，伤害字段 6〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",17],["Weak",1],["Frail",1],["NoDraw",1],["SetupStrike",3]]

<a id="s435"></a>
### 步 435 · 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 1号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(1) }`。

我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 29，意图 Sleep，BackAttackRight=1、Strength=9 → 我方 22 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 12，意图 Sleep，BackAttackRight=1、Strength=9。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、进阶之灾〔费 0，基础费 -1〕

<a id="s436"></a>
### 步 436 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 22/87，格挡 6，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 防御〔费 1，格挡字段 5〕 ×1
- 弃牌堆 · 挑衅〔费 1，格挡字段 6〕、全身撞击〔费 1〕、突破〔费 1，伤害字段 9〕、双重打击〔费 1，伤害字段 5〕、剑柄打击〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕 ×3、无情猛攻〔费 2，伤害字段 14〕、与我一战！〔费 2，伤害字段 5〕、痛击〔费 2，伤害字段 8〕、防御〔费 1，格挡字段 5〕 ×3、原始力量〔费 0〕、巨石〔费 1，伤害字段 20〕 ×4、与我一战！+〔费 2，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕 ×4、战斗专注〔费 0〕、预备打击〔费 1，伤害字段 7〕、杀灭〔费 1，伤害字段 3〕、飞剑回旋镖〔费 1，伤害字段 3〕
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕、笨拙〔费 0，基础费 -1〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=14 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=16
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Attack"]`，最近意图 `Sleep`。

## 玩家第 6 回合

HP 22/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 防御〔费 1，格挡字段 5〕、1号 愤怒〔费 0，伤害字段 6〕、2号 愤怒〔费 0，伤害字段 6〕、3号 杀灭〔费 1，伤害字段 3〕、4号 巨石〔费 1，伤害字段 20〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、痛击〔费 2，伤害字段 8〕 ×1、战斗专注〔费 0〕 ×1、全身撞击〔费 1〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×3、与我一战！〔费 2，伤害字段 5〕 ×1、与我一战！+〔费 2，伤害字段 6〕 ×1、巨石〔费 1，伤害字段 20〕 ×3、剑柄打击〔费 1，伤害字段 9〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、挑衅〔费 1，格挡字段 6〕 ×1、双重打击〔费 1，伤害字段 5〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1
- 弃牌堆 · 无
- 消耗堆 · 岿然不动+〔费 2，附魔 Imbued=1，格挡字段 40〕、笨拙〔费 0，基础费 -1〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=14 / BurningBlood=None、ArcaneScroll=None、Shuriken=None、PotionBelt=None、Orichalcum=None、TuningFork=None、ElectricShrymp=None、Candelabra=None、Strawberry=None、VexingPuzzlebox=None、Nunchaku=16
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Attack"]`，最近意图 `Sleep`。

<a id="s437"></a>
### 步 437 · 杀灭〔费 1，伤害字段 3〕（手牌 3）

执行原生 `3` / `PlayCard { hand_idx: 3, target: None }`。

我方 22 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 109/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 → 我方 22 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 41/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕、愤怒〔费 0，伤害字段 6〕 ×2、巨石〔费 1，伤害字段 20〕

<a id="s438"></a>
### 步 438 · 巨石〔费 1，伤害字段 20〕（手牌 3，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 3, target: Some(1) }`。

我方 22 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 41/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9 → 我方 22 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 0/219 HP，格挡 0，意图 Attack 28×1，BackAttackLeft=1、CrabRage=1、Strength=5、1号 火箭（`Rocket`） 7/209 HP，格挡 0，意图 Attack 13×1，BackAttackRight=1、Strength=9。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕、愤怒〔费 0，伤害字段 6〕 ×2

<a id="s439"></a>
### 步 439 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号）

执行原生 `1` / `PlayCard { hand_idx: 1, target: Some(1) }`。

原生胜利结算，28 HP。

## 终局对账

真实胜利 · 28 HP · 主动耗药 0。
永久库存 · HP 28/87，金币 201，药水 无，30 张牌 / 2 张已升级，11 件遗物。
遗物及复活计数 · 燃烧之血〔计数 0〕、奥术卷轴〔计数 0〕、手里剑〔计数 0〕、药水腰带〔计数 0〕、奥利哈钢〔计数 0〕、音叉〔计数 46〕、放电异虾〔计数 0〕、烛台〔计数 0〕、草莓〔计数 0〕、烦人机关盒〔计数 0〕、双截棍〔计数 19〕。
