# case-08 · 局外构筑结果

自然 seed `4022710280` · 第一幕 通过，F16 · 第二幕 死亡，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 轰鸣海螺 无 → (None, True)。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 灵魂异鱼（`SOUL_FYSH_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 无厌沙虫（`THE_INSATIABLE_BOSS`），从原生步骤 154 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无 | 11/0/1 → 11/0/2 |
| 1 | 1 | (2, 1) | 弱怪 | 一些噬尸蛞蝓（`CORPSE_SLUGS_WEAK`） 胜 64 → 51 HP | 64/80 · 99 金 · 无 | 51/80 · 110 金 · 虚弱药水 | 11/0/2 → 12/0/2 |
| 1 | 2 | (1, 2) | 商店 | 无 | 51/80 · 110 金 · 虚弱药水 | 51/80 · 32 金 · 虚弱药水 | 12/0/2 → 13/0/2 |
| 1 | 3 | (1, 3) | 事件 `RoomFullOfCheese` | 无 | 51/80 · 32 金 · 虚弱药水 | 51/80 · 32 金 · 虚弱药水 | 13/0/2 → 15/0/2 |
| 1 | 4 | (2, 4) | 弱怪 | 海洋混混（`SEAPUNK_WEAK`） 胜 51 → 55 HP | 51/80 · 32 金 · 虚弱药水 | 55/80 · 43 金 · 无 | 15/0/2 → 16/0/2 |
| 1 | 5 | (2, 5) | 弱怪 | 蟾蜍蝌蚪（`TOADPOLES_WEAK`） 胜 55 → 54 HP | 55/80 · 43 金 · 无 | 54/80 · 58 金 · 流动铜液 | 16/0/2 → 17/0/2 |
| 1 | 6 | (2, 6) | 普通 | 穿着一件大衣的两只地精（`GREMLIN_MERC_NORMAL`） 胜 54 → 47 HP | 54/80 · 58 金 · 流动铜液 | 47/80 · 18 金 · 无 | 17/0/2 → 18/0/2 |
| 1 | 7 | (3, 7) | 营火 | 无 | 47/80 · 18 金 · 无 | 71/80 · 18 金 · 无 | 18/0/2 → 18/0/2 |
| 1 | 8 | (3, 8) | 商店 | 无 | 71/80 · 18 金 · 无 | 71/80 · 18 金 · 无 | 18/0/2 → 18/0/2 |
| 1 | 9 | (2, 9) | 无 | 无 | 71/80 · 55 金 · 无 | 71/80 · 55 金 · 无 | 18/0/2 → 18/0/3 |
| 1 | 10 | (2, 10) | 商店 | 无 | 71/80 · 55 金 · 无 | 71/80 · 6 金 · 攻击药水 | 18/0/3 → 18/0/3 |
| 1 | 11 | (2, 11) | 营火 | 无 | 71/80 · 6 金 · 攻击药水 | 80/80 · 6 金 · 攻击药水 | 18/0/3 → 18/0/3 |
| 1 | 12 | (2, 12) | 事件 `SunkenTreasury` | 无 | 80/80 · 6 金 · 攻击药水 | 80/80 · 69 金 · 攻击药水 | 18/0/3 → 18/0/3 |
| 1 | 13 | (3, 13) | 普通 | 许多噬尸蛞蝓（`CORPSE_SLUGS_NORMAL`） 胜 80 → 80 HP | 80/80 · 69 金 · 攻击药水 | 80/80 · 82 金 · 无 | 18/0/3 → 19/0/3 |
| 1 | 14 | (4, 14) | 商店 | 无 | 80/80 · 82 金 · 无 | 80/80 · 5 金 · 火焰药水 | 19/0/3 → 20/0/3 |
| 1 | 15 | (4, 15) | 营火 | 无 | 80/80 · 5 金 · 火焰药水 | 80/80 · 5 金 · 火焰药水 | 20/0/3 → 20/1/3 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 灵魂异鱼（`SOUL_FYSH_BOSS`） 胜 80 → 48 HP | 80/80 · 5 金 · 火焰药水 | 73/80 · 80 金 · 无 | 20/1/3 → 21/1/3 |
| 2 | 16 | 无 | 无 | 无 | 73/80 · 80 金 · 无 | 73/80 · 80 金 · 无 | 21/1/4 → 21/1/4 |
| 2 | 17 | (2, 1) | 弱怪 | 偷窃草蜢（`THIEVING_HOPPER_WEAK`） 胜 73 → 51 HP | 73/80 · 80 金 · 无 | 51/80 · 92 金 · 爆炸安瓿 | 21/1/4 → 22/2/4 |
| 2 | 18 | (2, 2) | 事件 `Symbiote` | 无 | 51/80 · 92 金 · 爆炸安瓿 | 51/80 · 92 金 · 爆炸安瓿 | 22/2/4 → 22/2/4 |
| 2 | 19 | (2, 3) | 弱怪 | 外骨骼虫（`EXOSKELETONS_WEAK`） 胜 51 → 53 HP | 51/80 · 92 金 · 爆炸安瓿 | 53/80 · 99 金 · 无 | 22/2/4 → 23/3/4 |
| 2 | 20 | (1, 4) | 事件 `MuseumOfTorture` | 无 | 53/80 · 99 金 · 无 | 53/80 · 99 金 · 无 | 23/3/4 → 24/3/5 |
| 2 | 21 | (0, 5) | 营火 | 无 | 53/80 · 99 金 · 无 | 77/80 · 99 金 · 无 | 24/3/5 → 24/3/5 |
| 2 | 22 | (0, 6) | 普通 | 一群异螨（`MYTES_NORMAL`） 胜 77 → 63 HP | 77/80 · 99 金 · 无 | 63/80 · 106 金 · 能力药水 | 24/3/5 → 25/3/5 |
| 2 | 23 | (1, 7) | 精英 | 蜂群术士（`ENTOMANCER_ELITE`） 胜 63 → 25 HP | 63/80 · 106 金 · 能力药水 | 25/80 · 134 金 · 鲜血药水 | 25/3/5 → 25/3/6 |
| 2 | 24 | (2, 8) | 无 | 无 | 25/80 · 172 金 · 鲜血药水 | 25/80 · 172 金 · 鲜血药水 | 25/3/6 → 25/3/7 |
| 2 | 25 | (2, 9) | 普通 | 熟睡派对（`SLUMBERING_BEETLE_NORMAL`） 胜 25 → 24 HP | 25/80 · 172 金 · 鲜血药水 | 24/80 · 181 金 · 缚魂药水 | 25/3/7 → 25/3/7 |
| 2 | 26 | (3, 10) | 精英 | 感染棱柱（`INFESTED_PRISMS_ELITE`） 胜 24 → 17 HP | 24/80 · 181 金 · 缚魂药水 | 17/80 · 208 金 · 消亡粉末 | 25/3/7 → 25/3/8 |
| 2 | 27 | (4, 11) | 营火 | 无 | 17/80 · 208 金 · 消亡粉末 | 41/80 · 208 金 · 消亡粉末 | 25/3/8 → 25/3/8 |
| 2 | 28 | (4, 12) | 商店 | 无 | 41/80 · 208 金 · 消亡粉末 | 41/80 · 6 金 · 消亡粉末 | 25/3/8 → 25/3/12 |
| 2 | 29 | (4, 13) | 精英 | 残杀千足虫（`DECIMILLIPEDE_ELITE`） 胜 42 → 12 HP | 41/80 · 6 金 · 消亡粉末 | 12/80 · 35 金 · 无 | 25/3/12 → 26/3/13 |
| 2 | 30 | (4, 14) | 营火 | 无 | 12/80 · 35 金 · 无 | 36/80 · 35 金 · 无 | 26/3/13 → 26/3/13 |
| 2 | 31 | (3, 15) | Boss | 无厌沙虫（`THE_INSATIABLE_BOSS`） 死 37 → 0 HP | 36/80 · 35 金 · 无 | 0/80 · 35 金 · 无 | 26/3/13 → 26/3/13 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 80/80，金币 5，药水 0号 火焰药水，20 张牌 / 1 张已升级，3 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、轰鸣海螺〔计数 0〕、百年积木〔计数 0〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 48/80，金币 5，药水 无，20 张牌 / 1 张已升级，3 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、轰鸣海螺〔计数 0〕、百年积木〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 73/80，金币 80，药水 无，21 张牌 / 1 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、恶魔形态（`DemonFormCard`）〔费 3〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、轰鸣海螺〔计数 0〕、百年积木〔计数 0〕、佩尔之肉〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 25/80，金币 106，药水 无，25 张牌 / 3 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、挑衅（`Taunt`）〔费 1，格挡字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕 ×2、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、恶魔形态（`DemonFormCard`）〔费 3〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、上勾拳（`Uppercut`）+〔费 2，伤害字段 13〕、悔恨（`Regret`）〔原生费用 -1〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、轰鸣海螺〔计数 0〕、百年积木〔计数 0〕、佩尔之肉〔计数 0〕、`Thumbscrew`〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 36/80，金币 35，药水 无，26 张牌 / 3 张已升级，13 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕 ×2、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、恶魔形态（`DemonFormCard`）〔费 3〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、上勾拳（`Uppercut`）+〔费 2，伤害字段 13〕、悔恨（`Regret`）〔原生费用 -1〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、轰鸣海螺〔计数 0〕、百年积木〔计数 0〕、佩尔之肉〔计数 0〕、`Thumbscrew`〔计数 0〕、烦人机关盒〔计数 0〕、船夹板〔计数 0〕、餐券〔计数 0〕、异蛇之眼？？？〔计数 0〕、锚？？？〔计数 0〕、小血瓶？？？〔计数 0〕、奥利哈钢？？？〔计数 0〕、吃不完的糖〔计数 —〕

### 真实终止库存

第 2 幕 F31，HP 0/80，金币 35，药水 无，26 张牌 / 3 张已升级，13 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、暴走（`Rampage`）〔费 1，伤害字段 10〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 ×2、挑衅（`Taunt`）〔费 1，格挡字段 6〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕 ×2、铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕、恶魔形态（`DemonFormCard`）〔费 3〕、重锤（`Bludgeon`）〔费 3，伤害字段 32〕、闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕、上勾拳（`Uppercut`）+〔费 2，伤害字段 13〕、悔恨（`Regret`）〔原生费用 -1〕、突破（`Breakthrough`）〔费 1，伤害字段 9〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、轰鸣海螺〔计数 0〕、百年积木〔计数 1〕、佩尔之肉〔计数 0〕、`Thumbscrew`〔计数 0〕、烦人机关盒〔计数 0〕、船夹板〔计数 0〕、餐券〔计数 0〕、异蛇之眼？？？〔计数 0〕、锚？？？〔计数 0〕、小血瓶？？？〔计数 0〕、奥利哈钢？？？〔计数 0〕、吃不完的糖〔计数 0〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s19"></a>
### 卡奖 · 步 19 · 第 1 幕 F1

HP 51/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.301549 | 未选 |
| 1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | [御血术](../cards.md#card-hemokinesis) · Hemokinesis (Uncommon, 1 energy, 15/20 damage). Lose 2 HP. | 合法 | 0.309073 | 实际选择 |
| 2 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.280898 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.262935 | 未选 |

**实际结算** · 牌组 + 御血术〔费 1，伤害字段 15〕 ×1。

<a id="s40"></a>
### 卡奖 · 步 40 · 第 1 幕 F4

HP 55/80，金币 32，药水 无，15 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.666700 | 未选 |
| 1 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | [剑柄打击](../cards.md#card-pommelstrike) · Pommel Strike (Common, 1 energy, 9 damage, draw 1). | 合法 | 0.732003 | 未选 |
| 2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.733361 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.709713 | 未选 |

**实际结算** · 牌组 + 挑衅〔费 1，格挡字段 6〕 ×1。

<a id="s55"></a>
### 卡奖 · 步 55 · 第 1 幕 F5

HP 54/80，金币 43，药水 0号 流动铜液，16 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.743346 | 未选 |
| 1 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.786893 | 未选 |
| 2 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.802984 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.784073 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="s76"></a>
### 卡奖 · 步 76 · 第 1 幕 F6

HP 47/80，金币 18，药水 无，17 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 旋风斩（`Whirlwind`）〔原生费用 -1，伤害字段 5〕 | [旋风斩](../cards.md#card-whirlwind) | 合法 | 0.730147 | 未选 |
| 1 | 岩石铠甲（`StoneArmor`）〔费 1〕 | [岩石铠甲](../cards.md#card-stonearmor) · Stone Armor (Uncommon, 1 energy, Power). | 合法 | 0.773530 | 未选 |
| 2 | 无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕 | [无情猛攻](../cards.md#card-unrelenting) · 攻击单个敌人，使下一张攻击免费。 | 合法 | 0.834310 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.760636 | 未选 |

**实际结算** · 牌组 + 无情猛攻〔费 2，伤害字段 14〕 ×1。

<a id="s109"></a>
### 卡奖 · 步 109 · 第 1 幕 F13

HP 80/80，金币 69，药水 无，18 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击、无情猛攻

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 放血（`Bloodletting`）〔费 0〕 | [放血](../cards.md#card-bloodletting) · Bloodletting (Common, 0 energy). Lose 3 HP, gain 2 energy. | 合法 | 0.724056 | 未选 |
| 1 | 重锤（`Bludgeon`）〔费 3，伤害字段 32〕 | [重锤](../cards.md#card-bludgeon) · Bludgeon (Uncommon, 3 energy, 32 damage). Pure single-target damage. | 合法 | 0.835244 | 实际选择 |
| 2 | 凶恶（`ViciousCard`）〔费 1〕 | [凶恶](../cards.md#card-viciouscard) · Vicious (Uncommon, 1 energy, Power). | 合法 | 0.721070 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.769429 | 未选 |

**实际结算** · 牌组 + 重锤〔费 3，伤害字段 32〕 ×1。

<a id="s151"></a>
### 卡奖 · 步 151 · 第 1 幕 F16

HP 48/80，金币 5，药水 无，20 张牌 / 1 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击+、无情猛攻、重锤、铁斩波

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 恶魔形态（`DemonFormCard`）〔费 3〕 | [恶魔形态](../cards.md#card-demonformcard) · Demon Form (Rare, 3 energy, Power). +2 Strength each turn. | 合法 | 0.818621 | 实际选择 |
| 1 | 地狱狂徒（`HellraiserCard`）〔费 2〕 | [地狱狂徒](../cards.md#card-hellraisercard) · Hellraiser (Rare, 2 energy, Power). | 合法 | 0.707206 | 未选 |
| 2 | 主宰（`Dominate`）〔费 1〕 | [主宰](../cards.md#card-dominate) · Dominate (Uncommon, 1 energy, Skill, Enemy). | 合法 | 0.681462 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.597535 | 未选 |

**实际结算** · 牌组 + 恶魔形态〔费 3〕 ×1。

<a id="s174"></a>
### 卡奖 · 步 174 · 第 2 幕 F17

HP 51/80，金币 80，药水 0号 爆炸安瓿，21 张牌 / 1 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击+、无情猛攻、铁斩波、恶魔形态、重锤

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.787187 | 未选 |
| 1 | 闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.845512 | 实际选择 |
| 2 | 战栗（`Tremble`）〔费 1〕 | [战栗](../cards.md#card-tremble) · Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak). | 合法 | 0.803733 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.804214 | 未选 |

**实际结算** · 牌组 + 闪电霹雳+〔费 1，伤害字段 7〕 ×1。

<a id="s193"></a>
### 卡奖 · 步 193 · 第 2 幕 F19

HP 53/80，金币 92，药水 无，22 张牌 / 2 张已升级，4 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击+、无情猛攻 ×2、铁斩波、恶魔形态、重锤、闪电霹雳+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.753960 | 未选 |
| 1 | 上勾拳（`Uppercut`）+〔费 2，伤害字段 13〕 | [上勾拳](../cards.md#card-uppercut) · Uppercut (Uncommon, 2 energy, 13 damage + Weak 1 + Vulnerable 1). | 合法 | 0.814082 | 实际选择 |
| 2 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.715301 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.751397 | 未选 |

**实际结算** · 牌组 + 上勾拳+〔费 2，伤害字段 13〕 ×1。

<a id="s215"></a>
### 卡奖 · 步 215 · 第 2 幕 F22

HP 63/80，金币 99，药水 无，24 张牌 / 3 张已升级，5 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击+、无情猛攻 ×2、铁斩波、恶魔形态、重锤、闪电霹雳+、上勾拳+、悔恨

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.814050 | 未选 |
| 1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.820172 | 实际选择 |
| 2 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | [御血术](../cards.md#card-hemokinesis) · Hemokinesis (Uncommon, 1 energy, 15/20 damage). Lose 2 HP. | 合法 | 0.769614 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.818678 | 未选 |

**实际结算** · 牌组 + 突破〔费 1，伤害字段 9〕 ×1。

<a id="s234"></a>
### 卡奖 · 步 234 · 第 2 幕 F23

HP 25/80，金币 106，药水 无，25 张牌 / 3 张已升级，6 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击+、无情猛攻 ×2、铁斩波、恶魔形态、重锤、闪电霹雳+、上勾拳+、悔恨、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 重锤（`Bludgeon`）〔费 3，伤害字段 32〕 | [重锤](../cards.md#card-bludgeon) · Bludgeon (Uncommon, 3 energy, 32 damage). Pure single-target damage. | 合法 | 0.423252 | 未选 |
| 1 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | [邪眼](../cards.md#card-evileye) · Evil Eye (Uncommon, 1 energy, 8 block, Self). | 合法 | 0.480110 | 未选 |
| 2 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.451071 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.484777 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s261"></a>
### 卡奖 · 步 261 · 第 2 幕 F25

HP 24/80，金币 172，药水 无，25 张牌 / 3 张已升级，7 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击+、无情猛攻 ×2、铁斩波、恶魔形态、重锤、闪电霹雳+、上勾拳+、悔恨、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 凶恶（`ViciousCard`）〔费 1〕 | [凶恶](../cards.md#card-viciouscard) · Vicious (Uncommon, 1 energy, Power). | 合法 | 0.484298 | 未选 |
| 1 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.492480 | 未选 |
| 2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.500362 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.516289 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s282"></a>
### 卡奖 · 步 282 · 第 2 幕 F26

HP 17/80，金币 181，药水 无，25 张牌 / 3 张已升级，8 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击+、无情猛攻 ×2、铁斩波、恶魔形态、重锤、闪电霹雳+、上勾拳+、悔恨、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 被遗忘的仪式（`ForgottenRitual`）〔费 1〕 | [被遗忘的仪式](../cards.md#card-forgottenritual) · 本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。 | 合法 | 0.589628 | 未选 |
| 1 | 添柴（`Stoke`）〔费 1〕 | [添柴](../cards.md#card-stoke) · 消耗手牌，随后按消耗张数生成该职业的牌。升级后生成牌升级。 | 合法 | 0.607827 | 未选 |
| 2 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.614376 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.618319 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s314"></a>
### 卡奖 · 步 314 · 第 2 幕 F29

HP 12/80，金币 6，药水 无，25 张牌 / 3 张已升级，13 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、御血术、暴走、愤怒、双重打击、挑衅、预备打击+、无情猛攻 ×2、铁斩波、恶魔形态、重锤、闪电霹雳+、上勾拳+、悔恨、突破

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.773654 | 未选 |
| 1 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | [邪眼](../cards.md#card-evileye) · Evil Eye (Uncommon, 1 energy, 8 block, Self). | 合法 | 0.795323 | 未选 |
| 2 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.809620 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.805794 | 未选 |

**实际结算** · 牌组 + 双重打击〔费 1，伤害字段 5〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 轰鸣海螺 无 → (None, True)

<a id="s18"></a>
### 步 18 · 第 1 幕 F1 · 战后奖励

HP 51/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/WeakPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/WeakPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s20"></a>
### 步 20 · 第 1 幕 F1 · 战后奖励

HP 51/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/WeakPotion、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/WeakPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/WeakPotion
- **结算** · 药水 无 → 虚弱药水

<a id="s21"></a>
### 步 21 · 第 1 幕 F1 · 战后奖励

HP 51/80，金币 99，药水 0号 虚弱药水，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 99 → 110

<a id="s23"></a>
### 步 23 · 第 1 幕 F2 · 商店

HP 51/80，金币 110，药水 0号 虚弱药水，12 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 49 | 可买 |  |
| cards/1 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | 78 | 可买 |  |
| cards/2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 24 | 可买 | 特价 |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 48 | 可买 |  |
| cards/4 | 燃烧（`Inflame`）〔费 1〕 | 75 | 可买 |  |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 90 | 可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 167 | 当前不可买 |  |
| relics/0 | 开心小花（`HappyFlower`） | 191 | 当前不可买 |  |
| relics/1 | 铲子（`Shovel`） | 252 | 当前不可买 |  |
| relics/2 | 熔岩灯（`LavaLamp`） | 185 | 当前不可买 |  |
| potions/0 | 格挡药水（`BlockPotion`） | 51 | 可买 |  |
| potions/1 | 能力药水（`PowerPotion`） | 48 | 可买 |  |
| potions/2 | 易伤药水（`VulnerablePotion`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 11 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 余烬〔费 2，伤害字段 18〕 · 49 金币、`ShopBuyCard { idx: 1 }` · 暴走〔费 1，伤害字段 10〕 · 78 金币、`ShopBuyCard { idx: 2 }` · 血墙〔费 2，格挡字段 16〕 · 24 金币、`ShopBuyCard { idx: 3 }` · 破灭〔费 1〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 燃烧〔费 1〕 · 75 金币、`ShopBuyCard { idx: 5 }` · 究极打击〔费 1，伤害字段 14〕 · 90 金币、`ShopBuyPotion { idx: 0 }` · 格挡药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 能力药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 易伤药水 · 48 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 御血术〔费 1，伤害字段 15〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 1 }` · 暴走〔费 1，伤害字段 10〕 · 78 金币
- **结算** · 金币 110 → 32 · 牌组 + 暴走〔费 1，伤害字段 10〕 ×1

