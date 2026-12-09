# case-06 · 最终战斗结果

第 2 幕 F31，知识恶魔（`KNOWLEDGE_DEMON_BOSS`）。真实结算为死亡，入口 43 HP，终局 0 HP。

[决策题](00-decisions.md) · [构筑](01-build.md) · [搜索](03-search.md) · [原生证据](evidence.json)

## 入战

**永久库存** · HP 43/80，金币 124，药水 无，28 张牌 / 3 张已升级，8 件遗物。

**完整牌组** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×3、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、进阶之灾（`AscendersBane`）〔原生费用 -1〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、愤怒（`Anger`）〔费 0，附魔 Sharp=2，伤害字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 ×2、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、原始力量（`PrimalForce`）〔费 0〕、破击（`Break`）〔费 1，伤害字段 20〕、双重打击（`TwinStrike`）〔费 1，附魔 Momentum=5，伤害字段 5〕、究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕、战栗（`Tremble`）〔费 1〕

**遗物及原生计数** · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、奥利哈钢〔计数 0〕、永冻冰晶〔计数 0〕、古老牙齿〔计数 0〕、拳刃〔计数 0〕、棋子〔计数 0〕、水银沙漏〔计数 0〕

Ponder 恢复 30 HP。Curse of Knowledge 可打开诅咒选择，实际触发由行动与计数控制。

战斗内牌区和资源以各时点的公开板面为准。结束回合后，先列归档中的 C 边界。下一回合的真实揭晓另列。

## 玩家第 1 回合

HP 43/80，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、1号 战栗〔费 1〕、2号 预备打击+〔费 1，伤害字段 9〕、3号 预备打击〔费 1，伤害字段 7〕、4号 防御〔费 1，格挡字段 5〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、破击〔费 1，伤害字段 20〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×3、熔融之拳〔费 1，伤害字段 10〕 ×2、熔融之拳+〔费 1，伤害字段 14〕 ×1、剑柄打击〔费 1，伤害字段 9〕 ×1、原始力量〔费 0〕 ×1、暴走〔费 1，伤害字段 10〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、踩踏〔费 3，伤害字段 12〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖+〔费 1，伤害字段 3〕 ×1、究极打击〔费 1，伤害字段 14〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1、上勾拳〔费 2，伤害字段 13〕 ×1
- 弃牌堆 · 无
- 消耗堆 · 无
- 正在打出 · 无
- 玩家状态 / 遗物 · 无 / BurningBlood=None、LostCoffer=None、Orichalcum=None、Permafrost=None、ArchaicTooth=None、PunchDagger=None、GamePiece=None、MercuryHourglass=None
- 战场药水 · 无
- 敌人 · 0号 知识恶魔（`KnowledgeDemon`） 396/399 HP，格挡 0，意图 Debuff
- 0号可见意图组 `["Debuff"]`，最近意图 `None`。

<a id="s287"></a>
### 步 287 · 战栗〔费 1〕（手牌 1，目标 0号）

执行原生 `1` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 43 HP，格挡 0，能量 3 · 0号 知识恶魔（`KnowledgeDemon`） 396/399 HP，格挡 0，意图 Debuff → 我方 43 HP，格挡 0，能量 2 · 0号 知识恶魔（`KnowledgeDemon`） 396/399 HP，格挡 0，意图 Debuff，Vulnerable=3。

- 执行后手牌 · 双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、预备打击+〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、防御〔费 1，格挡字段 5〕
- 消耗堆变化后 · 战栗〔费 1〕

<a id="s288"></a>
### 步 288 · 预备打击+〔费 1，伤害字段 9〕（手牌 1，目标 0号）

执行原生 `1` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 43 HP，格挡 0，能量 2 · 0号 知识恶魔（`KnowledgeDemon`） 396/399 HP，格挡 0，意图 Debuff，Vulnerable=3 → 我方 43 HP，格挡 0，能量 1 · 0号 知识恶魔（`KnowledgeDemon`） 383/399 HP，格挡 0，意图 Debuff，Vulnerable=3。

- 执行后手牌 · 双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、预备打击〔费 1，伤害字段 7〕、防御〔费 1，格挡字段 5〕
- 玩家状态变化后 · [["SetupStrike",4],["Strength",4]]

<a id="s289"></a>
### 步 289 · 预备打击〔费 1，伤害字段 7〕（手牌 1，目标 0号）

