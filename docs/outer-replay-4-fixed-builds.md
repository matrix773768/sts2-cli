# OUTER-REPLAY-4 ｜ 固定档案逐世界入选构筑

[主报告](outer-replay-4-results.md) · [三折名单](../experiments/outer-replay-4/results/fixed/rosters.json) · [确认结果](../experiments/outer-replay-4/results/fixed/worlds.csv) · [旧 H 入口投影](../experiments/outer-replay-3/results/main/owners/)

每个世界三种方法使用同一份 H 档案。下表索引指向 RP3 的 `H-种子.json.gz` 内 `rows`。新组指该候选的机制组未被原六席覆盖。首战胜场和连胜数来自本轮 48 个确认键。过首战后 HP、z2 为条件均值，药水与可用蜥蜴尾巴为实际带入末战的总数。未进末战时留空。重复入选同一物理候选只测一次。

下面的构筑差异以原名单最终代表为基准。卡牌按卡名、升级与附魔统计数量；`+` 表示升级，括号内为附魔及数值。遗物按名称计数。净差无法还原卡牌实例变更顺序，不能作为单卡或单遗物的因果估计。计数器、费用、动态变量及完整特征见原始入口投影。

2036692226 尤其值得保留。完整网络给 #342、#344 的 z1 混合分数分别为 0.3981、0.4001，神经成员的跨初始化标准差分别为 0.0477、0.0513。两个名单分别收进其中一个。纯资源名单选出的 #342 在独立确认的 z1 为 0.950，过首战 36/48；完整名单的 #344 为 0.764，过首战 12/48。两个构筑都没有连胜。2037375422 的方向则相反，完整和原盲选选出的 #229 首战 25/48，纯资源选出的 #111 为 7/48。

## 2030772901 · AEONGLASS_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 499 | 否 | 107/107 | 65 | WeakPotion | 无 | 1 / 0 | 17.00 | 0 / 0 | 0.255 |
| 纯资源 | 340 | 是 | 107/107 | 64 | WeakPotion、SwiftPotion | 无 | 0 / 0 | — | — | — |
| 完整 | 485 | 是 | 107/107 | 64 | WeakPotion、SwiftPotion | 无 | 0 / 0 | — | — | — |

- **#340 相对 #499** 多出的卡为`Taunt`，少的卡为`IronWave+`、`ColossusCard+`。遗物名称和数量相同。
- **#485 相对 #499** 多出的卡为`StrikeIronclad(TezcatarasEmber1)`、`MightyShield+`，少的卡为`StrikeIronclad+(TezcatarasEmber1)`、`Tremble`、`MightyShield`。遗物名称和数量相同。

## 2030808139 · AEONGLASS_BOSS

这是一个特别接近单变量的实际对照。#619 从 #524 的第 30 层营火回退。两份原生首战前 `ov_pre` 只有 `deck` 字段不同，原生随机状态戳相同，按牌堆实际顺序只有下标 25 的 Uppercut 等级改变。两边均有 Bash 和 Thunderclap。资源模型对两者都给 0.3908；完整模型对普通版、升级版分别给 0.3735 和 0.3741。共同的 48 个确认键中，升级版的首战进度有 33 次更高、10 次更低、5 次持平，均值由 0.5672 升至 0.5857。首战击破各 3 次，共有 2 次重合，完整连胜都是 0。这个事后个案可以用于检查同构筑小改动的估值灵敏度，无法说明 Uppercut 在其他卡组中的平均价值。

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 524 | 否 | 114/114 | 38 | FirePotion | 无 | 3 / 0 | 23.67 | 0 / 0 | 0.014 |
| 纯资源 | 619 | 是 | 114/114 | 38 | FirePotion | 无 | 3 / 0 | 26.67 | 0 / 0 | 0.029 |
| 完整 | 619 | 是 | 114/114 | 38 | FirePotion | 无 | 3 / 0 | 26.67 | 0 / 0 | 0.029 |

- **#619 相对 #524** 多出的卡为`Uppercut+`，少的卡为`Uppercut`。遗物名称和数量相同。

## 2034560684

未抵达首战，三种方法均无候选。