<a id="s24"></a>
### 步 24 · 第 1 幕 F2 · 商店

HP 51/80，金币 32，药水 0号 虚弱药水，13 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 49 | 当前不可买 |  |
| cards/1 | 暴走（`Rampage`）〔费 1，伤害字段 10〕 | 999999 | 当前不可买 |  |
| cards/2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 24 | 可买 | 特价 |
| cards/3 | 破灭（`Havoc`）〔费 1〕 | 48 | 当前不可买 |  |
| cards/4 | 燃烧（`Inflame`）〔费 1〕 | 75 | 当前不可买 |  |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 90 | 当前不可买 |  |
| cards/6 | 秘密技法（`SecretTechnique`）〔费 0〕 | 167 | 当前不可买 |  |
| relics/0 | 开心小花（`HappyFlower`） | 191 | 当前不可买 |  |
| relics/1 | 铲子（`Shovel`） | 252 | 当前不可买 |  |
| relics/2 | 熔岩灯（`LavaLamp`） | 185 | 当前不可买 |  |
| potions/0 | 格挡药水（`BlockPotion`） | 51 | 当前不可买 |  |
| potions/1 | 能力药水（`PowerPotion`） | 48 | 当前不可买 |  |
| potions/2 | 易伤药水（`VulnerablePotion`） | 48 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 血墙〔费 2，格挡字段 16〕 · 24 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s26"></a>
### 步 26 · 第 1 幕 F3 · 事件 `RoomFullOfCheese`

