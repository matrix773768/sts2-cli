# case-02 · 最终战斗结果

第 2 幕 F31，帝皇蟹（`KAISER_CRAB_BOSS`）。真实结算为死亡，入口 95 HP，终局 0 HP。

[决策题](00-decisions.md) · [构筑](01-build.md) · [搜索](03-search.md) · [原生证据](evidence.json)

## 入战

**永久库存** · HP 95/95，金币 240，药水 0号 迅捷药水，27 张牌 / 3 张已升级，9 件遗物。

**完整牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、跃跃欲试（`ExpectAFight`）+〔费 3，附魔 Imbued=1，格挡字段 20〕、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕 ×2、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、狂怒（`RageCard`）〔费 0〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕 ×2、祭品（`Offering`）〔费 0〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕、究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕、踩踏（`Stomp`）+〔费 3，伤害字段 15〕、愤怒（`Anger`）+〔费 0，伤害字段 8〕

**遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、节日拉炮〔计数 0〕、放电异虾〔计数 0〕、芒果？？？〔计数 0〕、小血瓶？？？〔计数 0〕、锚？？？〔计数 0〕、李家华夫饼？？？〔计数 0〕、招财异鱼〔计数 0〕

Crusher 与 Rocket 是两只独立的必杀单位。Crusher 的 Bug Sting 同时施加虚弱和脆弱，Guarded Strike 带格挡，Adapt 加力量。Rocket 使用自己的行动循环。

战斗内牌区和资源以各时点的公开板面为准。结束回合后，先列归档中的 C 边界。下一回合的真实揭晓另列。

## 玩家第 1 回合

HP 95/95，格挡 24，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕、1号 踩踏+〔费 2，基础费 3，伤害字段 15，费用修正 `[[-1,8]]`〕、2号 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕、3号 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕、4号 狂怒〔费 0〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、愤怒+〔费 0，伤害字段 8〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、痛击〔费 2，伤害字段 8〕 ×1、突破〔费 1，伤害字段 9〕 ×2、防御〔费 1，格挡字段 5〕 ×4、与我一战！〔费 2，伤害字段 5〕 ×1、熔融之拳〔费 1，伤害字段 10〕 ×1、祭品〔费 0〕 ×1、完美打击〔费 2，伤害字段 6〕 ×1、劫掠〔费 1，伤害字段 6〕 ×2、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、究极打击〔费 1，伤害字段 14〕 ×1
- 弃牌堆 · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕
- 消耗堆 · 无
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 0号 迅捷药水
- 敌人 · 0号 碾碎爪（`Crusher`） 210/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `None`。
- 1号可见意图组 `["Attack"]`，最近意图 `None`。

<a id="s357"></a>
### 步 357 · 使用 迅捷药水 · `DrinkPotion { potion_slot: 0, target: None }`

执行原生 `8` / `DrinkPotion { potion_slot: 0, target: None }`。

我方 95 HP，格挡 24，能量 3 · 0号 碾碎爪（`Crusher`） 210/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1 → 我方 95 HP，格挡 24，能量 3 · 0号 碾碎爪（`Crusher`） 210/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕 ×2、踩踏+〔费 2，基础费 3，伤害字段 15，费用修正 `[[-1,8]]`〕、暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕、狂怒〔费 0〕、防御〔费 1，格挡字段 5〕 ×2、熔融之拳〔费 1，伤害字段 10〕

<a id="s358"></a>
### 步 358 · 踩踏+〔费 2，基础费 3，伤害字段 15，费用修正 `[[-1,8]]`〕（手牌 1）

执行原生 `3` / `PlayCard { hand_idx: 1, target: None }`。

我方 95 HP，格挡 24，能量 3 · 0号 碾碎爪（`Crusher`） 210/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 200/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1 → 我方 95 HP，格挡 24，能量 1 · 0号 碾碎爪（`Crusher`） 195/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕 ×2、暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕、狂怒〔费 0〕、防御〔费 1，格挡字段 5〕 ×2、熔融之拳〔费 1，伤害字段 10〕

<a id="s359"></a>
### 步 359 · 狂怒〔费 0〕（手牌 3）

