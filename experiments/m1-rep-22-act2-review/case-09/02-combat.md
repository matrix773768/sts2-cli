# case-09 · 最终战斗结果

第 2 幕 F31，无厌沙虫（`THE_INSATIABLE_BOSS`）。真实结算为死亡，入口 36 HP，终局 0 HP。

[决策题](00-decisions.md) · [构筑](01-build.md) · [搜索](03-search.md) · [原生证据](evidence.json)

## 入战

**永久库存** · HP 36/87，金币 80，药水 0号 敏捷药水，23 张牌 / 4 张已升级，9 件遗物。

**完整牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、打击（`StrikeIronclad`）+〔费 1，伤害字段 9〕、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×3、进阶之灾（`AscendersBane`）〔原生费用 -1〕、狱火（`InfernoCard`）+〔费 1〕、挑衅（`Taunt`）+〔费 1，格挡字段 7〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕 ×2、愤怒（`Anger`）〔费 0，伤害字段 6〕 ×2、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 ×2、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕

**遗物及原生计数** · 燃烧之血〔计数 0〕、橙型香盒〔计数 0〕、红面具〔计数 0〕、闪亮口红〔计数 0〕、古老牙齿〔计数 0〕、紫水晶茄子〔计数 0〕、节日拉炮〔计数 0〕、会员卡〔计数 0〕、斗篷扣〔计数 —〕

Liquify Ground 施加沙坑并生成 Frantic Escape。Salivate 增加力量。应按实际剩余 HP 判断进度。

战斗内牌区和资源以各时点的公开板面为准。结束回合后，先列归档中的 C 边界。下一回合的真实揭晓另列。

## 玩家第 1 回合

HP 36/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 剑柄打击〔费 1，伤害字段 9〕、1号 愤怒〔费 0，伤害字段 6〕、2号 打击〔费 1，伤害字段 6〕、3号 防御〔费 1，格挡字段 5〕、4号 狱火+〔费 1〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、重锤〔费 3，伤害字段 32〕 ×1、破击〔费 1，伤害字段 20〕 ×1、防御〔费 1，格挡字段 5〕 ×2、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳+〔费 1，伤害字段 14〕 ×1、原始力量〔费 0〕 ×1、打击〔费 1，伤害字段 6〕 ×3、打击+〔费 1，伤害字段 9〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×2、挑衅〔费 1，格挡字段 6〕 ×2、挑衅+〔费 1，格挡字段 7〕 ×1
- 弃牌堆 · 无
- 消耗堆 · 无
- 正在打出 · 无
- 玩家状态 / 遗物 · 无 / BurningBlood=None、Pomander=None、RedMask=None、SparklingRouge=None、ArchaicTooth=None、AmethystAubergine=None、FestivePopper=None、MembershipCard=None、CloakClasp=None
- 战场药水 · 0号 敏捷药水
- 敌人 · 0号 无厌沙虫（`TheInsatiable`） 332/341 HP，格挡 0，意图 Buff，Weak=1
- 0号可见意图组 `["Buff","StatusCard"]`，最近意图 `None`。

<a id="s332"></a>
### 步 332 · 狱火+〔费 1〕（手牌 4）

执行原生 `4` / `PlayCard { hand_idx: 4, target: None }`。

我方 36 HP，格挡 0，能量 3 · 0号 无厌沙虫（`TheInsatiable`） 332/341 HP，格挡 0，意图 Buff，Weak=1 → 我方 36 HP，格挡 0，能量 2 · 0号 无厌沙虫（`TheInsatiable`） 332/341 HP，格挡 0，意图 Buff，Weak=1。

- 执行后手牌 · 剑柄打击〔费 1，伤害字段 9〕、愤怒〔费 0，伤害字段 6〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕
- 玩家状态变化后 · [["Inferno",9]]

<a id="s333"></a>
### 步 333 · 剑柄打击〔费 1，伤害字段 9〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 36 HP，格挡 0，能量 2 · 0号 无厌沙虫（`TheInsatiable`） 332/341 HP，格挡 0，意图 Buff，Weak=1 → 我方 36 HP，格挡 0，能量 1 · 0号 无厌沙虫（`TheInsatiable`） 323/341 HP，格挡 0，意图 Buff，Weak=1。

- 执行后手牌 · 愤怒〔费 0，伤害字段 6〕、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕 ×2

<a id="s334"></a>
### 步 334 · 愤怒〔费 0，伤害字段 6〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 36 HP，格挡 0，能量 1 · 0号 无厌沙虫（`TheInsatiable`） 323/341 HP，格挡 0，意图 Buff，Weak=1 → 我方 36 HP，格挡 0，能量 1 · 0号 无厌沙虫（`TheInsatiable`） 317/341 HP，格挡 0，意图 Buff，Weak=1。

- 执行后手牌 · 打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕 ×2

<a id="s335"></a>
### 步 335 · 使用 敏捷药水 · `DrinkPotion { potion_slot: 0, target: None }`

执行原生 `3` / `DrinkPotion { potion_slot: 0, target: None }`。