HP 51/80，金币 32，药水 0号 虚弱药水，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `EventChoice { idx: 0 }` · gorge · Pick 2 of 8 common cards.、`EventChoice { idx: 1 }` · search · Take 14 damage, gain Chosen Cheese relic.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · gorge · Pick 2 of 8 common cards.
- **结算** · 公开库存相同

<a id="s27"></a>
### 步 27 · 第 1 幕 F3 · 地图

HP 51/80，金币 32，药水 0号 虚弱药水，13 张牌 / 0 张已升级，2 件遗物。

- **当时公开的 grant** · `[{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":18,"enchantments":[],"keywords":"None","kind":"Cinder","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":5,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"IronWave","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}]`
- **可选** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 3 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":18,"enchantments":[],"keywords":"None","kind":"Cinder","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 6 }` · `{"affliction":"None","base_cost":1,"block":5,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"IronWave","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 7 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`
- **实际** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":0,"block":0,"card_type":"Attack","cost":0,"cost_modifiers":[],"damage":6,"enchantments":[],"keywords":"None","kind":"Anger","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`
- **结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1

<a id="s28"></a>
### 步 28 · 第 1 幕 F3 · 地图

HP 51/80，金币 32，药水 0号 虚弱药水，14 张牌 / 0 张已升级，2 件遗物。

- **当时公开的 grant** · `[{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]},{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":18,"enchantments":[],"keywords":"None","kind":"Cinder","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":5,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"IronWave","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]},{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}]`
- **可选** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 1 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Tremble","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 2 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"BodySlam","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 3 }` · `{"affliction":"None","base_cost":1,"block":5,"card_type":"Skill","cost":1,"cost_modifiers":[],"damage":0,"enchantments":[],"keywords":"None","kind":"Armaments","level":0,"replay":0,"tags":"CardTags(0)","target":"Self_","variables":[]}`、`GrantDeckCard { idx: 4 }` · `{"affliction":"None","base_cost":2,"block":0,"card_type":"Attack","cost":2,"cost_modifiers":[],"damage":18,"enchantments":[],"keywords":"None","kind":"Cinder","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 5 }` · `{"affliction":"None","base_cost":1,"block":5,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"IronWave","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`、`GrantDeckCard { idx: 6 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":10,"enchantments":[],"keywords":"None","kind":"MoltenFist","level":0,"replay":0,"tags":"CardTags(0)","target":"Enemy","variables":[]}`
- **实际** · `GrantDeckCard { idx: 0 }` · `{"affliction":"None","base_cost":1,"block":0,"card_type":"Attack","cost":1,"cost_modifiers":[],"damage":5,"enchantments":[],"keywords":"None","kind":"TwinStrike","level":0,"replay":0,"tags":"CardTags(1)","target":"Enemy","variables":[]}`
- **结算** · 牌组 + 双重打击〔费 1，伤害字段 5〕 ×1