执行原生 `0` / `PlayCard { hand_idx: 3, target: None }`。

我方 95 HP，格挡 24，能量 1 · 0号 碾碎爪（`Crusher`） 195/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1 → 我方 95 HP，格挡 24，能量 1 · 0号 碾碎爪（`Crusher`） 195/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕 ×2、暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕、防御〔费 1，格挡字段 5〕 ×2、熔融之拳〔费 1，伤害字段 10〕
- 玩家状态变化后 · [["Surrounded",1],["Rage",3]]

<a id="s360"></a>
### 步 360 · 暴走〔费 0，基础费 1，伤害字段 10，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 95 HP，格挡 24，能量 1 · 0号 碾碎爪（`Crusher`） 195/219 HP，格挡 0，意图 Attack 21×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 4×1，BackAttackRight=1、CrabRage=1 → 我方 95 HP，格挡 27，能量 1 · 0号 碾碎爪（`Crusher`） 185/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕 ×2、防御〔费 1，格挡字段 5〕 ×2、熔融之拳〔费 1，伤害字段 10〕

<a id="s361"></a>
### 步 361 · 熔融之拳〔费 1，伤害字段 10〕（手牌 3，目标 0号）

执行原生 `5` / `PlayCard { hand_idx: 3, target: Some(0) }`。

我方 95 HP，格挡 27，能量 1 · 0号 碾碎爪（`Crusher`） 185/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 95 HP，格挡 30，能量 0 · 0号 碾碎爪（`Crusher`） 175/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕 ×2、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆变化后 · 熔融之拳〔费 1，伤害字段 10〕

<a id="s362"></a>
### 步 362 · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 0号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 95 HP，格挡 30，能量 0 · 0号 碾碎爪（`Crusher`） 175/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 95 HP，格挡 33，能量 0 · 0号 碾碎爪（`Crusher`） 169/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕、防御〔费 1，格挡字段 5〕 ×2

<a id="s363"></a>
### 步 363 · 打击〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 95 HP，格挡 33，能量 0 · 0号 碾碎爪（`Crusher`） 169/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1 → 我方 95 HP，格挡 36，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 14×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 6×1，BackAttackRight=1、CrabRage=1。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕 ×2

<a id="s364"></a>
### 步 364 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 95/95，格挡 16，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、愤怒+〔费 0，伤害字段 8〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、痛击〔费 2，伤害字段 8〕 ×1、突破〔费 1，伤害字段 9〕 ×2、防御〔费 1，格挡字段 5〕 ×2、与我一战！〔费 2，伤害字段 5〕 ×1、祭品〔费 0〕 ×1、完美打击〔费 2，伤害字段 6〕 ×1、劫掠〔费 1，伤害字段 6〕 ×2、预备打击〔费 1，伤害字段 7〕 ×1、打击〔费 1，伤害字段 6〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、究极打击〔费 1，伤害字段 14〕 ×1
- 弃牌堆 · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、踩踏+〔费 3，伤害字段 15〕、狂怒〔费 0〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、打击〔费 1，伤害字段 6〕 ×2、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Attack`。

## 玩家第 2 回合

HP 95/95，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 痛击〔费 2，伤害字段 8〕、1号 完美打击〔费 2，伤害字段 6〕、2号 防御〔费 1，格挡字段 5〕、3号 突破〔费 1，伤害字段 9〕、4号 打击〔费 1，伤害字段 6〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、愤怒+〔费 0，伤害字段 8〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、祭品〔费 0〕 ×1、劫掠〔费 1，伤害字段 6〕 ×2、预备打击〔费 1，伤害字段 7〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、究极打击〔费 1，伤害字段 14〕 ×1
- 弃牌堆 · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、踩踏+〔费 3，伤害字段 15〕、狂怒〔费 0〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、打击〔费 1，伤害字段 6〕 ×2、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Attack`。

<a id="s365"></a>
### 步 365 · 痛击〔费 2，伤害字段 8〕（手牌 0，目标 1号）

执行原生 `1` / `PlayCard { hand_idx: 0, target: Some(1) }`。