我方 36 HP，格挡 0，能量 1 · 0号 无厌沙虫（`TheInsatiable`） 317/341 HP，格挡 0，意图 Buff，Weak=1 → 我方 36 HP，格挡 0，能量 1 · 0号 无厌沙虫（`TheInsatiable`） 317/341 HP，格挡 0，意图 Buff，Weak=1。

- 玩家状态变化后 · [["Inferno",9],["Dexterity",2]]

<a id="s336"></a>
### 步 336 · 打击〔费 1，伤害字段 6〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 36 HP，格挡 0，能量 1 · 0号 无厌沙虫（`TheInsatiable`） 317/341 HP，格挡 0，意图 Buff，Weak=1 → 我方 36 HP，格挡 0，能量 0 · 0号 无厌沙虫（`TheInsatiable`） 311/341 HP，格挡 0，意图 Buff，Weak=1。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕 ×2

<a id="s337"></a>
### 步 337 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 36/87，格挡 2，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、重锤〔费 3，伤害字段 32〕 ×1、破击〔费 1，伤害字段 20〕 ×1、防御〔费 1，格挡字段 5〕 ×1、狂乱逃离〔费 1〕 ×3、铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1、熔融之拳+〔费 1，伤害字段 14〕 ×1、原始力量〔费 0〕 ×1、打击〔费 1，伤害字段 6〕 ×3、打击+〔费 1，伤害字段 9〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×2、挑衅〔费 1，格挡字段 6〕 ×2、挑衅+〔费 1，格挡字段 7〕 ×1
- 弃牌堆 · 剑柄打击〔费 1，伤害字段 9〕、狂乱逃离〔费 1〕 ×3、愤怒〔费 0，伤害字段 6〕 ×2、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆 · 无
- 正在打出 · 无
- 玩家状态 / 遗物 · Inferno=9、Dexterity=2 / BurningBlood=None、Pomander=None、RedMask=None、SparklingRouge=None、ArchaicTooth=None、AmethystAubergine=None、FestivePopper=None、MembershipCard=None、CloakClasp=None
- 战场药水 · 无
- 敌人 · 0号 无厌沙虫（`TheInsatiable`） 311/341 HP，格挡 0，意图 MultiAttack 9×2，Sandpit=4
- 0号可见意图组 `["MultiAttack"]`，最近意图 `Buff`。

## 玩家第 2 回合

HP 35/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 飞剑回旋镖〔费 1，伤害字段 3〕、1号 破击〔费 1，伤害字段 20〕、2号 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、3号 挑衅+〔费 1，格挡字段 7〕、4号 狂乱逃离〔费 1〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、重锤〔费 3，伤害字段 32〕 ×1、防御〔费 1，格挡字段 5〕 ×1、狂乱逃离〔费 1〕 ×2、熔融之拳+〔费 1，伤害字段 14〕 ×1、原始力量〔费 0〕 ×1、打击〔费 1，伤害字段 6〕 ×3、打击+〔费 1，伤害字段 9〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、挑衅〔费 1，格挡字段 6〕 ×2
- 弃牌堆 · 剑柄打击〔费 1，伤害字段 9〕、狂乱逃离〔费 1〕 ×3、愤怒〔费 0，伤害字段 6〕 ×2、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕 ×2
- 消耗堆 · 无
- 正在打出 · 无
- 玩家状态 / 遗物 · Inferno=9、Dexterity=2 / BurningBlood=None、Pomander=None、RedMask=None、SparklingRouge=None、ArchaicTooth=None、AmethystAubergine=None、FestivePopper=None、MembershipCard=None、CloakClasp=None
- 战场药水 · 无
- 敌人 · 0号 无厌沙虫（`TheInsatiable`） 302/341 HP，格挡 0，意图 MultiAttack 9×2，Sandpit=4
- 0号可见意图组 `["MultiAttack"]`，最近意图 `Buff`。

<a id="s338"></a>
### 步 338 · 结束回合 `EndTurn`

执行原生 `5` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 22/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、重锤〔费 3，伤害字段 32〕 ×1、防御〔费 1，格挡字段 5〕 ×1、狂乱逃离〔费 1〕 ×2、熔融之拳+〔费 1，伤害字段 14〕 ×1、原始力量〔费 0〕 ×1、打击〔费 1，伤害字段 6〕 ×3、打击+〔费 1，伤害字段 9〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、挑衅〔费 1，格挡字段 6〕 ×2
- 弃牌堆 · 剑柄打击〔费 1，伤害字段 9〕、狂乱逃离〔费 1〕 ×4、愤怒〔费 0，伤害字段 6〕 ×2、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕、破击〔费 1，伤害字段 20〕、铁斩波〔费 1，伤害字段 5，格挡字段 5〕、挑衅+〔费 1，格挡字段 7〕
- 消耗堆 · 无
- 正在打出 · 无
- 玩家状态 / 遗物 · Inferno=9、Dexterity=2 / BurningBlood=None、Pomander=None、RedMask=None、SparklingRouge=None、ArchaicTooth=None、AmethystAubergine=None、FestivePopper=None、MembershipCard=None、CloakClasp=None
- 战场药水 · 无
- 敌人 · 0号 无厌沙虫（`TheInsatiable`） 302/341 HP，格挡 0，意图 Attack 31×1，Sandpit=3
- 0号可见意图组 `["Attack"]`，最近意图 `MultiAttack`。