<a id="s39"></a>
### 步 39 · 第 1 幕 F4 · 战后奖励

HP 55/80，金币 32，药水 无，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s41"></a>
### 步 41 · 第 1 幕 F4 · 战后奖励

HP 55/80，金币 32，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 32 → 43

<a id="s53"></a>
### 步 53 · 第 1 幕 F5 · 战后奖励

HP 54/80，金币 43，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 1 }` · Potion/LiquidBronze、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 1 }` · Potion/LiquidBronze、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/LiquidBronze
- **结算** · 药水 无 → 流动铜液

<a id="s54"></a>
### 步 54 · 第 1 幕 F5 · 战后奖励

HP 54/80，金币 43，药水 0号 流动铜液，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/15、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s56"></a>
### 步 56 · 第 1 幕 F5 · 战后奖励

HP 54/80，金币 43，药水 0号 流动铜液，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/15、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/15
- **结算** · 金币 43 → 58

<a id="s75"></a>
### 步 75 · 第 1 幕 F6 · 战后奖励

HP 47/80，金币 18，药水 无，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · CardPick
- **结算** · 公开库存相同

<a id="s78"></a>
### 步 78 · 第 1 幕 F7 · 营火

HP 47/80，金币 18，药水 无，18 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 47 → 71

<a id="s80"></a>
### 步 80 · 第 1 幕 F8 · 商店

HP 71/80，金币 18，药水 无，18 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 77 | 当前不可买 |  |
| cards/1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 52 | 当前不可买 |  |
| cards/2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | 49 | 当前不可买 |  |
| cards/3 | 巨像（`ColossusCard`）〔费 1，格挡字段 4〕 | 36 | 当前不可买 | 特价 |
| cards/4 | 地狱狂徒（`HellraiserCard`）〔费 2〕 | 156 | 当前不可买 |  |
| cards/5 | 箭雨（`Salvo`）〔费 1，伤害字段 10〕 | 87 | 当前不可买 |  |
| cards/6 | `MyShinies`〔费 1，伤害字段 1〕 | 180 | 当前不可买 |  |
| relics/0 | 不安油灯（`UnsettlingLamp`） | 251 | 当前不可买 |  |
| relics/1 | 弹珠袋（`BagOfMarbles`） | 156 | 当前不可买 |  |
| relics/2 | 工具箱（`Toolbox`） | 214 | 当前不可买 |  |
| potions/0 | 格挡药水（`BlockPotion`） | 50 | 当前不可买 |  |
| potions/1 | 异鱼之油（`FyshOil`） | 78 | 当前不可买 |  |
| potions/2 | 肌肉药水（`FlexPotion`） | 50 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s82"></a>
### 步 82 · 第 1 幕 F9 · 战后奖励

HP 71/80，金币 55，药水 无，18 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/CentennialPuzzle、`SkipReward { idx: 0 }` · Chest/CentennialPuzzle、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/CentennialPuzzle
- **结算** · 遗物 百年积木 无 → (None, True)

<a id="s84"></a>
### 步 84 · 第 1 幕 F10 · 商店

HP 71/80，金币 55，药水 无，18 张牌 / 0 张已升级，3 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 欺凌（`Bully`）〔费 0，伤害字段 4〕 | 74 | 当前不可买 |  |
| cards/1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 51 | 可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 24 | 可买 | 特价 |
| cards/3 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | 74 | 当前不可买 |  |
| cards/4 | 撕裂（`RuptureCard`）〔费 1〕 | 78 | 当前不可买 |  |
| cards/5 | 心神不宁（`Restlessness`）〔费 0〕 | 88 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 171 | 当前不可买 |  |
| relics/0 | 斗篷扣（`CloakClasp`） | 245 | 当前不可买 |  |
| relics/1 | 小血瓶（`BloodVial`） | 181 | 当前不可买 |  |
| relics/2 | 王室印章（`RoyalStamp`） | 190 | 当前不可买 |  |
| potions/0 | 能量药水（`EnergyPotion`） | 50 | 可买 |  |
| potions/1 | 流动铜液（`LiquidBronze`） | 75 | 当前不可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 49 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 1 }` · 飞剑回旋镖〔费 1，伤害字段 3〕 · 51 金币、`ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 24 金币、`ShopBuyPotion { idx: 0 }` · 能量药水 · 50 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 49 金币、`LeaveShop`
- **实际** · `ShopBuyPotion { idx: 2 }` · 攻击药水 · 49 金币
- **结算** · 金币 55 → 6 · 药水 无 → 攻击药水

<a id="s85"></a>
### 步 85 · 第 1 幕 F10 · 商店