我方 95 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 4×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 185/209 HP，格挡 0，意图 Attack 30×1，BackAttackRight=1、CrabRage=1 → 我方 95 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 177/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2。

- 执行后手牌 · 完美打击〔费 2，伤害字段 6〕、防御〔费 1，格挡字段 5〕、突破〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕

<a id="s366"></a>
### 步 366 · 防御〔费 1，格挡字段 5〕（手牌 1）

执行原生 `0` / `PlayCard { hand_idx: 1, target: None }`。

我方 95 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 177/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2 → 我方 95 HP，格挡 5，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 Attack 6×1，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 177/209 HP，格挡 0，意图 Attack 20×1，BackAttackRight=1、CrabRage=1、Vulnerable=2。

- 执行后手牌 · 完美打击〔费 2，伤害字段 6〕、突破〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕

<a id="s367"></a>
### 步 367 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 74/95，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、愤怒+〔费 0，伤害字段 8〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、祭品〔费 0〕 ×1、劫掠〔费 1，伤害字段 6〕 ×2、预备打击〔费 1，伤害字段 7〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、究极打击〔费 1，伤害字段 14〕 ×1
- 弃牌堆 · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、踩踏+〔费 3，伤害字段 15〕、狂怒〔费 0〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、打击〔费 1，伤害字段 6〕 ×3、防御〔费 1，格挡字段 5〕 ×3、痛击〔费 2，伤害字段 8〕、完美打击〔费 2，伤害字段 6〕、突破〔费 1，伤害字段 9〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 177/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1
- 0号可见意图组 `["MultiAttack","Debuff"]`，最近意图 `Attack`。
- 1号可见意图组 `["Buff"]`，最近意图 `Attack`。

## 玩家第 3 回合

HP 74/95，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 飞剑回旋镖〔费 1，伤害字段 3〕、1号 预备打击〔费 1，伤害字段 7〕、2号 愤怒+〔费 0，伤害字段 8〕、3号 与我一战！〔费 2，伤害字段 5〕、4号 防御〔费 1，格挡字段 5〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、突破〔费 1，伤害字段 9〕 ×1、祭品〔费 0〕 ×1、劫掠〔费 1，伤害字段 6〕 ×2、究极打击〔费 1，伤害字段 14〕 ×1
- 弃牌堆 · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、踩踏+〔费 3，伤害字段 15〕、狂怒〔费 0〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、打击〔费 1，伤害字段 6〕 ×3、防御〔费 1，格挡字段 5〕 ×3、痛击〔费 2，伤害字段 8〕、完美打击〔费 2，伤害字段 6〕、突破〔费 1，伤害字段 9〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 177/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1
- 0号可见意图组 `["MultiAttack","Debuff"]`，最近意图 `Attack`。
- 1号可见意图组 `["Buff"]`，最近意图 `Attack`。

<a id="s368"></a>
### 步 368 · 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 1号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 74 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 177/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 74 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 167/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、愤怒+〔费 0，伤害字段 8〕、与我一战！〔费 2，伤害字段 5〕、防御〔费 1，格挡字段 5〕
- 玩家状态变化后 · [["Surrounded",1],["SetupStrike",3],["Strength",3]]

<a id="s369"></a>
### 步 369 · 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 1号）

执行原生 `4` / `PlayCard { hand_idx: 2, target: Some(1) }`。

我方 74 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 167/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1 → 我方 74 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1、Strength=1。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、愤怒+〔费 0，伤害字段 8〕、防御〔费 1，格挡字段 5〕
- 玩家状态变化后 · [["Surrounded",1],["SetupStrike",3],["Strength",6]]

<a id="s370"></a>
### 步 370 · 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 74 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 163/219 HP，格挡 0，意图 MultiAttack 10×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1、Strength=1 → 我方 74 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 MultiAttack 7×2，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Buff，BackAttackRight=1、CrabRage=1、Vulnerable=1、Strength=1。

- 执行后手牌 · 飞剑回旋镖〔费 1，伤害字段 3〕、防御〔费 1，格挡字段 5〕