## 2034571963 · TEST_SUBJECT_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 9 | 否 | 80/80 | 34 | AttackPotion | 无 | 1 / 0 | 31.00 | 0 / 0 | 0.271 |
| 纯资源 | 9 | 否 | 80/80 | 34 | AttackPotion | 无 | 1 / 0 | 31.00 | 0 / 0 | 0.271 |
| 完整 | 186 | 否 | 78/80 | 35 | AttackPotion | 无 | 0 / 0 | — | — | — |

- **#186 相对 #9** 多出的卡为`Anger` × 2、`Offering`、`Dismantle+`、`MoltenFist`、`PommelStrike+`、`Thunderclap`、`SetupStrikeCard`、`StrikeIronclad+`、`SecondWind`、`Tremble+`、`PerfectedStrike+` × 2，少的卡为`DingyDagger`、`Salvo`、`SetupStrikeCard+(Glam1)`、`StoneArmor+(Glam1)`、`Unrelenting(Glam1)`、`Cinder(Glam1)`、`FightMe`、`PerfectedStrike`、`DarkEmbraceCard`、`Stomp`、`Bludgeon+(Glam1)`、`DemonFormCard`。遗物增加项为`BrilliantScarf`、`HappyFlower`、`Whetstone`、`RedSkull`，减少项为`Permafrost`、`Glitter`、`BookOfFiveRings`、`CloakClasp`、`ParryingShield`。

## 2035923168 · TEST_SUBJECT_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 704 | 否 | 66/80 | 34 | 无 | 无 | 0 / 0 | — | — | — |
| 纯资源 | 704 | 否 | 66/80 | 34 | 无 | 无 | 0 / 0 | — | — | — |
| 完整 | 704 | 否 | 66/80 | 34 | 无 | 无 | 0 / 0 | — | — | — |

三种方法选中同一入口。

## 2036326183 · TEST_SUBJECT_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 432 | 否 | 56/83 | 33 | SpeedPotion | 无 | 4 / 0 | 42.25 | 0 / 0 | 0.519 |
| 纯资源 | 131 | 是 | 81/81 | 33 | SpeedPotion | 无 | 10 / 0 | 31.60 | 0 / 0 | 0.308 |
| 完整 | 284 | 是 | 83/83 | 34 | RegenPotion | 无 | 4 / 0 | 36.25 | 0 / 0 | 0.106 |

- **#131 相对 #432** 多出的卡为`Havoc+`、`SetupStrikeCard+`、`BurningPact`，少的卡为`SetupStrikeCard`、`PommelStrike`、`TrueGrit`。遗物名称和数量相同。
- **#284 相对 #432** 多出的卡为`Spite`、`SwordBoomerang+`、`BurningPact`、`PerfectedStrike` × 2，少的卡为`PommelStrike`、`SetupStrikeCard+`、`TrueGrit`、`StampedeCard`。遗物增加项为`Nunchaku`、`TungstenRod`，减少项为`CentennialPuzzle`。

## 2036531734 · QUEEN_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 356 | 否 | 65/76 | 32 | PowerPotion | 无 | 6 / 0 | 19.00 | 0 / 0 | 0.112 |
| 纯资源 | 356 | 否 | 65/76 | 32 | PowerPotion | 无 | 6 / 0 | 19.00 | 0 / 0 | 0.112 |
| 完整 | 356 | 否 | 65/76 | 32 | PowerPotion | 无 | 6 / 0 | 19.00 | 0 / 0 | 0.112 |

三种方法选中同一入口。

## 2036692226 · AEONGLASS_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 440 | 否 | 80/87 | 36 | LuckyTonic | 无 | 26 / 0 | 22.69 | 0 / 0 | 0.281 |
| 纯资源 | 342 | 是 | 92/92 | 40 | LuckyTonic | 无 | 36 / 0 | 30.14 | 0 / 0 | 0.371 |
| 完整 | 344 | 是 | 87/87 | 40 | LuckyTonic | 无 | 12 / 0 | 28.17 | 0 / 0 | 0.269 |