HP 71/80，金币 6，药水 0号 攻击药水，18 张牌 / 0 张已升级，3 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 欺凌（`Bully`）〔费 0，伤害字段 4〕 | 74 | 当前不可买 |  |
| cards/1 | 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕 | 51 | 当前不可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 24 | 当前不可买 | 特价 |
| cards/3 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | 74 | 当前不可买 |  |
| cards/4 | 撕裂（`RuptureCard`）〔费 1〕 | 78 | 当前不可买 |  |
| cards/5 | 心神不宁（`Restlessness`）〔费 0〕 | 88 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 171 | 当前不可买 |  |
| relics/0 | 斗篷扣（`CloakClasp`） | 245 | 当前不可买 |  |
| relics/1 | 小血瓶（`BloodVial`） | 181 | 当前不可买 |  |
| relics/2 | 王室印章（`RoyalStamp`） | 190 | 当前不可买 |  |
| potions/0 | 能量药水（`EnergyPotion`） | 50 | 当前不可买 |  |
| potions/1 | 流动铜液（`LiquidBronze`） | 75 | 当前不可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 999999 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s87"></a>
### 步 87 · 第 1 幕 F11 · 营火

HP 71/80，金币 6，药水 0号 攻击药水，18 张牌 / 0 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 71 → 80

<a id="s89"></a>
### 步 89 · 第 1 幕 F12 · 事件 `SunkenTreasury`

HP 80/80，金币 6，药水 0号 攻击药水，18 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · first_chest · Gain 63 gold.、`EventChoice { idx: 1 }` · second_chest · Gain 345 gold + Greed curse.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · first_chest · Gain 63 gold.
- **结算** · 金币 6 → 69

<a id="s108"></a>
### 步 108 · 第 1 幕 F13 · 战后奖励

HP 80/80，金币 69，药水 无，18 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s110"></a>
### 步 110 · 第 1 幕 F13 · 战后奖励

HP 80/80，金币 69，药水 无，19 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 69 → 82

<a id="s112"></a>
### 步 112 · 第 1 幕 F14 · 商店

HP 80/80，金币 82，药水 无，19 张牌 / 0 张已升级，3 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 25 | 可买 | 特价 |
| cards/1 | 扯碎（`TearAsunder`）〔费 2，伤害字段 5〕 | 155 | 当前不可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 48 | 可买 |  |
| cards/3 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 51 | 可买 |  |
| cards/4 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | 74 | 可买 |  |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 89 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 180 | 当前不可买 |  |
| relics/0 | 水银沙漏（`MercuryHourglass`） | 233 | 当前不可买 |  |
| relics/1 | 皇家枕头（`RegalPillow`） | 182 | 当前不可买 |  |
| relics/2 | 木札（`Kifuda`） | 193 | 当前不可买 |  |
| potions/0 | 技能药水（`SkillPotion`） | 51 | 可买 |  |
| potions/1 | 固化药水（`Fortifier`） | 79 | 可买 |  |
| potions/2 | 火焰药水（`FirePotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 · 25 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 48 金币、`ShopBuyCard { idx: 3 }` · 血墙〔费 2，格挡字段 16〕 · 51 金币、`ShopBuyCard { idx: 4 }` · 无惧疼痛〔费 1〕 · 74 金币、`ShopBuyPotion { idx: 0 }` · 技能药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 固化药水 · 79 金币、`ShopBuyPotion { idx: 2 }` · 火焰药水 · 52 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 0 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 · 25 金币
- **结算** · 金币 82 → 57 · 牌组 + 铁斩波〔费 1，伤害字段 5，格挡字段 5〕 ×1

<a id="s113"></a>
### 步 113 · 第 1 幕 F14 · 商店

HP 80/80，金币 57，药水 无，20 张牌 / 0 张已升级，3 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 999999 | 当前不可买 | 特价 |
| cards/1 | 扯碎（`TearAsunder`）〔费 2，伤害字段 5〕 | 155 | 当前不可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 48 | 可买 |  |
| cards/3 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 51 | 可买 |  |
| cards/4 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | 74 | 当前不可买 |  |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 89 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 180 | 当前不可买 |  |
| relics/0 | 水银沙漏（`MercuryHourglass`） | 233 | 当前不可买 |  |
| relics/1 | 皇家枕头（`RegalPillow`） | 182 | 当前不可买 |  |
| relics/2 | 木札（`Kifuda`） | 193 | 当前不可买 |  |
| potions/0 | 技能药水（`SkillPotion`） | 51 | 可买 |  |
| potions/1 | 固化药水（`Fortifier`） | 79 | 当前不可买 |  |
| potions/2 | 火焰药水（`FirePotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 48 金币、`ShopBuyCard { idx: 3 }` · 血墙〔费 2，格挡字段 16〕 · 51 金币、`ShopBuyPotion { idx: 0 }` · 技能药水 · 51 金币、`ShopBuyPotion { idx: 2 }` · 火焰药水 · 52 金币、`LeaveShop`
- **实际** · `ShopBuyPotion { idx: 2 }` · 火焰药水 · 52 金币
- **结算** · 金币 57 → 5 · 药水 无 → 火焰药水

<a id="s114"></a>
### 步 114 · 第 1 幕 F14 · 商店

HP 80/80，金币 5，药水 0号 火焰药水，20 张牌 / 0 张已升级，3 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | 999999 | 当前不可买 | 特价 |
| cards/1 | 扯碎（`TearAsunder`）〔费 2，伤害字段 5〕 | 155 | 当前不可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 48 | 当前不可买 |  |
| cards/3 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | 51 | 当前不可买 |  |
| cards/4 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | 74 | 当前不可买 |  |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 89 | 当前不可买 |  |
| cards/6 | 战略大师（`MasterOfStrategy`）〔费 0〕 | 180 | 当前不可买 |  |
| relics/0 | 水银沙漏（`MercuryHourglass`） | 233 | 当前不可买 |  |
| relics/1 | 皇家枕头（`RegalPillow`） | 182 | 当前不可买 |  |
| relics/2 | 木札（`Kifuda`） | 193 | 当前不可买 |  |
| potions/0 | 技能药水（`SkillPotion`） | 51 | 当前不可买 |  |
| potions/1 | 固化药水（`Fortifier`） | 79 | 当前不可买 |  |
| potions/2 | 火焰药水（`FirePotion`） | 999999 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s116"></a>
### 步 116 · 第 1 幕 F15 · 营火

HP 80/80，金币 5，药水 0号 火焰药水，20 张牌 / 0 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s117"></a>
### 步 117 · 第 1 幕 F15 · 营火