<a id="s371"></a>
### 步 371 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 60/95，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕 ×1、突破〔费 1，伤害字段 9〕 ×1、祭品〔费 0〕 ×1、劫掠〔费 1，伤害字段 6〕 ×2、究极打击〔费 1，伤害字段 14〕 ×1
- 弃牌堆 · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、踩踏+〔费 3，伤害字段 15〕、狂怒〔费 0〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、打击〔费 1，伤害字段 6〕 ×3、防御〔费 1，格挡字段 5〕 ×4、痛击〔费 2，伤害字段 8〕、完美打击〔费 2，伤害字段 6〕、突破〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、与我一战！〔费 2，伤害字段 5〕、愤怒+〔费 0，伤害字段 8〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=3、Weak=2、Frail=2 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4
- 0号可见意图组 `["Buff"]`，最近意图 `MultiAttack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Buff`。

## 玩家第 4 回合

HP 60/95，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 究极打击〔费 1，伤害字段 14〕、1号 愤怒〔费 0，伤害字段 6〕、2号 突破〔费 1，伤害字段 9〕、3号 祭品〔费 0〕、4号 劫掠〔费 1，伤害字段 6〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、劫掠〔费 1，伤害字段 6〕 ×1
- 弃牌堆 · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、踩踏+〔费 3，伤害字段 15〕、狂怒〔费 0〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、打击〔费 1，伤害字段 6〕 ×3、防御〔费 1，格挡字段 5〕 ×4、痛击〔费 2，伤害字段 8〕、完美打击〔费 2，伤害字段 6〕、突破〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、与我一战！〔费 2，伤害字段 5〕、愤怒+〔费 0，伤害字段 8〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=3、Weak=2、Frail=2 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4
- 0号可见意图组 `["Buff"]`，最近意图 `MultiAttack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Buff`。

<a id="s372"></a>
### 步 372 · 祭品〔费 0〕（手牌 3）

执行原生 `5` / `PlayCard { hand_idx: 3, target: None }`。

我方 60 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 54 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 究极打击〔费 1，伤害字段 14〕、愤怒〔费 0，伤害字段 6〕 ×2、突破〔费 1，伤害字段 9〕、劫掠〔费 1，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕
- 消耗堆变化后 · 熔融之拳〔费 1，伤害字段 10〕、祭品〔费 0〕

<a id="s373"></a>
### 步 373 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 54 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 143/209 HP，格挡 0，意图 Attack 58×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 54 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 137/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕、劫掠〔费 1，伤害字段 6〕 ×2、愤怒〔费 0，伤害字段 6〕、进阶之灾〔费 0，基础费 -1〕

<a id="s374"></a>
### 步 374 · 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 1号）

执行原生 `8` / `PlayCard { hand_idx: 4, target: Some(1) }`。

我方 54 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 137/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 54 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 131/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕、劫掠〔费 1，伤害字段 6〕 ×2、进阶之灾〔费 0，基础费 -1〕

<a id="s375"></a>
### 步 375 · 劫掠〔费 1，伤害字段 6〕（手牌 2，目标 1号）

执行原生 `4` / `PlayCard { hand_idx: 2, target: Some(1) }`。

我方 54 HP，格挡 0，能量 5 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 131/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 54 HP，格挡 0，能量 4 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 125/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕、劫掠〔费 1，伤害字段 6〕、进阶之灾〔费 0，基础费 -1〕、预备打击〔费 1，伤害字段 7〕、跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕

<a id="s376"></a>
### 步 376 · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕（手牌 5）

执行原生 `7` / `PlayCard { hand_idx: 5, target: None }`。

我方 54 HP，格挡 0，能量 4 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 125/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 54 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 125/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕、突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕、劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕、进阶之灾〔费 0，基础费 -1〕、预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕

<a id="s377"></a>
### 步 377 · 预备打击〔费 0，基础费 1，伤害字段 7，费用修正 `[[-1,8]]`〕（手牌 4，目标 1号）

执行原生 `6` / `PlayCard { hand_idx: 4, target: Some(1) }`。

我方 54 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 125/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 54 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 118/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕、突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕、劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕、进阶之灾〔费 0，基础费 -1〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",6],["Weak",2],["Frail",2],["SetupStrike",3]]