执行原生 `1` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 43 HP，格挡 0，能量 1 · 0号 知识恶魔（`KnowledgeDemon`） 383/399 HP，格挡 0，意图 Debuff，Vulnerable=3 → 我方 43 HP，格挡 0，能量 0 · 0号 知识恶魔（`KnowledgeDemon`） 367/399 HP，格挡 0，意图 Debuff，Vulnerable=3。

- 执行后手牌 · 双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、防御〔费 1，格挡字段 5〕
- 玩家状态变化后 · [["SetupStrike",7],["Strength",7]]

<a id="s290"></a>
### 步 290 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

我方 43 HP，格挡 0，能量 0 · 0号 知识恶魔（`KnowledgeDemon`） 367/399 HP，格挡 0，意图 Debuff，Vulnerable=3 → 我方 43 HP，格挡 6，能量 0 · 0号 知识恶魔（`KnowledgeDemon`） 367/399 HP，格挡 0，意图 Debuff，Vulnerable=3。

- 执行后手牌 · 无
- 玩家状态变化后 · []
- 执行后公开选择 · {"kind":"MonsterCurseSelect","max":1,"min":1,"options":[["Disintegration",false,null,null],["MindRot",false,null,null]],"picked":[],"skip":false}

<a id="s291"></a>
### 步 291 · `CombatResolveChoice { option: Some(0) }`

执行原生 `0` / `CombatResolveChoice { option: Some(0) }`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 43/80，格挡 6，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 愤怒〔费 0，伤害字段 6〕 ×1、愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕 ×1、进阶之灾〔费 0，基础费 -1〕 ×1、破击〔费 1，伤害字段 20〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×3、熔融之拳〔费 1，伤害字段 10〕 ×2、熔融之拳+〔费 1，伤害字段 14〕 ×1、剑柄打击〔费 1，伤害字段 9〕 ×1、原始力量〔费 0〕 ×1、暴走〔费 1，伤害字段 10〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、踩踏〔费 3，伤害字段 12〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖+〔费 1，伤害字段 3〕 ×1、究极打击〔费 1，伤害字段 14〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1、上勾拳〔费 2，伤害字段 13〕 ×1
- 弃牌堆 · 预备打击+〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、防御〔费 1，格挡字段 5〕
- 消耗堆 · 战栗〔费 1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Disintegration=6 / BurningBlood=None、LostCoffer=None、Orichalcum=None、Permafrost=None、ArchaicTooth=None、PunchDagger=None、GamePiece=None、MercuryHourglass=None
- 战场药水 · 无
- 敌人 · 0号 知识恶魔（`KnowledgeDemon`） 367/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=2
- 0号可见意图组 `["Attack"]`，最近意图 `Debuff`。

## 玩家第 2 回合

HP 43/80，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕、1号 防御〔费 1，格挡字段 5〕、2号 熔融之拳〔费 1，伤害字段 10〕、3号 愤怒〔费 0，伤害字段 6〕、4号 防御〔费 1，格挡字段 5〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 进阶之灾〔费 0，基础费 -1〕 ×1、破击〔费 1，伤害字段 20〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×1、熔融之拳〔费 1，伤害字段 10〕 ×1、熔融之拳+〔费 1，伤害字段 14〕 ×1、剑柄打击〔费 1，伤害字段 9〕 ×1、原始力量〔费 0〕 ×1、暴走〔费 1，伤害字段 10〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、踩踏〔费 3，伤害字段 12〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖+〔费 1，伤害字段 3〕 ×1、究极打击〔费 1，伤害字段 14〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1、上勾拳〔费 2，伤害字段 13〕 ×1
- 弃牌堆 · 预备打击+〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、防御〔费 1，格挡字段 5〕
- 消耗堆 · 战栗〔费 1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Disintegration=6 / BurningBlood=None、LostCoffer=None、Orichalcum=None、Permafrost=None、ArchaicTooth=None、PunchDagger=None、GamePiece=None、MercuryHourglass=None
- 战场药水 · 无
- 敌人 · 0号 知识恶魔（`KnowledgeDemon`） 364/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=2
- 0号可见意图组 `["Attack"]`，最近意图 `Debuff`。

<a id="s292"></a>
### 步 292 · 愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 43 HP，格挡 0，能量 3 · 0号 知识恶魔（`KnowledgeDemon`） 364/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=2 → 我方 43 HP，格挡 0，能量 3 · 0号 知识恶魔（`KnowledgeDemon`） 352/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=2。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕 ×2、熔融之拳〔费 1，伤害字段 10〕、愤怒〔费 0，伤害字段 6〕