HP 80/80，金币 5，药水 0号 火焰药水，20 张牌 / 0 张已升级，3 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 御血术〔费 1，伤害字段 15〕、`SmithCard { idx: 12 }` · 暴走〔费 1，伤害字段 10〕、`SmithCard { idx: 13 }` · 愤怒〔费 0，伤害字段 6〕、`SmithCard { idx: 14 }` · 双重打击〔费 1，伤害字段 5〕、`SmithCard { idx: 15 }` · 挑衅〔费 1，格挡字段 6〕、`SmithCard { idx: 16 }` · 预备打击〔费 1，伤害字段 7〕、`SmithCard { idx: 17 }` · 无情猛攻〔费 2，伤害字段 14〕、`SmithCard { idx: 18 }` · 重锤〔费 3，伤害字段 32〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 15 }` · 挑衅〔费 1，格挡字段 6〕
- **结算** · 牌组 − 预备打击〔费 1，伤害字段 7〕 ×1、+ 预备打击+〔费 1，伤害字段 9〕 ×1

<a id="s150"></a>
### 步 150 · 第 1 幕 F16 · 战后奖励

HP 48/80，金币 5，药水 无，20 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s152"></a>
### 步 152 · 第 1 幕 F16 · 战后奖励

HP 48/80，金币 5，药水 无，21 张牌 / 1 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 48 → 73 · 金币 5 → 80

<a id="s153"></a>
### 步 153 · 第 1 幕 F16 · Boss 奖励

HP 73/80，金币 80，药水 无，21 张牌 / 1 张已升级，3 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 佩尔之肉、`PickBossRelic { idx: 1 }` · 佩尔之牙、`PickBossRelic { idx: 2 }` · 佩尔的士兵
- **实际** · `PickBossRelic { idx: 0 }` · 佩尔之肉
- **结算** · 遗物 佩尔之肉 无 → (None, True)

<a id="s171"></a>
### 步 171 · 第 2 幕 F17 · 战后奖励

HP 51/80，金币 80，药水 无，20 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/ExplosiveAmpoule、`TakeReward { idx: 2 }` · Card/Bludgeon/false、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/ExplosiveAmpoule、`SkipReward { idx: 2 }` · Card/Bludgeon/false、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Card/Bludgeon/false
- **结算** · 牌组 + 重锤〔费 3，伤害字段 32〕 ×1

<a id="s172"></a>
### 步 172 · 第 2 幕 F17 · 战后奖励

HP 51/80，金币 80，药水 无，21 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Potion/ExplosiveAmpoule、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Potion/ExplosiveAmpoule、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/ExplosiveAmpoule
- **结算** · 药水 无 → 爆炸安瓿

<a id="s173"></a>
### 步 173 · 第 2 幕 F17 · 战后奖励

HP 51/80，金币 80，药水 0号 爆炸安瓿，21 张牌 / 1 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s175"></a>
### 步 175 · 第 2 幕 F17 · 战后奖励

HP 51/80，金币 80，药水 0号 爆炸安瓿，22 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 80 → 92

<a id="s177"></a>
### 步 177 · 第 2 幕 F18 · 事件 `Symbiote`

HP 51/80，金币 92，药水 0号 爆炸安瓿，22 张牌 / 2 张已升级，4 件遗物。

- **可选** · `EventChoice { idx: 0 }` · approach · Enchant a card with Corrupted.、`EventChoice { idx: 1 }` · kill_fire · Transform 1 card.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 1 }` · kill_fire · Transform 1 card.
- **结算** · 公开库存相同

<a id="s178"></a>
### 步 178 · 第 2 幕 F18 · 地图

HP 51/80，金币 92，药水 0号 爆炸安瓿，22 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TransformDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`TransformDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`TransformDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`TransformDeckCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`TransformDeckCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`TransformDeckCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`TransformDeckCard { idx: 11 }` · 御血术〔费 1，伤害字段 15〕、`TransformDeckCard { idx: 12 }` · 暴走〔费 1，伤害字段 10〕、`TransformDeckCard { idx: 13 }` · 愤怒〔费 0，伤害字段 6〕、`TransformDeckCard { idx: 14 }` · 双重打击〔费 1，伤害字段 5〕、`TransformDeckCard { idx: 15 }` · 挑衅〔费 1，格挡字段 6〕、`TransformDeckCard { idx: 16 }` · 预备打击+〔费 1，伤害字段 9〕、`TransformDeckCard { idx: 17 }` · 无情猛攻〔费 2，伤害字段 14〕、`TransformDeckCard { idx: 18 }` · 铁斩波〔费 1，伤害字段 5，格挡字段 5〕、`TransformDeckCard { idx: 19 }` · 恶魔形态〔费 3〕、`TransformDeckCard { idx: 20 }` · 重锤〔费 3，伤害字段 32〕
- **实际** · `TransformDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 打击〔费 1，伤害字段 6〕 ×1、+ 无情猛攻〔费 2，伤害字段 14〕 ×1

<a id="s192"></a>
### 步 192 · 第 2 幕 F19 · 战后奖励

HP 53/80，金币 92，药水 无，22 张牌 / 2 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s194"></a>
### 步 194 · 第 2 幕 F19 · 战后奖励

HP 53/80，金币 92，药水 无，23 张牌 / 3 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 92 → 99

<a id="s196"></a>
### 步 196 · 第 2 幕 F20 · 事件 `MuseumOfTorture`

HP 53/80，金币 99，药水 无，23 张牌 / 3 张已升级，4 件遗物。

- **可选** · `EventChoice { idx: 0 }` · enter
- **实际** · `EventChoice { idx: 0 }` · enter
- **结算** · 公开库存相同

<a id="s197"></a>
### 步 197 · 第 2 幕 F20 · 事件 `MuseumOfTorture`

HP 53/80，金币 99，药水 无，23 张牌 / 3 张已升级，4 件遗物。

- **可选** · `EventChoice { idx: 0 }` · view_display
- **实际** · `EventChoice { idx: 0 }` · view_display
- **结算** · 公开库存相同

<a id="s198"></a>
### 步 198 · 第 2 幕 F20 · 事件 `MuseumOfTorture`

HP 53/80，金币 99，药水 无，23 张牌 / 3 张已升级，4 件遗物。

- **可选** · `EventChoice { idx: 0 }` · take、`EventChoice { idx: 1 }` · break_out
- **实际** · `EventChoice { idx: 0 }` · take
- **结算** · 遗物 `Thumbscrew` 无 → (None, True) · 牌组 + 悔恨〔原生费用 -1〕 ×1

<a id="s200"></a>
### 步 200 · 第 2 幕 F21 · 营火

HP 53/80，金币 99，药水 无，24 张牌 / 3 张已升级，5 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 53 → 77

<a id="s214"></a>
### 步 214 · 第 2 幕 F22 · 战后奖励

HP 63/80，金币 99，药水 无，24 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/PowerPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s216"></a>
### 步 216 · 第 2 幕 F22 · 战后奖励

HP 63/80，金币 99，药水 无，25 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`TakeReward { idx: 1 }` · Potion/PowerPotion、`SkipReward { idx: 0 }` · Gold/7、`SkipReward { idx: 1 }` · Potion/PowerPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/PowerPotion
- **结算** · 药水 无 → 能力药水

<a id="s217"></a>
### 步 217 · 第 2 幕 F22 · 战后奖励

HP 63/80，金币 99，药水 0号 能力药水，25 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/7、`SkipReward { idx: 0 }` · Gold/7、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/7
- **结算** · 金币 99 → 106

<a id="s232"></a>
### 步 232 · 第 2 幕 F23 · 战后奖励

HP 25/80，金币 106，药水 无，25 张牌 / 3 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`TakeReward { idx: 1 }` · Potion/BloodPotion、`TakeReward { idx: 2 }` · Relic/VexingPuzzlebox、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/28、`SkipReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 2 }` · Relic/VexingPuzzlebox、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/VexingPuzzlebox
- **结算** · 遗物 烦人机关盒 无 → (None, True)

<a id="s233"></a>
### 步 233 · 第 2 幕 F23 · 战后奖励