<a id="s378"></a>
### 步 378 · 究极打击〔费 0，基础费 1，伤害字段 14，费用修正 `[[-1,8]]`〕（手牌 0，目标 1号）

执行原生 `1` / `PlayCard { hand_idx: 0, target: Some(1) }`。

我方 54 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 118/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 54 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 103/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕、劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕、进阶之灾〔费 0，基础费 -1〕

<a id="s379"></a>
### 步 379 · 劫掠〔费 0，基础费 1，伤害字段 6，费用修正 `[[-1,8]]`〕（手牌 1，目标 1号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 54 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 103/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 54 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 94/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕、进阶之灾〔费 0，基础费 -1〕、突破〔费 1，伤害字段 9〕、防御〔费 1，格挡字段 5〕

<a id="s380"></a>
### 步 380 · 突破〔费 0，基础费 1，伤害字段 9，费用修正 `[[-1,8]]`〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 54 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 149/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 94/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 53 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 进阶之灾〔费 0，基础费 -1〕、突破〔费 1，伤害字段 9〕、防御〔费 1，格挡字段 5〕

<a id="s381"></a>
### 步 381 · 防御〔费 1，格挡字段 5〕（手牌 2）

执行原生 `1` / `PlayCard { hand_idx: 2, target: None }`。

我方 53 HP，格挡 15，能量 1 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 53 HP，格挡 18，能量 0 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Buff，BackAttackLeft=1、CrabRage=1、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Attack 39×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 进阶之灾〔费 0，基础费 -1〕、突破〔费 1，伤害字段 9〕

<a id="s382"></a>
### 步 382 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 32/95，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×4、愤怒+〔费 0，伤害字段 8〕 ×2、痛击〔费 2，伤害字段 8〕 ×1、防御〔费 1，格挡字段 5〕 ×3、与我一战！〔费 2，伤害字段 5〕 ×1、完美打击〔费 2，伤害字段 6〕 ×1、狂怒〔费 0〕 ×1、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕 ×1、踩踏+〔费 3，伤害字段 15〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 劫掠〔费 1，伤害字段 6〕 ×2、跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、预备打击〔费 1，伤害字段 7〕、究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕 ×2、防御〔费 1，格挡字段 5〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕、祭品〔费 0〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=3、Weak=1、Frail=1 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Sleep"]`，最近意图 `Attack`。

## 玩家第 5 回合

HP 32/95，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 踩踏+〔费 3，伤害字段 15〕、1号 愤怒〔费 0，伤害字段 6〕、2号 愤怒〔费 0，伤害字段 6〕、3号 防御〔费 1，格挡字段 5〕、4号 防御〔费 1，格挡字段 5〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、愤怒+〔费 0，伤害字段 8〕 ×2、痛击〔费 2，伤害字段 8〕 ×1、防御〔费 1，格挡字段 5〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、完美打击〔费 2，伤害字段 6〕 ×1、狂怒〔费 0〕 ×1、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 劫掠〔费 1，伤害字段 6〕 ×2、跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、预备打击〔费 1，伤害字段 7〕、究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕 ×2、防御〔费 1，格挡字段 5〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕、祭品〔费 0〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=3、Weak=1、Frail=1 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4
- 0号可见意图组 `["Attack","Defend"]`，最近意图 `Buff`。
- 1号可见意图组 `["Sleep"]`，最近意图 `Attack`。

<a id="s383"></a>
### 步 383 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 32 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 83/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 32 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 77/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 踩踏+〔费 2，基础费 3，伤害字段 15，费用修正 `[[-1,4]]`〕、愤怒〔费 0，伤害字段 6〕、防御〔费 1，格挡字段 5〕 ×2

<a id="s384"></a>
### 步 384 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号）

执行原生 `1` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 32 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 138/219 HP，格挡 0，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 77/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 32 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 132/219 HP，格挡 0，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 77/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕、防御〔费 1，格挡字段 5〕 ×2

<a id="s385"></a>
### 步 385 · 踩踏+〔费 1，基础费 3，伤害字段 15，费用修正 `[[-2,4]]`〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 32 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 132/219 HP，格挡 0，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 77/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 32 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕 ×2

<a id="s386"></a>
### 步 386 · 防御〔费 1，格挡字段 5〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 32 HP，格挡 0，能量 2 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 32 HP，格挡 3，能量 1 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕

<a id="s387"></a>
### 步 387 · 防御〔费 1，格挡字段 5〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 32 HP，格挡 3，能量 1 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 32 HP，格挡 6，能量 0 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Sleep，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 无

<a id="s388"></a>
### 步 388 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 21/95，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×2、愤怒+〔费 0，伤害字段 8〕 ×2、痛击〔费 2，伤害字段 8〕 ×1、防御〔费 1，格挡字段 5〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、完美打击〔费 2，伤害字段 6〕 ×1、狂怒〔费 0〕 ×1、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 劫掠〔费 1，伤害字段 6〕 ×2、跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、预备打击〔费 1，伤害字段 7〕、究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕 ×2、防御〔费 1，格挡字段 5〕 ×3、愤怒〔费 0，伤害字段 6〕 ×4、踩踏+〔费 3，伤害字段 15〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕、祭品〔费 0〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=3 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Sleep`。

## 玩家第 6 回合

HP 21/95，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 狂怒〔费 0〕、1号 打击〔费 1，伤害字段 6〕、2号 防御〔费 1，格挡字段 5〕、3号 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、4号 愤怒〔费 0，伤害字段 6〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、愤怒+〔费 0，伤害字段 8〕 ×2、痛击〔费 2，伤害字段 8〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、完美打击〔费 2，伤害字段 6〕 ×1、打击〔费 1，伤害字段 6〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 劫掠〔费 1，伤害字段 6〕 ×2、跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、预备打击〔费 1，伤害字段 7〕、究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕 ×2、防御〔费 1，格挡字段 5〕 ×3、愤怒〔费 0，伤害字段 6〕 ×4、踩踏+〔费 3，伤害字段 15〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕、祭品〔费 0〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=3 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Sleep`。

<a id="s389"></a>
### 步 389 · 狂怒〔费 0〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 21 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 21 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、愤怒〔费 0，伤害字段 6〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",3],["Rage",3]]

<a id="s390"></a>
### 步 390 · 防御〔费 1，格挡字段 5〕（手牌 1）

执行原生 `2` / `PlayCard { hand_idx: 1, target: None }`。

我方 21 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 21 HP，格挡 5，能量 2 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕、愤怒〔费 0，伤害字段 6〕

<a id="s391"></a>
### 步 391 · 暴走〔费 1，伤害字段 10，变量 RampageDamage=5〕（手牌 1，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 21 HP，格挡 5，能量 2 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 64/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 21 HP，格挡 8，能量 1 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 46/209 HP，格挡 0，意图 Attack 8×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、愤怒〔费 0，伤害字段 6〕

<a id="s392"></a>
### 步 392 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 1号）

执行原生 `3` / `PlayCard { hand_idx: 1, target: Some(1) }`。

我方 21 HP，格挡 8，能量 1 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 46/209 HP，格挡 0，意图 Attack 8×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 21 HP，格挡 11，能量 1 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 8×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕

<a id="s393"></a>
### 步 393 · 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 21 HP，格挡 11，能量 1 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 18，意图 Attack 25×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 8×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 21 HP，格挡 14，能量 0 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 9，意图 Attack 17×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 12×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 无

<a id="s394"></a>
### 步 394 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 6/95，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、愤怒+〔费 0，伤害字段 8〕 ×2、痛击〔费 2，伤害字段 8〕 ×1、与我一战！〔费 2，伤害字段 5〕 ×1、完美打击〔费 2，伤害字段 6〕 ×1、打击〔费 1，伤害字段 6〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕 ×1
- 弃牌堆 · 劫掠〔费 1，伤害字段 6〕 ×2、跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、预备打击〔费 1，伤害字段 7〕、究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕 ×2、防御〔费 1，格挡字段 5〕 ×4、愤怒〔费 0，伤害字段 6〕 ×6、踩踏+〔费 3，伤害字段 15〕、狂怒〔费 0〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=10〕、打击〔费 1，伤害字段 6〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕、祭品〔费 0〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=3 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Attack`。