## 玩家第 3 回合

HP 21/87，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 重锤〔费 3，伤害字段 32〕、1号 防御〔费 1，格挡字段 5〕、2号 狂乱逃离〔费 1〕、3号 原始力量〔费 0〕、4号 愤怒〔费 0，伤害字段 6〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 进阶之灾〔费 0，基础费 -1〕 ×1、狂乱逃离〔费 1〕 ×1、熔融之拳+〔费 1，伤害字段 14〕 ×1、打击〔费 1，伤害字段 6〕 ×3、打击+〔费 1，伤害字段 9〕 ×1、飞剑回旋镖〔费 1，伤害字段 3〕 ×1、挑衅〔费 1，格挡字段 6〕 ×2
- 弃牌堆 · 剑柄打击〔费 1，伤害字段 9〕、狂乱逃离〔费 1〕 ×4、愤怒〔费 0，伤害字段 6〕 ×2、打击〔费 1，伤害字段 6〕、防御〔费 1，格挡字段 5〕 ×2、飞剑回旋镖〔费 1，伤害字段 3〕、破击〔费 1，伤害字段 20〕、铁斩波〔费 1，伤害字段 5，格挡字段 5〕、挑衅+〔费 1，格挡字段 7〕
- 消耗堆 · 无
- 正在打出 · 无
- 玩家状态 / 遗物 · Inferno=9、Dexterity=3、Strength=1 / BurningBlood=None、Pomander=None、RedMask=None、SparklingRouge=None、ArchaicTooth=None、AmethystAubergine=None、FestivePopper=None、MembershipCard=None、CloakClasp=None
- 战场药水 · 无
- 敌人 · 0号 无厌沙虫（`TheInsatiable`） 293/341 HP，格挡 0，意图 Attack 31×1，Sandpit=3
- 0号可见意图组 `["Attack"]`，最近意图 `MultiAttack`。

<a id="s339"></a>
### 步 339 · 愤怒〔费 0，伤害字段 6〕（手牌 4，目标 0号）

执行原生 `4` / `PlayCard { hand_idx: 4, target: Some(0) }`。

我方 21 HP，格挡 0，能量 3 · 0号 无厌沙虫（`TheInsatiable`） 293/341 HP，格挡 0，意图 Attack 31×1，Sandpit=3 → 我方 21 HP，格挡 0，能量 3 · 0号 无厌沙虫（`TheInsatiable`） 286/341 HP，格挡 0，意图 Attack 31×1，Sandpit=3。

- 执行后手牌 · 重锤〔费 3，伤害字段 32〕、防御〔费 1，格挡字段 5〕、狂乱逃离〔费 1〕、原始力量〔费 0〕

<a id="s340"></a>
### 步 340 · 重锤〔费 3，伤害字段 32〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 21 HP，格挡 0，能量 3 · 0号 无厌沙虫（`TheInsatiable`） 286/341 HP，格挡 0，意图 Attack 31×1，Sandpit=3 → 我方 21 HP，格挡 0，能量 0 · 0号 无厌沙虫（`TheInsatiable`） 253/341 HP，格挡 0，意图 Attack 31×1，Sandpit=3。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕、狂乱逃离〔费 1〕、原始力量〔费 0〕

<a id="s341"></a>
### 步 341 · 原始力量〔费 0〕（手牌 2）

执行原生 `0` / `PlayCard { hand_idx: 2, target: None }`。

我方 21 HP，格挡 0，能量 0 · 0号 无厌沙虫（`TheInsatiable`） 253/341 HP，格挡 0，意图 Attack 31×1，Sandpit=3 → 我方 21 HP，格挡 0，能量 0 · 0号 无厌沙虫（`TheInsatiable`） 253/341 HP，格挡 0，意图 Attack 31×1，Sandpit=3。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕、狂乱逃离〔费 1〕

<a id="s342"></a>
### 步 342 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

原生死亡结算，0 HP。

## 终局对账

真实死亡 · 0 HP · 主动耗药 1。
永久库存 · HP 0/87，金币 80，药水 无，23 张牌 / 4 张已升级，9 件遗物。
遗物及复活计数 · 燃烧之血〔计数 0〕、橙型香盒〔计数 0〕、红面具〔计数 0〕、闪亮口红〔计数 0〕、古老牙齿〔计数 0〕、紫水晶茄子〔计数 0〕、节日拉炮〔计数 0〕、会员卡〔计数 0〕、斗篷扣〔计数 0〕。

死亡结算的原生敌人余量 · 无厌沙虫（`TheInsatiable`） 253/341 HP。