HP 25/80，金币 106，药水 无，25 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`TakeReward { idx: 1 }` · Potion/BloodPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/28、`SkipReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s235"></a>
### 步 235 · 第 2 幕 F23 · 战后奖励

HP 25/80，金币 106，药水 无，25 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`TakeReward { idx: 1 }` · Potion/BloodPotion、`SkipReward { idx: 0 }` · Gold/28、`SkipReward { idx: 1 }` · Potion/BloodPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BloodPotion
- **结算** · 药水 无 → 鲜血药水

<a id="s236"></a>
### 步 236 · 第 2 幕 F23 · 战后奖励

HP 25/80，金币 106，药水 0号 鲜血药水，25 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`SkipReward { idx: 0 }` · Gold/28、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/28
- **结算** · 金币 106 → 134

<a id="s238"></a>
### 步 238 · 第 2 幕 F24 · 战后奖励

HP 25/80，金币 172，药水 0号 鲜血药水，25 张牌 / 3 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/HornCleat、`SkipReward { idx: 0 }` · Chest/HornCleat、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/HornCleat
- **结算** · 遗物 船夹板 无 → (None, True)

<a id="s260"></a>
### 步 260 · 第 2 幕 F25 · 战后奖励

HP 24/80，金币 172，药水 无，25 张牌 / 3 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Potion/PotionOfBinding、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Potion/PotionOfBinding、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s262"></a>
### 步 262 · 第 2 幕 F25 · 战后奖励

HP 24/80，金币 172，药水 无，25 张牌 / 3 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Potion/PotionOfBinding、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Potion/PotionOfBinding、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/PotionOfBinding
- **结算** · 药水 无 → 缚魂药水

<a id="s263"></a>
### 步 263 · 第 2 幕 F25 · 战后奖励

HP 24/80，金币 172，药水 0号 缚魂药水，25 张牌 / 3 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 172 → 181

<a id="s280"></a>
### 步 280 · 第 2 幕 F26 · 战后奖励

HP 17/80，金币 181，药水 无，25 张牌 / 3 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`TakeReward { idx: 1 }` · Potion/PowderedDemise、`TakeReward { idx: 2 }` · Relic/MealTicket、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/27、`SkipReward { idx: 1 }` · Potion/PowderedDemise、`SkipReward { idx: 2 }` · Relic/MealTicket、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/MealTicket
- **结算** · 遗物 餐券 无 → (None, True)

<a id="s281"></a>
### 步 281 · 第 2 幕 F26 · 战后奖励

HP 17/80，金币 181，药水 无，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`TakeReward { idx: 1 }` · Potion/PowderedDemise、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/27、`SkipReward { idx: 1 }` · Potion/PowderedDemise、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s283"></a>
### 步 283 · 第 2 幕 F26 · 战后奖励

HP 17/80，金币 181，药水 无，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`TakeReward { idx: 1 }` · Potion/PowderedDemise、`SkipReward { idx: 0 }` · Gold/27、`SkipReward { idx: 1 }` · Potion/PowderedDemise、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/PowderedDemise
- **结算** · 药水 无 → 消亡粉末

<a id="s284"></a>
### 步 284 · 第 2 幕 F26 · 战后奖励

HP 17/80，金币 181，药水 0号 消亡粉末，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`SkipReward { idx: 0 }` · Gold/27、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/27
- **结算** · 金币 181 → 208

<a id="s286"></a>
### 步 286 · 第 2 幕 F27 · 营火

HP 17/80，金币 208，药水 0号 消亡粉末，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 17 → 41

<a id="s288"></a>
### 步 288 · 第 2 幕 F28 · 商店

HP 41/80，金币 208，药水 0号 消亡粉末，25 张牌 / 3 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 奥利哈钢？？？（`FakeOrichalcum`） | 49 | 可买 |  |
| relics/1 | 古茶具套装？？？（`FakeVenerableTeaSet`） | 44 | 可买 |  |
| relics/2 | 异蛇之眼？？？（`FakeSneckoEye`） | 53 | 可买 |  |
| relics/3 | 锚？？？（`FakeAnchor`） | 44 | 可买 |  |
| relics/4 | 小血瓶？？？（`FakeBloodVial`） | 56 | 可买 |  |
| relics/5 | 李家华夫饼？？？（`FakeLeesWaffle`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `ShopBuyRelic { idx: 0 }` · 奥利哈钢？？？ · 49 金币、`ShopBuyRelic { idx: 1 }` · 古茶具套装？？？ · 44 金币、`ShopBuyRelic { idx: 2 }` · 异蛇之眼？？？ · 53 金币、`ShopBuyRelic { idx: 3 }` · 锚？？？ · 44 金币、`ShopBuyRelic { idx: 4 }` · 小血瓶？？？ · 56 金币、`ShopBuyRelic { idx: 5 }` · 李家华夫饼？？？ · 48 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyRelic { idx: 2 }` · 异蛇之眼？？？ · 53 金币
- **结算** · 金币 208 → 155 · 遗物 异蛇之眼？？？ 无 → (None, True)

<a id="s289"></a>
### 步 289 · 第 2 幕 F28 · 商店

HP 41/80，金币 155，药水 0号 消亡粉末，25 张牌 / 3 张已升级，9 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 奥利哈钢？？？（`FakeOrichalcum`） | 49 | 可买 |  |
| relics/1 | 古茶具套装？？？（`FakeVenerableTeaSet`） | 44 | 可买 |  |
| relics/2 | 异蛇之眼？？？（`FakeSneckoEye`） | 999999 | 当前不可买 |  |
| relics/3 | 锚？？？（`FakeAnchor`） | 44 | 可买 |  |
| relics/4 | 小血瓶？？？（`FakeBloodVial`） | 56 | 可买 |  |
| relics/5 | 李家华夫饼？？？（`FakeLeesWaffle`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `ShopBuyRelic { idx: 0 }` · 奥利哈钢？？？ · 49 金币、`ShopBuyRelic { idx: 1 }` · 古茶具套装？？？ · 44 金币、`ShopBuyRelic { idx: 3 }` · 锚？？？ · 44 金币、`ShopBuyRelic { idx: 4 }` · 小血瓶？？？ · 56 金币、`ShopBuyRelic { idx: 5 }` · 李家华夫饼？？？ · 48 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyRelic { idx: 3 }` · 锚？？？ · 44 金币
- **结算** · 金币 155 → 111 · 遗物 锚？？？ 无 → (None, True)

<a id="s290"></a>
### 步 290 · 第 2 幕 F28 · 商店

HP 41/80，金币 111，药水 0号 消亡粉末，25 张牌 / 3 张已升级，10 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 奥利哈钢？？？（`FakeOrichalcum`） | 49 | 可买 |  |
| relics/1 | 古茶具套装？？？（`FakeVenerableTeaSet`） | 44 | 可买 |  |
| relics/2 | 异蛇之眼？？？（`FakeSneckoEye`） | 999999 | 当前不可买 |  |
| relics/3 | 锚？？？（`FakeAnchor`） | 999999 | 当前不可买 |  |
| relics/4 | 小血瓶？？？（`FakeBloodVial`） | 56 | 可买 |  |
| relics/5 | 李家华夫饼？？？（`FakeLeesWaffle`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `ShopBuyRelic { idx: 0 }` · 奥利哈钢？？？ · 49 金币、`ShopBuyRelic { idx: 1 }` · 古茶具套装？？？ · 44 金币、`ShopBuyRelic { idx: 4 }` · 小血瓶？？？ · 56 金币、`ShopBuyRelic { idx: 5 }` · 李家华夫饼？？？ · 48 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyRelic { idx: 4 }` · 小血瓶？？？ · 56 金币
- **结算** · 金币 111 → 55 · 遗物 小血瓶？？？ 无 → (None, True)

<a id="s291"></a>
### 步 291 · 第 2 幕 F28 · 商店

HP 41/80，金币 55，药水 0号 消亡粉末，25 张牌 / 3 张已升级，11 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 奥利哈钢？？？（`FakeOrichalcum`） | 49 | 可买 |  |
| relics/1 | 古茶具套装？？？（`FakeVenerableTeaSet`） | 44 | 可买 |  |
| relics/2 | 异蛇之眼？？？（`FakeSneckoEye`） | 999999 | 当前不可买 |  |
| relics/3 | 锚？？？（`FakeAnchor`） | 999999 | 当前不可买 |  |
| relics/4 | 小血瓶？？？（`FakeBloodVial`） | 999999 | 当前不可买 |  |
| relics/5 | 李家华夫饼？？？（`FakeLeesWaffle`） | 48 | 可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `ShopBuyRelic { idx: 0 }` · 奥利哈钢？？？ · 49 金币、`ShopBuyRelic { idx: 1 }` · 古茶具套装？？？ · 44 金币、`ShopBuyRelic { idx: 5 }` · 李家华夫饼？？？ · 48 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyRelic { idx: 0 }` · 奥利哈钢？？？ · 49 金币
- **结算** · 金币 55 → 6 · 遗物 奥利哈钢？？？ 无 → (None, True)

<a id="s292"></a>
### 步 292 · 第 2 幕 F28 · 商店

HP 41/80，金币 6，药水 0号 消亡粉末，25 张牌 / 3 张已升级，12 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| relics/0 | 奥利哈钢？？？（`FakeOrichalcum`） | 999999 | 当前不可买 |  |
| relics/1 | 古茶具套装？？？（`FakeVenerableTeaSet`） | 44 | 当前不可买 |  |
| relics/2 | 异蛇之眼？？？（`FakeSneckoEye`） | 999999 | 当前不可买 |  |
| relics/3 | 锚？？？（`FakeAnchor`） | 999999 | 当前不可买 |  |
| relics/4 | 小血瓶？？？（`FakeBloodVial`） | 999999 | 当前不可买 |  |
| relics/5 | 李家华夫饼？？？（`FakeLeesWaffle`） | 48 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 0 | 当前不可用 | 已使用 |

- **可选** · `LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s312"></a>
### 步 312 · 第 2 幕 F29 · 战后奖励