## 玩家第 7 回合

HP 6/95，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 打击〔费 1，伤害字段 6〕、1号 愤怒+〔费 0，伤害字段 8〕、2号 打击〔费 1，伤害字段 6〕、3号 与我一战！〔费 2，伤害字段 5〕、4号 飞剑回旋镖〔费 1，伤害字段 3〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、愤怒+〔费 0，伤害字段 8〕 ×1、痛击〔费 2，伤害字段 8〕 ×1、完美打击〔费 2，伤害字段 6〕 ×1
- 弃牌堆 · 劫掠〔费 1，伤害字段 6〕 ×2、跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、预备打击〔费 1，伤害字段 7〕、究极打击〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕 ×2、防御〔费 1，格挡字段 5〕 ×4、愤怒〔费 0，伤害字段 6〕 ×6、踩踏+〔费 3，伤害字段 15〕、狂怒〔费 0〕、暴走〔费 1，伤害字段 10，变量 RampageDamage=10〕、打击〔费 1，伤害字段 6〕
- 消耗堆 · 熔融之拳〔费 1，伤害字段 10〕、祭品〔费 0〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Surrounded=1、Strength=3 / BurningBlood=None、LostCoffer=None、FestivePopper=None、ElectricShrymp=None、FakeMango=None、FakeBloodVial=None、FakeAnchor=None、FakeLeesWaffle=None、LuckyFysh=None
- 战场药水 · 无
- 敌人 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4
- 0号可见意图组 `["Attack"]`，最近意图 `Attack`。
- 1号可见意图组 `["Attack"]`，最近意图 `Attack`。

<a id="s395"></a>
### 步 395 · 愤怒+〔费 0，伤害字段 8〕（手牌 1，目标 0号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 6 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 119/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 6 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 108/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕 ×2、与我一战！〔费 2，伤害字段 5〕、飞剑回旋镖〔费 1，伤害字段 3〕

<a id="s396"></a>
### 步 396 · 与我一战！〔费 2，伤害字段 5〕（手牌 2，目标 0号）

执行原生 `4` / `PlayCard { hand_idx: 2, target: Some(0) }`。

我方 6 HP，格挡 0，能量 3 · 0号 碾碎爪（`Crusher`） 108/219 HP，格挡 0，意图 Attack 7×1，BackAttackLeft=1、CrabRage=1、Strength=3、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 6 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 92/219 HP，格挡 0，意图 Attack 8×1，BackAttackLeft=1、CrabRage=1、Strength=4、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕
- 玩家状态变化后 · [["Surrounded",1],["Strength",6]]

<a id="s397"></a>
### 步 397 · 打击〔费 1，伤害字段 6〕（手牌 1，目标 0号）

执行原生 `2` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 6 HP，格挡 0，能量 1 · 0号 碾碎爪（`Crusher`） 92/219 HP，格挡 0，意图 Attack 8×1，BackAttackLeft=1、CrabRage=1、Strength=4、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4 → 我方 6 HP，格挡 0，能量 0 · 0号 碾碎爪（`Crusher`） 80/219 HP，格挡 0，意图 Attack 8×1，BackAttackLeft=1、CrabRage=1、Strength=4、1号 火箭（`Rocket`） 37/209 HP，格挡 0，意图 Attack 36×1，BackAttackRight=1、CrabRage=1、Strength=4。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、飞剑回旋镖〔费 1，伤害字段 3〕

<a id="s398"></a>
### 步 398 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

原生死亡结算，0 HP。

## 终局对账

真实死亡 · 0 HP · 主动耗药 1。
永久库存 · HP 0/95，金币 240，药水 无，27 张牌 / 3 张已升级，9 件遗物。
遗物及复活计数 · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、节日拉炮〔计数 0〕、放电异虾〔计数 0〕、芒果？？？〔计数 0〕、小血瓶？？？〔计数 0〕、锚？？？〔计数 0〕、李家华夫饼？？？〔计数 0〕、招财异鱼〔计数 0〕。

死亡结算的原生敌人余量 · 碾碎爪（`Crusher`） 80/219 HP、火箭（`Rocket`） 37/209 HP。