<a id="s293"></a>
### 步 293 · 熔融之拳〔费 1，伤害字段 10〕（手牌 1，目标 0号）

执行原生 `1` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 43 HP，格挡 0，能量 3 · 0号 知识恶魔（`KnowledgeDemon`） 352/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=2 → 我方 43 HP，格挡 0，能量 2 · 0号 知识恶魔（`KnowledgeDemon`） 337/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=4。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕 ×2、愤怒〔费 0，伤害字段 6〕
- 消耗堆变化后 · 战栗〔费 1〕、熔融之拳〔费 1，伤害字段 10〕

<a id="s294"></a>
### 步 294 · 愤怒〔费 0，伤害字段 6〕（手牌 1，目标 0号）

执行原生 `1` / `PlayCard { hand_idx: 1, target: Some(0) }`。

我方 43 HP，格挡 0，能量 2 · 0号 知识恶魔（`KnowledgeDemon`） 337/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=4 → 我方 43 HP，格挡 0，能量 2 · 0号 知识恶魔（`KnowledgeDemon`） 328/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=4。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕 ×2

<a id="s295"></a>
### 步 295 · 防御〔费 1，格挡字段 5〕（手牌 1）

执行原生 `1` / `PlayCard { hand_idx: 1, target: None }`。

我方 43 HP，格挡 0，能量 2 · 0号 知识恶魔（`KnowledgeDemon`） 328/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=4 → 我方 43 HP，格挡 5，能量 1 · 0号 知识恶魔（`KnowledgeDemon`） 328/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=4。

- 执行后手牌 · 防御〔费 1，格挡字段 5〕

<a id="s296"></a>
### 步 296 · 防御〔费 1，格挡字段 5〕（手牌 0）

执行原生 `0` / `PlayCard { hand_idx: 0, target: None }`。

我方 43 HP，格挡 5，能量 1 · 0号 知识恶魔（`KnowledgeDemon`） 328/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=4 → 我方 43 HP，格挡 10，能量 0 · 0号 知识恶魔（`KnowledgeDemon`） 328/399 HP，格挡 0，意图 Attack 18×1，Vulnerable=4。

- 执行后手牌 · 无

<a id="s297"></a>
### 步 297 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 29/80，格挡 0，能量 0/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 进阶之灾〔费 0，基础费 -1〕 ×1、破击〔费 1，伤害字段 20〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×1、熔融之拳〔费 1，伤害字段 10〕 ×1、熔融之拳+〔费 1，伤害字段 14〕 ×1、剑柄打击〔费 1，伤害字段 9〕 ×1、原始力量〔费 0〕 ×1、暴走〔费 1，伤害字段 10〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、踩踏〔费 3，伤害字段 12〕 ×1、打击〔费 1，伤害字段 6〕 ×3、飞剑回旋镖+〔费 1，伤害字段 3〕 ×1、究极打击〔费 1，伤害字段 14〕 ×1、无情猛攻〔费 2，伤害字段 14〕 ×1、上勾拳〔费 2，伤害字段 13〕 ×1
- 弃牌堆 · 预备打击+〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、防御〔费 1，格挡字段 5〕 ×3、愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕 ×2、愤怒〔费 0，伤害字段 6〕 ×2
- 消耗堆 · 战栗〔费 1〕、熔融之拳〔费 1，伤害字段 10〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Disintegration=6 / BurningBlood=None、LostCoffer=None、Orichalcum=None、Permafrost=None、ArchaicTooth=None、PunchDagger=None、GamePiece=None、MercuryHourglass=None
- 战场药水 · 无
- 敌人 · 0号 知识恶魔（`KnowledgeDemon`） 328/399 HP，格挡 0，意图 MultiAttack 9×3，Vulnerable=3
- 0号可见意图组 `["MultiAttack"]`，最近意图 `Attack`。

## 玩家第 3 回合