HP 12/80，金币 6，药水 无，25 张牌 / 3 张已升级，12 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/29、`TakeReward { idx: 1 }` · Relic/LastingCandy、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/29、`SkipReward { idx: 1 }` · Relic/LastingCandy、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/LastingCandy
- **结算** · 遗物 吃不完的糖 无 → (None, True)

<a id="s313"></a>
### 步 313 · 第 2 幕 F29 · 战后奖励

HP 12/80，金币 6，药水 无，25 张牌 / 3 张已升级，13 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/29、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/29、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s315"></a>
### 步 315 · 第 2 幕 F29 · 战后奖励

HP 12/80，金币 6，药水 无，26 张牌 / 3 张已升级，13 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/29、`SkipReward { idx: 0 }` · Gold/29、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/29
- **结算** · 金币 6 → 35

<a id="s317"></a>
### 步 317 · 第 2 幕 F30 · 营火

HP 12/80，金币 35，药水 无，26 张牌 / 3 张已升级，13 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 12 → 36

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 幕入口 | (2, 1) 普通战斗（精英 8、营火 9、商店 3、未知 13） · logit 0.4921 / (4, 1) 普通战斗（精英 4、营火 4、商店 1、未知 4） · logit 0.2005 | (2, 1) |
| 22 | 1 | 1 | [2, 1] | (1, 2) 商店（精英 4、营火 6、商店 3、未知 6） · logit 5.8832 / (2, 2) 未知（精英 4、营火 4、商店 1、未知 5） · logit 3.6359 / (3, 2) 普通战斗（精英 4、营火 4、商店 1、未知 5） · logit 0.5565 | (1, 2) |
| 25 | 1 | 2 | [1, 2] | (0, 3) 普通战斗（精英 4、营火 6、商店 2、未知 5） · logit -0.7424 / (1, 3) 未知（精英 3、营火 4、商店 2、未知 5） · logit 0.8783 | (1, 3) |
| 29 | 1 | 3 | [1, 3] | (2, 4) 普通战斗（精英 3、营火 4、商店 2、未知 4） · logit -0.4276 | (2, 4) |
| 42 | 1 | 4 | [2, 4] | (2, 5) 普通战斗（精英 3、营火 4、商店 2、未知 4） · logit -2.4973 | (2, 5) |
| 57 | 1 | 5 | [2, 5] | (2, 6) 普通战斗（精英 3、营火 4、商店 2、未知 4） · logit 2.3177 | (2, 6) |
| 77 | 1 | 6 | [2, 6] | (2, 7) 精英（精英 3、营火 3、商店 1、未知 4） · logit -3.5827 / (3, 7) 营火（精英 2、营火 4、商店 2、未知 4） · logit 13.6957 | (3, 7) |
| 79 | 1 | 7 | [3, 7] | (3, 8) 商店（精英 2、营火 3、商店 2、未知 4） · logit 7.4279 | (3, 8) |
| 81 | 1 | 8 | [3, 8] | (2, 9) 宝箱（精英 2、营火 3、商店 1、未知 4） · logit 6.2077 | (2, 9) |
| 83 | 1 | 9 | [2, 9] | (2, 10) 未知（精英 2、营火 3、商店 1、未知 4） · logit 7.6472 | (2, 10) |
| 86 | 1 | 10 | [2, 10] | (1, 11) 精英（精英 2、营火 2、商店 1、未知 3） · logit -5.5509 / (2, 11) 营火（精英 1、营火 3、商店 1、未知 3） · logit 15.3260 | (2, 11) |
| 88 | 1 | 11 | [2, 11] | (2, 12) 未知（精英 1、营火 2、商店 1、未知 3） · logit 3.8821 | (2, 12) |
| 90 | 1 | 12 | [2, 12] | (1, 13) 精英（精英 1、营火 1、商店 0、未知 1） · logit -3.7462 / (3, 13) 未知（精英 0、营火 1、商店 1、未知 1） · logit 9.1825 | (3, 13) |
| 111 | 1 | 13 | [3, 13] | (4, 14) 商店（精英 0、营火 1、商店 1、未知 0） · logit 9.3664 | (4, 14) |
| 115 | 1 | 14 | [4, 14] | (4, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 4.0036 | (4, 15) |
| 118 | 1 | 15 | [4, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.8217 | (3, 16) |
| 154 | 2 | 16 | 幕入口 | (1, 1) 普通战斗（精英 6、营火 8、商店 2、未知 6） · logit 0.7206 / (2, 1) 普通战斗（精英 6、营火 8、商店 2、未知 7） · logit 3.8821 / (4, 1) 普通战斗（精英 6、营火 7、商店 2、未知 7） · logit 2.1584 / (6, 1) 普通战斗（精英 3、营火 3、商店 1、未知 5） · logit -0.3398 | (2, 1) |
| 176 | 2 | 17 | [2, 1] | (2, 2) 未知（精英 6、营火 8、商店 2、未知 7） · logit 5.1365 | (2, 2) |
| 179 | 2 | 18 | [2, 2] | (2, 3) 未知（精英 6、营火 8、商店 2、未知 6） · logit 6.9842 | (2, 3) |
| 195 | 2 | 19 | [2, 3] | (1, 4) 未知（精英 4、营火 4、商店 1、未知 3） · logit 6.5981 / (3, 4) 普通战斗（精英 5、营火 7、商店 2、未知 4） · logit -1.3091 | (1, 4) |
| 199 | 2 | 20 | [1, 4] | (0, 5) 营火（精英 4、营火 4、商店 1、未知 2） · logit 3.2593 | (0, 5) |
| 201 | 2 | 21 | [0, 5] | (0, 6) 普通战斗（精英 4、营火 3、商店 1、未知 2） · logit 0.2890 | (0, 6) |
| 218 | 2 | 22 | [0, 6] | (1, 7) 精英（精英 4、营火 3、商店 1、未知 2） · logit -5.0502 | (1, 7) |
| 237 | 2 | 23 | [1, 7] | (2, 8) 宝箱（精英 3、营火 3、商店 1、未知 2） · logit 2.4714 | (2, 8) |
| 239 | 2 | 24 | [2, 8] | (2, 9) 普通战斗（精英 3、营火 3、商店 1、未知 2） · logit -0.9634 | (2, 9) |
| 264 | 2 | 25 | [2, 9] | (3, 10) 精英（精英 3、营火 3、商店 1、未知 2） · logit -3.3266 | (3, 10) |
| 285 | 2 | 26 | [3, 10] | (2, 11) 商店（精英 1、营火 1、商店 1、未知 1） · logit 11.2659 / (4, 11) 营火（精英 1、营火 2、商店 0、未知 1） · logit 14.4591 | (4, 11) |
| 287 | 2 | 27 | [4, 11] | (4, 12) 未知（精英 1、营火 1、商店 0、未知 1） · logit 0.0787 / (5, 12) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -3.9985 | (4, 12) |
| 293 | 2 | 28 | [4, 12] | (4, 13) 精英（精英 1、营火 1、商店 0、未知 0） · logit -1.8098 | (4, 13) |
| 316 | 2 | 29 | [4, 13] | (4, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 4.7723 | (4, 14) |
| 318 | 2 | 30 | [4, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -3.0682 | (3, 15) |