- **#342 相对 #440** 多出的卡为`StrikeIronclad`、`SetupStrikeCard+`、`DefendIronclad(Imbued1)`、`DefendIronclad+`、`FightMe`、`PerfectedStrike`，少的卡为`DefendIronclad`、`DefendIronclad+(Imbued1)`。遗物增加项为`DelicateFrond`，减少项为`BrilliantScarf`。
- **#344 相对 #440** 多出的卡为`StrikeIronclad`、`SetupStrikeCard+`、`StoneArmor+` × 2、`IronWave`、`DefendIronclad(Imbued1)`、`Taunt+`、`Uppercut+`、`FightMe`、`Mangle`，少的卡为`BodySlam`、`PommelStrike+`、`AggressionCard+`、`DefendIronclad+(Imbued1)`、`Uppercut` × 2。没有新增遗物，减少项为`OrnamentalFan`。

## 2037329266 · QUEEN_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 658 | 否 | 95/95 | 39 | MazalethsGift、EnergyPotion | 无 | 3 / 0 | 8.33 | 0 / 0 | 0.042 |
| 纯资源 | 474 | 否 | 98/98 | 37 | MazalethsGift、EnergyPotion | 无 | 0 / 0 | — | — | — |
| 完整 | 474 | 否 | 98/98 | 37 | MazalethsGift、EnergyPotion | 无 | 0 / 0 | — | — | — |

- **#474 相对 #658** 多出的卡为`Break`、`Tremble`、`MightyShield`、`EvilEye`、`FightMe`、`Metamorphosis+`、`BloodWall`，少的卡为`Clumsy`、`PommelStrike+`、`CrueltyCard`、`Tremble+`、`DefendIronclad`、`FightMe+`、`Metamorphosis`、`Bludgeon`、`ExpectAFight`。没有新增遗物，减少项为`MightyWings`。

## 2037375422 · AEONGLASS_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 229 | 否 | 92/92 | 42 | FairyInABottle、HeartOfIron | 无 | 25 / 0 | 32.32 | 3 / 0 | 0.310 |
| 纯资源 | 111 | 否 | 88/88 | 40 | FairyInABottle | 无 | 7 / 0 | 23.14 | 0 / 0 | 0.235 |
| 完整 | 229 | 否 | 92/92 | 42 | FairyInABottle、HeartOfIron | 无 | 25 / 0 | 32.32 | 3 / 0 | 0.310 |

- **#111 相对 #229** 多出的卡为`MoltenFist(Adroit3)` × 2、`TwinStrike`、`StrikeIronclad`、`Thrash+`、`Bash(Adroit3)`，少的卡为`Whirlwind+`、`MoltenFist` × 2、`Feed+`、`PommelStrike`、`CrueltyCard`、`Bash`、`Stomp`。遗物增加项为`Kifuda`，减少项为`CentennialPuzzle`。

## 2038452651 · TEST_SUBJECT_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 595 | 否 | 110/110 | 30 | FlexPotion、RadiantTincture | 无 | 0 / 0 | — | — | — |
| 纯资源 | 548 | 是 | 110/110 | 31 | FlexPotion、RadiantTincture | 无 | 0 / 0 | — | — | — |
| 完整 | 567 | 是 | 110/110 | 31 | FlexPotion、RadiantTincture | 无 | 0 / 0 | — | — | — |

- **#548 相对 #595** 多出的卡为`Tremble`，没有减少卡牌。遗物名称和数量相同。
- **#567 相对 #595** 多出的卡为`PerfectedStrike`，没有减少卡牌。遗物名称和数量相同。

## 2038974137 · QUEEN_BOSS

| 方法 | 索引 | 新组 | 入场 HP | 张数 | 药水 | 可用尾巴 | 首战胜 / 连胜 | 战后 HP | 结转药水 / 尾巴 | z2 |
|---|---:|---|---:|---:|---|---|---:|---:|---:|---:|
| 原盲选 | 442 | 否 | 97/97 | 29 | StrengthPotion | 无 | 1 / 0 | 12.00 | 0 / 0 | 0.101 |
| 纯资源 | 442 | 否 | 97/97 | 29 | StrengthPotion | 无 | 1 / 0 | 12.00 | 0 / 0 | 0.101 |
| 完整 | 442 | 否 | 97/97 | 29 | StrengthPotion | 无 | 1 / 0 | 12.00 | 0 / 0 | 0.101 |

三种方法选中同一入口。