HP 29/80，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 进阶之灾〔费 0，基础费 -1〕、1号 剑柄打击〔费 1，伤害字段 9〕、2号 究极打击〔费 1，伤害字段 14〕、3号 暴走〔费 1，伤害字段 10〕、4号 飞剑回旋镖+〔费 1，伤害字段 3〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 破击〔费 1，伤害字段 20〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×1、熔融之拳〔费 1，伤害字段 10〕 ×1、熔融之拳+〔费 1，伤害字段 14〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、踩踏〔费 3，伤害字段 12〕 ×1、打击〔费 1，伤害字段 6〕 ×3、无情猛攻〔费 2，伤害字段 14〕 ×1、上勾拳〔费 2，伤害字段 13〕 ×1
- 弃牌堆 · 预备打击+〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、防御〔费 1，格挡字段 5〕 ×3、愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕 ×2、愤怒〔费 0，伤害字段 6〕 ×2
- 消耗堆 · 战栗〔费 1〕、熔融之拳〔费 1，伤害字段 10〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Disintegration=6 / BurningBlood=None、LostCoffer=None、Orichalcum=None、Permafrost=None、ArchaicTooth=None、PunchDagger=None、GamePiece=None、MercuryHourglass=None
- 战场药水 · 无
- 敌人 · 0号 知识恶魔（`KnowledgeDemon`） 325/399 HP，格挡 0，意图 MultiAttack 9×3，Vulnerable=3
- 0号可见意图组 `["MultiAttack"]`，最近意图 `Attack`。

<a id="s298"></a>
### 步 298 · 结束回合 `EndTurn`

执行原生 `4` / `EndTurn`。

敌方结算后、下一次玩家回合触发前的公开 C 边界 1。

HP 2/80，格挡 0，能量 3/3，星数 0，阶段 `PlayerTurnStart`。
- 手牌槽位 · 无
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 破击〔费 1，伤害字段 20〕 ×1、突破〔费 1，伤害字段 9〕 ×1、防御〔费 1，格挡字段 5〕 ×1、熔融之拳〔费 1，伤害字段 10〕 ×1、熔融之拳+〔费 1，伤害字段 14〕 ×1、原始力量〔费 0〕 ×1、预备打击〔费 1，伤害字段 7〕 ×1、踩踏〔费 3，伤害字段 12〕 ×1、打击〔费 1，伤害字段 6〕 ×3、无情猛攻〔费 2，伤害字段 14〕 ×1、上勾拳〔费 2，伤害字段 13〕 ×1
- 弃牌堆 · 预备打击+〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、防御〔费 1，格挡字段 5〕 ×3、愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕 ×2、愤怒〔费 0，伤害字段 6〕 ×2、剑柄打击〔费 1，伤害字段 9〕、究极打击〔费 1，伤害字段 14〕、暴走〔费 1，伤害字段 10〕、飞剑回旋镖+〔费 1，伤害字段 3〕
- 消耗堆 · 战栗〔费 1〕、熔融之拳〔费 1，伤害字段 10〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Disintegration=6 / BurningBlood=None、LostCoffer=None、Orichalcum=None、Permafrost=None、ArchaicTooth=None、PunchDagger=None、GamePiece=None、MercuryHourglass=None
- 战场药水 · 无
- 敌人 · 0号 知识恶魔（`KnowledgeDemon`） 325/399 HP，格挡 0，意图 Attack 13×1，Vulnerable=2
- 0号可见意图组 `["Attack","Heal","Buff"]`，最近意图 `MultiAttack`。

## 玩家第 4 回合

HP 2/80，格挡 0，能量 3/3，星数 0，阶段 `PlayerPlayPhase`。
- 手牌槽位 · 0号 无情猛攻〔费 2，伤害字段 14〕、1号 熔融之拳+〔费 1，伤害字段 14〕、2号 突破〔费 1，伤害字段 9〕、3号 打击〔费 1，伤害字段 6〕、4号 预备打击〔费 1，伤害字段 7〕
- 已知顶 / 底 · 无 / 无
- 未知抽牌多重集 · 破击〔费 1，伤害字段 20〕 ×1、防御〔费 1，格挡字段 5〕 ×1、熔融之拳〔费 1，伤害字段 10〕 ×1、原始力量〔费 0〕 ×1、踩踏〔费 3，伤害字段 12〕 ×1、打击〔费 1，伤害字段 6〕 ×2、上勾拳〔费 2，伤害字段 13〕 ×1
- 弃牌堆 · 预备打击+〔费 1，伤害字段 9〕、预备打击〔费 1，伤害字段 7〕、双重打击〔费 1，附魔 Momentum=5，伤害字段 5〕、防御〔费 1，格挡字段 5〕 ×3、愤怒〔费 0，附魔 Sharp=2，伤害字段 6〕 ×2、愤怒〔费 0，伤害字段 6〕 ×2、剑柄打击〔费 1，伤害字段 9〕、究极打击〔费 1，伤害字段 14〕、暴走〔费 1，伤害字段 10〕、飞剑回旋镖+〔费 1，伤害字段 3〕
- 消耗堆 · 战栗〔费 1〕、熔融之拳〔费 1，伤害字段 10〕、进阶之灾〔费 0，基础费 -1〕
- 正在打出 · 无
- 玩家状态 / 遗物 · Disintegration=6 / BurningBlood=None、LostCoffer=None、Orichalcum=None、Permafrost=None、ArchaicTooth=None、PunchDagger=None、GamePiece=None、MercuryHourglass=None
- 战场药水 · 无
- 敌人 · 0号 知识恶魔（`KnowledgeDemon`） 322/399 HP，格挡 0，意图 Attack 13×1，Vulnerable=2
- 0号可见意图组 `["Attack","Heal","Buff"]`，最近意图 `MultiAttack`。

<a id="s299"></a>
### 步 299 · 无情猛攻〔费 2，伤害字段 14〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 2 HP，格挡 0，能量 3 · 0号 知识恶魔（`KnowledgeDemon`） 322/399 HP，格挡 0，意图 Attack 13×1，Vulnerable=2 → 我方 2 HP，格挡 0，能量 1 · 0号 知识恶魔（`KnowledgeDemon`） 301/399 HP，格挡 0，意图 Attack 13×1，Vulnerable=2。

- 执行后手牌 · 熔融之拳+〔费 0，基础费 1，伤害字段 14〕、突破〔费 0，基础费 1，伤害字段 9〕、打击〔费 0，基础费 1，伤害字段 6〕、预备打击〔费 0，基础费 1，伤害字段 7〕
- 玩家状态变化后 · [["Disintegration",6],["FreeAttack",1]]

<a id="s300"></a>
### 步 300 · 预备打击〔费 0，基础费 1，伤害字段 7〕（手牌 3，目标 0号）

执行原生 `3` / `PlayCard { hand_idx: 3, target: Some(0) }`。

我方 2 HP，格挡 0，能量 1 · 0号 知识恶魔（`KnowledgeDemon`） 301/399 HP，格挡 0，意图 Attack 13×1，Vulnerable=2 → 我方 2 HP，格挡 0，能量 1 · 0号 知识恶魔（`KnowledgeDemon`） 291/399 HP，格挡 0，意图 Attack 13×1，Vulnerable=2。

- 执行后手牌 · 熔融之拳+〔费 1，伤害字段 14〕、突破〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕
- 玩家状态变化后 · [["Disintegration",6],["SetupStrike",3],["Strength",3]]

<a id="s301"></a>
### 步 301 · 熔融之拳+〔费 1，伤害字段 14〕（手牌 0，目标 0号）

执行原生 `0` / `PlayCard { hand_idx: 0, target: Some(0) }`。

我方 2 HP，格挡 0，能量 1 · 0号 知识恶魔（`KnowledgeDemon`） 291/399 HP，格挡 0，意图 Attack 13×1，Vulnerable=2 → 我方 2 HP，格挡 0，能量 0 · 0号 知识恶魔（`KnowledgeDemon`） 266/399 HP，格挡 0，意图 Attack 13×1，Vulnerable=4。

- 执行后手牌 · 突破〔费 1，伤害字段 9〕、打击〔费 1，伤害字段 6〕
- 消耗堆变化后 · 战栗〔费 1〕、熔融之拳〔费 1，伤害字段 10〕、进阶之灾〔费 0，基础费 -1〕、熔融之拳+〔费 1，伤害字段 14〕

<a id="s302"></a>
### 步 302 · 结束回合 `EndTurn`

执行原生 `0` / `EndTurn`。

原生死亡结算，0 HP。

## 终局对账

真实死亡 · 0 HP · 主动耗药 0。
永久库存 · HP 0/80，金币 124，药水 无，28 张牌 / 3 张已升级，8 件遗物。
遗物及复活计数 · 燃烧之血〔计数 0〕、失物盒〔计数 0〕、奥利哈钢〔计数 0〕、永冻冰晶〔计数 0〕、古老牙齿〔计数 0〕、拳刃〔计数 0〕、棋子〔计数 0〕、水银沙漏〔计数 0〕。

死亡结算的原生敌人余量 · 知识恶魔（`KnowledgeDemon`） 266/399 HP。
