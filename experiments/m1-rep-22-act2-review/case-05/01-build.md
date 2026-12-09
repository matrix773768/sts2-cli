# case-05 · 局外构筑结果

自然 seed `4022710096` · 第一幕 通过，F16 · 第二幕 死亡，F31 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 药水 无 → 预知之滴、无色药水 · 遗物 药瓶皮套 无 → (None, True)。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 仪式兽（`CEREMONIAL_BEAST_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 知识恶魔（`KNOWLEDGE_DEMON_BOSS`），从原生步骤 171 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 预知之滴、无色药水 | 11/0/1 → 11/0/2 |
| 1 | 1 | (5, 1) | 弱怪 | 缩小甲虫（`SHRINKER_BEETLE_WEAK`） 胜 64 → 70 HP | 64/80 · 99 金 · 预知之滴、无色药水 | 70/80 · 113 金 · 无 | 11/0/2 → 12/0/2 |
| 1 | 2 | (6, 2) | 弱怪 | 毛绒伏地虫（`FUZZY_WURM_CRAWLER_WEAK`） 胜 70 → 72 HP | 70/80 · 113 金 · 无 | 72/80 · 124 金 · 无 | 12/0/2 → 13/0/2 |
| 1 | 3 | (6, 3) | 商店 | 无 | 72/80 · 124 金 · 无 | 72/80 · 47 金 · 无 | 13/0/2 → 14/0/2 |
| 1 | 4 | (6, 4) | 弱怪 | 一群史莱姆（`SLIMES_WEAK`） 胜 72 → 71 HP | 72/80 · 47 金 · 无 | 71/80 · 58 金 · 攻击药水 | 14/0/2 → 15/0/2 |
| 1 | 5 | (6, 5) | 营火 | 无 | 71/80 · 58 金 · 攻击药水 | 80/80 · 58 金 · 攻击药水 | 15/0/2 → 15/0/2 |
| 1 | 6 | (6, 6) | 精英 | 多尼斯异鸟（`BYRDONIS_ELITE`） 胜 80 → 52 HP | 80/80 · 58 金 · 攻击药水 | 52/80 · 85 金 · 无 | 15/0/2 → 16/0/3 |
| 1 | 7 | (5, 7) | 事件 `JungleMazeAdventure` | 无 | 52/80 · 85 金 · 无 | 34/80 · 245 金 · 无 | 16/0/3 → 16/0/3 |
| 1 | 8 | (4, 8) | 营火 | 无 | 34/80 · 245 金 · 无 | 58/80 · 245 金 · 无 | 16/0/3 → 16/0/3 |
| 1 | 9 | (4, 9) | 无 | 无 | 58/80 · 278 金 · 无 | 58/80 · 278 金 · 无 | 16/0/3 → 16/0/4 |
| 1 | 10 | (3, 10) | 普通 | 方柱构装体（`CUBEX_CONSTRUCT_NORMAL`） 胜 58 → 59 HP | 58/80 · 278 金 · 无 | 59/80 · 286 金 · 超巨化药水 | 16/0/4 → 17/0/4 |
| 1 | 11 | (3, 11) | 精英 | 异蛙寄生虫（`PHROG_PARASITE_ELITE`） 胜 59 → 54 HP | 59/80 · 286 金 · 超巨化药水 | 54/80 · 318 金 · 无 | 17/0/4 → 18/0/5 |
| 1 | 12 | (3, 12) | 营火 | 无 | 54/80 · 318 金 · 无 | 78/80 · 318 金 · 无 | 18/0/5 → 18/0/5 |
| 1 | 13 | (4, 13) | 事件 `SapphireSeed` | 无 | 78/80 · 318 金 · 无 | 78/80 · 318 金 · 无 | 18/0/5 → 18/0/5 |
| 1 | 14 | (4, 14) | 精英 | 旧日雕像（`BYGONE_EFFIGY_ELITE`） 胜 80 → 66 HP | 78/80 · 318 金 · 无 | 66/80 · 349 金 · 无 | 18/0/5 → 19/0/6 |
| 1 | 15 | (4, 15) | 营火 | 无 | 66/80 · 349 金 · 无 | 80/80 · 349 金 · 无 | 19/0/6 → 19/0/6 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 仪式兽（`CEREMONIAL_BEAST_BOSS`） 胜 80 → 54 HP | 80/80 · 349 金 · 无 | 74/80 · 424 金 · 格挡药水 | 19/0/6 → 20/0/6 |
| 2 | 16 | 无 | 无 | 无 | 74/80 · 424 金 · 格挡药水 | 74/80 · 424 金 · 格挡药水 | 22/0/7 → 22/0/7 |
| 2 | 17 | (2, 1) | 弱怪 | 盛碗虫（`BOWLBUGS_WEAK`） 胜 76 → 78 HP | 74/80 · 424 金 · 格挡药水 | 78/80 · 434 金 · 火焰药水 | 22/0/7 → 22/0/7 |
| 2 | 18 | (2, 2) | 商店 | 无 | 78/80 · 434 金 · 火焰药水 | 78/80 · 36 金 · 火焰药水、攻击药水 | 22/0/7 → 24/2/8 |
| 2 | 19 | (2, 3) | 弱怪 | 外骨骼虫（`EXOSKELETONS_WEAK`） 胜 80 → 74 HP | 78/80 · 36 金 · 火焰药水、攻击药水 | 74/80 · 46 金 · 攻击药水 | 24/2/8 → 25/3/8 |
| 2 | 20 | (2, 4) | 事件 `SpiritGrafter` | 无 | 74/80 · 46 金 · 攻击药水 | 80/80 · 46 金 · 攻击药水 | 25/3/8 → 26/3/8 |
| 2 | 21 | (2, 5) | 营火 | 无 | 80/80 · 46 金 · 攻击药水 | 80/80 · 46 金 · 攻击药水 | 26/3/8 → 26/4/8 |
| 2 | 22 | (2, 6) | 事件 `PotionCourier` | 无 | 80/80 · 46 金 · 攻击药水 | 80/80 · 46 金 · 攻击药水、污浊药水 | 26/4/8 → 26/4/8 |
| 2 | 23 | (2, 7) | 精英 | 感染棱柱（`INFESTED_PRISMS_ELITE`） 胜 80 → 67 HP | 80/80 · 46 金 · 攻击药水、污浊药水 | 67/80 · 72 金 · 熔炉的祝福 | 26/4/8 → 27/5/9 |
| 2 | 24 | (1, 8) | 无 | 无 | 67/80 · 104 金 · 熔炉的祝福 | 67/80 · 104 金 · 熔炉的祝福 | 27/5/9 → 27/5/10 |
| 2 | 25 | (0, 9) | 精英 | 蜂群术士（`ENTOMANCER_ELITE`） 胜 69 → 55 HP | 67/80 · 104 金 · 熔炉的祝福 | 55/80 · 135 金 · 无 | 27/5/10 → 28/6/11 |
| 2 | 26 | (0, 10) | 营火 | 无 | 55/80 · 135 金 · 无 | 79/80 · 135 金 · 无 | 28/6/11 → 28/6/11 |
| 2 | 27 | (0, 11) | 精英 | 残杀千足虫（`DECIMILLIPEDE_ELITE`） 胜 80 → 50 HP | 79/80 · 135 金 · 无 | 50/80 · 163 金 · 明晰提取物 | 28/6/11 → 29/7/12 |
| 2 | 28 | (0, 12) | 普通 | 一对自动机械（`CHOMPERS_NORMAL`） 胜 52 → 43 HP | 50/80 · 163 金 · 明晰提取物 | 43/80 · 174 金 · 熔炉的祝福 | 29/7/12 → 30/8/12 |
| 2 | 29 | (0, 13) | 事件 `TeaMaster` | 无 | 43/80 · 174 金 · 熔炉的祝福 | 43/80 · 24 金 · 熔炉的祝福 | 30/8/12 → 30/8/13 |
| 2 | 30 | (0, 14) | 营火 | 无 | 43/80 · 24 金 · 熔炉的祝福 | 67/80 · 24 金 · 熔炉的祝福 | 30/8/13 → 30/8/13 |
| 2 | 31 | (3, 15) | Boss | 知识恶魔（`KNOWLEDGE_DEMON_BOSS`） 死 69 → 0 HP | 67/80 · 24 金 · 熔炉的祝福 | 0/80 · 24 金 · 无 | 30/8/13 → 30/8/13 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 80/80，金币 349，药水 无，19 张牌 / 0 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，附魔 Sown=1，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、头槌（`Headbutt`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、地狱之刃（`InfernalBlade`）〔费 1〕、原始力量（`PrimalForce`）〔费 0〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、药瓶皮套〔计数 0〕、开信刀〔计数 0〕、赤牛〔计数 0〕、小血瓶〔计数 0〕、熔火之蛋〔计数 —〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 54/80，金币 349，药水 无，19 张牌 / 0 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，附魔 Sown=1，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、头槌（`Headbutt`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、地狱之刃（`InfernalBlade`）〔费 1〕、原始力量（`PrimalForce`）〔费 0〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、药瓶皮套〔计数 0〕、开信刀〔计数 1〕、赤牛〔计数 0〕、小血瓶〔计数 0〕、熔火之蛋〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 74/80，金币 424，药水 0号 格挡药水，22 张牌 / 0 张已升级，7 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，附魔 Sown=1，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、头槌（`Headbutt`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、地狱之刃（`InfernalBlade`）〔费 1〕、原始力量（`PrimalForce`）〔费 0〕、地狱狂徒（`HellraiserCard`）〔费 2〕、放松（`Relax`）〔费 3，格挡字段 16〕 ×2
- **遗物及原生计数** · 燃烧之血〔计数 0〕、药瓶皮套〔计数 0〕、开信刀〔计数 1〕、赤牛〔计数 0〕、小血瓶〔计数 0〕、熔火之蛋〔计数 0〕、佩尔之角〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 67/80，金币 46，药水 无，26 张牌 / 4 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，附魔 Sown=1，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、头槌（`Headbutt`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、地狱之刃（`InfernalBlade`）〔费 1〕、原始力量（`PrimalForce`）〔费 0〕、地狱狂徒（`HellraiserCard`）〔费 2〕、放松（`Relax`）〔费 3，格挡字段 16〕、放松（`Relax`）+〔费 3，格挡字段 18〕、御血术（`Hemokinesis`）+〔费 1，伤害字段 20〕、欺凌（`Bully`）+〔费 0，伤害字段 4〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、羽化（`Metamorphosis`）〔费 2〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、药瓶皮套〔计数 0〕、开信刀〔计数 1〕、赤牛〔计数 0〕、小血瓶〔计数 0〕、熔火之蛋〔计数 0〕、佩尔之角〔计数 0〕、微型帐篷〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F31，HP 67/80，金币 24，药水 0号 熔炉的祝福，30 张牌 / 8 张已升级，13 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，附魔 Sown=1，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、头槌（`Headbutt`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、地狱之刃（`InfernalBlade`）〔费 1〕、原始力量（`PrimalForce`）〔费 0〕、地狱狂徒（`HellraiserCard`）〔费 2〕、放松（`Relax`）〔费 3，格挡字段 16〕、放松（`Relax`）+〔费 3，格挡字段 18〕、御血术（`Hemokinesis`）+〔费 1，伤害字段 20〕、欺凌（`Bully`）+〔费 0，伤害字段 4〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、羽化（`Metamorphosis`）〔费 2〕、突破（`Breakthrough`）+〔费 1，伤害字段 13〕、拆卸（`Dismantle`）+〔费 1，伤害字段 10〕、重锤（`Bludgeon`）+〔费 3，伤害字段 42〕、暴走（`Rampage`）+〔费 1，伤害字段 10〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、药瓶皮套〔计数 0〕、开信刀〔计数 0〕、赤牛〔计数 0〕、小血瓶〔计数 0〕、熔火之蛋〔计数 0〕、佩尔之角〔计数 0〕、微型帐篷〔计数 0〕、五轮书〔计数 4〕、钢笔尖〔计数 8〕、碎石钻〔计数 0〕、节日拉炮〔计数 0〕、余烬茶〔计数 5〕

### 真实终止库存

第 2 幕 F31，HP 0/80，金币 24，药水 无，30 张牌 / 8 张已升级，13 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，附魔 Sown=1，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、头槌（`Headbutt`）〔费 1，伤害字段 9〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、劫掠（`Pillage`）〔费 1，伤害字段 6〕、预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、愤怒（`Anger`）〔费 0，伤害字段 6〕、地狱之刃（`InfernalBlade`）〔费 1〕、原始力量（`PrimalForce`）〔费 0〕、地狱狂徒（`HellraiserCard`）〔费 2〕、放松（`Relax`）〔费 3，格挡字段 16〕、放松（`Relax`）+〔费 3，格挡字段 18〕、御血术（`Hemokinesis`）+〔费 1，伤害字段 20〕、欺凌（`Bully`）+〔费 0，伤害字段 4〕、预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕、羽化（`Metamorphosis`）〔费 2〕、突破（`Breakthrough`）+〔费 1，伤害字段 13〕、拆卸（`Dismantle`）+〔费 1，伤害字段 10〕、重锤（`Bludgeon`）+〔费 3，伤害字段 42〕、暴走（`Rampage`）+〔费 1，伤害字段 10〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、药瓶皮套〔计数 0〕、开信刀〔计数 1〕、赤牛〔计数 0〕、小血瓶〔计数 0〕、熔火之蛋〔计数 0〕、佩尔之角〔计数 0〕、微型帐篷〔计数 0〕、五轮书〔计数 4〕、钢笔尖〔计数 4〕、碎石钻〔计数 0〕、节日拉炮〔计数 0〕、余烬茶〔计数 4〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s12"></a>
### 卡奖 · 步 12 · 第 1 幕 F1

HP 70/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.535379 | 实际选择 |
| 1 | 岩石铠甲（`StoneArmor`）〔费 1〕 | [岩石铠甲](../cards.md#card-stonearmor) · Stone Armor (Uncommon, 1 energy, Power). | 合法 | 0.513403 | 未选 |
| 2 | 全身撞击（`BodySlam`）〔费 1〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.441133 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.504863 | 未选 |

**实际结算** · 牌组 + 头槌〔费 1，伤害字段 9〕 ×1。

<a id="s31"></a>
### 卡奖 · 步 31 · 第 1 幕 F2

HP 72/80，金币 113，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、头槌

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.398472 | 未选 |
| 1 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.413235 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.424623 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.385059 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s50"></a>
### 卡奖 · 步 50 · 第 1 幕 F4

HP 71/80，金币 47，药水 无，14 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、头槌、熔融之拳、劫掠

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.333480 | 实际选择 |
| 1 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 | 0.226328 | 未选 |
| 2 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | [无惧疼痛](../cards.md#card-feelnopaincard) · Feel No Pain (Uncommon, 1 energy, Power). Gain block-on-exhaust. | 合法 | 0.251148 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.294733 | 未选 |

**实际结算** · 牌组 + 预备打击〔费 1，伤害字段 7〕 ×1。

<a id="s70"></a>
### 卡奖 · 步 70 · 第 1 幕 F6

HP 52/80，金币 58，药水 无，15 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、头槌、熔融之拳、劫掠、预备打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.318550 | 未选 |
| 1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.373550 | 实际选择 |
| 2 | 重振精神（`SecondWind`）〔费 1〕 | [重振精神](../cards.md#card-secondwind) · Second Wind (Uncommon, 1 energy). Exhaust all non-Attacks in hand, gain 5/7 block per exhausted card. | 合法 | 0.256910 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.300130 | 未选 |

**实际结算** · 牌组 + 完美打击〔费 2，伤害字段 6〕 ×1。

<a id="s90"></a>
### 卡奖 · 步 90 · 第 1 幕 F10

HP 59/80，金币 278，药水 无，16 张牌 / 0 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.328245 | 未选 |
| 1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | [御血术](../cards.md#card-hemokinesis) · Hemokinesis (Uncommon, 1 energy, 15/20 damage). Lose 2 HP. | 合法 | 0.268030 | 未选 |
| 2 | 愤怒（`Anger`）〔费 0，伤害字段 6〕 | [愤怒](../cards.md#card-anger) · Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py. | 合法 | 0.427046 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.226897 | 未选 |

**实际结算** · 牌组 + 愤怒〔费 0，伤害字段 6〕 ×1。

<a id="s114"></a>
### 卡奖 · 步 114 · 第 1 幕 F11

HP 54/80，金币 286，药水 无，17 张牌 / 0 张已升级，4 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 地狱之刃（`InfernalBlade`）〔费 1〕 | [地狱之刃](../cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 | 0.602922 | 实际选择 |
| 1 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.596616 | 未选 |
| 2 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 | 0.510265 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.575064 | 未选 |

**实际结算** · 牌组 + 地狱之刃〔费 1〕 ×1。

<a id="s139"></a>
### 卡奖 · 步 139 · 第 1 幕 F14

HP 66/80，金币 318，药水 无，18 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击〔附魔 Sown=1〕、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒、地狱之刃

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 重振精神（`SecondWind`）〔费 1〕 | [重振精神](../cards.md#card-secondwind) · Second Wind (Uncommon, 1 energy). Exhaust all non-Attacks in hand, gain 5/7 block per exhausted card. | 合法 | 0.566553 | 未选 |
| 1 | 原始力量（`PrimalForce`）〔费 0〕 | [原始力量](../cards.md#card-primalforce) · Primal Force (Rare, 0 energy, Self). Transform every Attack in the hand into a `GiantRock`. | 合法 | 0.958511 | 实际选择 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.672727 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.634328 | 未选 |

**实际结算** · 牌组 + 原始力量〔费 0〕 ×1。

<a id="s167"></a>
### 卡奖 · 步 167 · 第 1 幕 F16

HP 54/80，金币 349，药水 无，19 张牌 / 0 张已升级，6 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击〔附魔 Sown=1〕、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒、地狱之刃、原始力量

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 坚定不移（`Unmovable`）〔费 2〕 | [坚定不移](../cards.md#card-unmovable) · Unmovable (Rare, 2 energy, Power). | 合法 | 0.962193 | 未选 |
| 1 | 烙印（`Brand`）〔费 0〕 | [烙印](../cards.md#card-brand) | 合法 | 0.970378 | 未选 |
| 2 | 地狱狂徒（`HellraiserCard`）〔费 2〕 | [地狱狂徒](../cards.md#card-hellraisercard) · Hellraiser (Rare, 2 energy, Power). | 合法 | 0.972207 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.968947 | 未选 |

**实际结算** · 牌组 + 地狱狂徒〔费 2〕 ×1。

<a id="s183"></a>
### 卡奖 · 步 183 · 第 2 幕 F17

HP 78/80，金币 424，药水 无，22 张牌 / 0 张已升级，7 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击〔附魔 Sown=1〕、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒、地狱之刃、原始力量、地狱狂徒、放松 ×2

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 岩石铠甲（`StoneArmor`）〔费 1〕 | [岩石铠甲](../cards.md#card-stonearmor) · Stone Armor (Uncommon, 1 energy, Power). | 合法 | 0.966629 | 未选 |
| 1 | 全身撞击（`BodySlam`）+〔费 0〕 | [全身撞击](../cards.md#card-bodyslam) · 以当前格挡为基础伤害攻击单个敌人。 | 合法 | 0.966415 | 未选 |
| 2 | 血墙（`BloodWall`）〔费 2，格挡字段 16〕 | [血墙](../cards.md#card-bloodwall) | 合法 | 0.960913 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.967905 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s211"></a>
### 卡奖 · 步 211 · 第 2 幕 F19

HP 74/80，金币 36，药水 无，24 张牌 / 2 张已升级，8 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击〔附魔 Sown=1〕、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒、地狱之刃、原始力量、地狱狂徒、放松 ×2、御血术+、欺凌+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 头槌（`Headbutt`）+〔费 1，伤害字段 12〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.975255 | 未选 |
| 1 | 挑衅（`Taunt`）+〔费 1，格挡字段 7〕 | [挑衅](../cards.md#card-taunt) · 获得格挡，对目标施加 1 层易伤，升级后施加 2 层。 | 合法 | 0.975525 | 未选 |
| 2 | 预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.976214 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.971960 | 未选 |

**实际结算** · 牌组 + 预备打击+〔费 1，伤害字段 9〕 ×1。

<a id="s242"></a>
### 卡奖 · 步 242 · 第 2 幕 F23

HP 67/80，金币 46，药水 无，26 张牌 / 4 张已升级，9 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击〔附魔 Sown=1〕、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒、地狱之刃、原始力量、地狱狂徒、放松、放松+、御血术+、欺凌+、预备打击+、羽化

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕 | [飞剑回旋镖](../cards.md#card-swordboomerang) · Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`). | 合法 | — | 未选 |
| 1 | 重振精神（`SecondWind`）〔费 1〕 | [重振精神](../cards.md#card-secondwind) · Second Wind (Uncommon, 1 energy). Exhaust all non-Attacks in hand, gain 5/7 block per exhausted card. | 合法 | — | 未选 |
| 2 | 突破（`Breakthrough`）+〔费 1，伤害字段 13〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | — | 实际选择 |
| 跳过 | 跳过 | — | 合法 | — | 未选 |

**实际结算** · 遗物 五轮书 (None, True) → (1, True) · 牌组 + 突破+〔费 1，伤害字段 13〕 ×1。

**REP-5 回退 logits** · 0号 3.3124、1号 1.4507、2号 6.1368、3号 2.3350。

<a id="s263"></a>
### 卡奖 · 步 263 · 第 2 幕 F25

HP 55/80，金币 104，药水 无，27 张牌 / 5 张已升级，10 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击〔附魔 Sown=1〕、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒、地狱之刃、原始力量、地狱狂徒、放松、放松+、御血术+、欺凌+、预备打击+、羽化、突破+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 拆卸（`Dismantle`）+〔费 1，伤害字段 10〕 | [拆卸](../cards.md#card-dismantle) | 合法 | — | 实际选择 |
| 1 | 惊逃（`StampedeCard`）〔费 2〕 | [惊逃](../cards.md#card-stampedecard) · Stampede (Uncommon, 2 energy, Power). | 合法 | — | 未选 |
| 2 | 残酷（`CrueltyCard`）〔费 1〕 | [残酷](../cards.md#card-crueltycard) · Cruelty (Rare, 1 energy, Power). | 合法 | — | 未选 |
| 跳过 | 跳过 | — | 合法 | — | 未选 |

**实际结算** · 遗物 五轮书 (1, True) → (2, True) · 牌组 + 拆卸+〔费 1，伤害字段 10〕 ×1。

**REP-5 回退 logits** · 0号 5.3551、1号 4.3469、2号 0.6742、3号 2.2916。

<a id="s292"></a>
### 卡奖 · 步 292 · 第 2 幕 F27

HP 50/80，金币 135，药水 0号 明晰提取物，28 张牌 / 6 张已升级，12 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击〔附魔 Sown=1〕、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒、地狱之刃、原始力量、地狱狂徒、放松、放松+、御血术+、欺凌+、预备打击+、羽化、突破+、拆卸+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 重锤（`Bludgeon`）+〔费 3，伤害字段 42〕 | [重锤](../cards.md#card-bludgeon) · Bludgeon (Uncommon, 3 energy, 32 damage). Pure single-target damage. | 合法 | — | 实际选择 |
| 1 | 踩踏（`Stomp`）+〔费 3，伤害字段 15〕 | [踩踏](../cards.md#card-stomp) · Stomp (Uncommon, 3 energy, `AllEnemies` 12 damage). | 合法 | — | 未选 |
| 2 | 重振精神（`SecondWind`）〔费 1〕 | [重振精神](../cards.md#card-secondwind) · Second Wind (Uncommon, 1 energy). Exhaust all non-Attacks in hand, gain 5/7 block per exhausted card. | 合法 | — | 未选 |
| 跳过 | 跳过 | — | 合法 | — | 未选 |

**实际结算** · 遗物 五轮书 (2, True) → (3, True) · 牌组 + 重锤+〔费 3，伤害字段 42〕 ×1。

**REP-5 回退 logits** · 0号 6.4915、1号 3.7696、2号 2.8965、3号 2.3362、4号 -8.3298。

<a id="s311"></a>
### 卡奖 · 步 311 · 第 2 幕 F28

HP 43/80，金币 163，药水 无，29 张牌 / 7 张已升级，12 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击〔附魔 Sown=1〕、进阶之灾、头槌、熔融之拳、劫掠、预备打击、完美打击、愤怒、地狱之刃、原始力量、地狱狂徒、放松、放松+、御血术+、欺凌+、预备打击+、羽化、突破+、拆卸+、重锤+

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 撕裂（`RuptureCard`）+〔费 1〕 | [撕裂](../cards.md#card-rupturecard) · 在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。 | 合法 | — | 未选 |
| 1 | 暴走（`Rampage`）+〔费 1，伤害字段 10〕 | [暴走](../cards.md#card-rampage) | 合法 | — | 实际选择 |
| 2 | 灰烬打击（`AshenStrike`）+〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | — | 未选 |
| 跳过 | 跳过 | — | 合法 | — | 未选 |

**实际结算** · 遗物 五轮书 (3, True) → (4, True) · 牌组 + 暴走+〔费 1，伤害字段 10〕 ×1。

**REP-5 回退 logits** · 0号 3.0275、1号 5.3355、2号 4.2897、3号 2.3377。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 药水 无 → 预知之滴、无色药水 · 遗物 药瓶皮套 无 → (None, True)

<a id="s11"></a>
### 步 11 · 第 1 幕 F1 · 战后奖励

HP 70/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/14、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s13"></a>
### 步 13 · 第 1 幕 F1 · 战后奖励

HP 70/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/14、`SkipReward { idx: 0 }` · Gold/14、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/14
- **结算** · 金币 99 → 113

<a id="s30"></a>
### 步 30 · 第 1 幕 F2 · 战后奖励

HP 72/80，金币 113，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s32"></a>
### 步 32 · 第 1 幕 F2 · 战后奖励

HP 72/80，金币 113，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 113 → 124

<a id="s34"></a>
### 步 34 · 第 1 幕 F3 · 商店

HP 72/80，金币 124，药水 无，13 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 77 | 可买 |  |
| cards/1 | 全身撞击（`BodySlam`）〔费 1〕 | 50 | 可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 49 | 可买 |  |
| cards/3 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | 75 | 可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 36 | 可买 | 特价 |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 83 | 可买 |  |
| cards/6 | 秘密武器（`SecretWeapon`）〔费 0〕 | 169 | 当前不可买 |  |
| relics/0 | 餐券（`MealTicket`） | 161 | 当前不可买 |  |
| relics/1 | 活动星图（`Planisphere`） | 258 | 当前不可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 195 | 当前不可买 |  |
| potions/0 | 消亡粉末（`PowderedDemise`） | 76 | 可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 48 | 可买 |  |
| potions/2 | 熔炉的祝福（`BlessingOfTheForge`） | 78 | 可买 |  |
| 删牌 | 当前可删对象 12 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 劫掠〔费 1，伤害字段 6〕 · 77 金币、`ShopBuyCard { idx: 1 }` · 全身撞击〔费 1〕 · 50 金币、`ShopBuyCard { idx: 2 }` · 战栗〔费 1〕 · 49 金币、`ShopBuyCard { idx: 3 }` · 邪眼〔费 1，格挡字段 8〕 · 75 金币、`ShopBuyCard { idx: 4 }` · 残酷〔费 1〕 · 36 金币、`ShopBuyCard { idx: 5 }` · 究极打击〔费 1，伤害字段 14〕 · 83 金币、`ShopBuyPotion { idx: 0 }` · 消亡粉末 · 76 金币、`ShopBuyPotion { idx: 1 }` · 火焰药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 熔炉的祝福 · 78 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 头槌〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 12 }` · 熔融之拳〔费 1，伤害字段 10〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 0 }` · 劫掠〔费 1，伤害字段 6〕 · 77 金币
- **结算** · 金币 124 → 47 · 牌组 + 劫掠〔费 1，伤害字段 6〕 ×1

<a id="s35"></a>
### 步 35 · 第 1 幕 F3 · 商店

HP 72/80，金币 47，药水 无，14 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 劫掠（`Pillage`）〔费 1，伤害字段 6〕 | 999999 | 当前不可买 |  |
| cards/1 | 全身撞击（`BodySlam`）〔费 1〕 | 50 | 当前不可买 |  |
| cards/2 | 战栗（`Tremble`）〔费 1〕 | 49 | 当前不可买 |  |
| cards/3 | 邪眼（`EvilEye`）〔费 1，格挡字段 8〕 | 75 | 当前不可买 |  |
| cards/4 | 残酷（`CrueltyCard`）〔费 1〕 | 36 | 可买 | 特价 |
| cards/5 | 究极打击（`UltimateStrike`）〔费 1，伤害字段 14〕 | 83 | 当前不可买 |  |
| cards/6 | 秘密武器（`SecretWeapon`）〔费 0〕 | 169 | 当前不可买 |  |
| relics/0 | 餐券（`MealTicket`） | 161 | 当前不可买 |  |
| relics/1 | 活动星图（`Planisphere`） | 258 | 当前不可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 195 | 当前不可买 |  |
| potions/0 | 消亡粉末（`PowderedDemise`） | 76 | 当前不可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 48 | 当前不可买 |  |
| potions/2 | 熔炉的祝福（`BlessingOfTheForge`） | 78 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 4 }` · 残酷〔费 1〕 · 36 金币、`LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s49"></a>
### 步 49 · 第 1 幕 F4 · 战后奖励

HP 71/80，金币 47，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/AttackPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s51"></a>
### 步 51 · 第 1 幕 F4 · 战后奖励

HP 71/80，金币 47，药水 无，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/AttackPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/AttackPotion
- **结算** · 药水 无 → 攻击药水

<a id="s52"></a>
### 步 52 · 第 1 幕 F4 · 战后奖励

HP 71/80，金币 47，药水 0号 攻击药水，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 47 → 58

<a id="s54"></a>
### 步 54 · 第 1 幕 F5 · 营火

HP 71/80，金币 58，药水 0号 攻击药水，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 71 → 80

<a id="s69"></a>
### 步 69 · 第 1 幕 F6 · 战后奖励

HP 52/80，金币 58，药水 无，15 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`TakeReward { idx: 1 }` · Relic/LetterOpener、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/27、`SkipReward { idx: 1 }` · Relic/LetterOpener、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s71"></a>
### 步 71 · 第 1 幕 F6 · 战后奖励

HP 52/80，金币 58，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`TakeReward { idx: 1 }` · Relic/LetterOpener、`SkipReward { idx: 0 }` · Gold/27、`SkipReward { idx: 1 }` · Relic/LetterOpener、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/LetterOpener
- **结算** · 遗物 开信刀 无 → (None, True)

<a id="s72"></a>
### 步 72 · 第 1 幕 F6 · 战后奖励

HP 52/80，金币 58，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/27、`SkipReward { idx: 0 }` · Gold/27、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/27
- **结算** · 金币 58 → 85

<a id="s74"></a>
### 步 74 · 第 1 幕 F7 · 事件 `JungleMazeAdventure`

HP 52/80，金币 85，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · solo · Take 18 damage, gain 160 gold.、`EventChoice { idx: 1 }` · join · Gain 62 gold.
- **实际** · `EventChoice { idx: 0 }` · solo · Take 18 damage, gain 160 gold.
- **结算** · HP 52 → 34 · 金币 85 → 245

<a id="s76"></a>
### 步 76 · 第 1 幕 F8 · 营火

HP 34/80，金币 245，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 34 → 58

<a id="s78"></a>
### 步 78 · 第 1 幕 F9 · 战后奖励

HP 58/80，金币 278，药水 无，16 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/Akabeko、`SkipReward { idx: 0 }` · Chest/Akabeko、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/Akabeko
- **结算** · 遗物 赤牛 无 → (None, True)

<a id="s89"></a>
### 步 89 · 第 1 幕 F10 · 战后奖励

HP 59/80，金币 278，药水 无，16 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/GigantificationPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/GigantificationPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s91"></a>
### 步 91 · 第 1 幕 F10 · 战后奖励

HP 59/80，金币 278，药水 无，17 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/GigantificationPotion、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/GigantificationPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/GigantificationPotion
- **结算** · 药水 无 → 超巨化药水

<a id="s92"></a>
### 步 92 · 第 1 幕 F10 · 战后奖励

HP 59/80，金币 278，药水 0号 超巨化药水，17 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 278 → 286

<a id="s113"></a>
### 步 113 · 第 1 幕 F11 · 战后奖励

HP 54/80，金币 286，药水 无，17 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Relic/BloodVial、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Relic/BloodVial、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s115"></a>
### 步 115 · 第 1 幕 F11 · 战后奖励

HP 54/80，金币 286，药水 无，18 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`TakeReward { idx: 1 }` · Relic/BloodVial、`SkipReward { idx: 0 }` · Gold/32、`SkipReward { idx: 1 }` · Relic/BloodVial、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/BloodVial
- **结算** · 遗物 小血瓶 无 → (None, True)

<a id="s116"></a>
### 步 116 · 第 1 幕 F11 · 战后奖励

HP 54/80，金币 286，药水 无，18 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/32、`SkipReward { idx: 0 }` · Gold/32、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/32
- **结算** · 金币 286 → 318

<a id="s118"></a>
### 步 118 · 第 1 幕 F12 · 营火

HP 54/80，金币 318，药水 无，18 张牌 / 0 张已升级，5 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 54 → 78

<a id="s120"></a>
### 步 120 · 第 1 幕 F13 · 事件 `SapphireSeed`

HP 78/80，金币 318，药水 无，18 张牌 / 0 张已升级，5 件遗物。

- **可选** · `EventChoice { idx: 0 }` · eat · Heal 9 HP, upgrade 1 card.、`EventChoice { idx: 1 }` · plant · Enchant a card with Sown.
- **实际** · `EventChoice { idx: 1 }` · plant · Enchant a card with Sown.
- **结算** · 公开库存相同

<a id="s121"></a>
### 步 121 · 第 1 幕 F13 · 地图

HP 78/80，金币 318，药水 无，18 张牌 / 0 张已升级，5 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`EnchantDeckCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`EnchantDeckCard { idx: 11 }` · 头槌〔费 1，伤害字段 9〕、`EnchantDeckCard { idx: 12 }` · 熔融之拳〔费 1，伤害字段 10〕、`EnchantDeckCard { idx: 13 }` · 劫掠〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 14 }` · 预备打击〔费 1，伤害字段 7〕、`EnchantDeckCard { idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`EnchantDeckCard { idx: 16 }` · 愤怒〔费 0，伤害字段 6〕
- **实际** · `EnchantDeckCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕
- **结算** · 牌组 − 痛击〔费 2，伤害字段 8〕 ×1、+ 痛击〔费 2，附魔 Sown=1，伤害字段 8〕 ×1

<a id="s138"></a>
### 步 138 · 第 1 幕 F14 · 战后奖励

HP 66/80，金币 318，药水 无，18 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Relic/MoltenEgg、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Relic/MoltenEgg、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s140"></a>
### 步 140 · 第 1 幕 F14 · 战后奖励

HP 66/80，金币 318，药水 无，19 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Relic/MoltenEgg、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Relic/MoltenEgg、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/MoltenEgg
- **结算** · 遗物 熔火之蛋 无 → (None, True)

<a id="s141"></a>
### 步 141 · 第 1 幕 F14 · 战后奖励

HP 66/80，金币 318，药水 无，19 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`SkipReward { idx: 0 }` · Gold/31、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/31
- **结算** · 金币 318 → 349

<a id="s143"></a>
### 步 143 · 第 1 幕 F15 · 营火

HP 66/80，金币 349，药水 无，19 张牌 / 0 张已升级，6 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 66 → 80

<a id="s166"></a>
### 步 166 · 第 1 幕 F16 · 战后奖励

HP 54/80，金币 349，药水 无，19 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Potion/BlockPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Potion/BlockPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s168"></a>
### 步 168 · 第 1 幕 F16 · 战后奖励

HP 54/80，金币 349，药水 无，20 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Potion/BlockPotion、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Potion/BlockPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BlockPotion
- **结算** · 药水 无 → 格挡药水

<a id="s169"></a>
### 步 169 · 第 1 幕 F16 · 战后奖励

HP 54/80，金币 349，药水 0号 格挡药水，20 张牌 / 0 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 54 → 74 · 金币 349 → 424

<a id="s170"></a>
### 步 170 · 第 1 幕 F16 · Boss 奖励

HP 74/80，金币 424，药水 0号 格挡药水，20 张牌 / 0 张已升级，6 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 佩尔之角、`PickBossRelic { idx: 1 }` · 佩尔之牙、`PickBossRelic { idx: 2 }` · 佩尔的士兵、`DiscardPotion { potion_slot: 0 }`
- **实际** · `PickBossRelic { idx: 0 }` · 佩尔之角
- **结算** · 遗物 佩尔之角 无 → (None, True) · 牌组 + 放松〔费 3，格挡字段 16〕 ×2

<a id="s182"></a>
### 步 182 · 第 2 幕 F17 · 战后奖励

HP 78/80，金币 424，药水 无，22 张牌 / 0 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/FirePotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/FirePotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s184"></a>
### 步 184 · 第 2 幕 F17 · 战后奖励

HP 78/80，金币 424，药水 无，22 张牌 / 0 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/FirePotion、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/FirePotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FirePotion
- **结算** · 药水 无 → 火焰药水

<a id="s185"></a>
### 步 185 · 第 2 幕 F17 · 战后奖励

HP 78/80，金币 424，药水 0号 火焰药水，22 张牌 / 0 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 424 → 434

<a id="s187"></a>
### 步 187 · 第 2 幕 F18 · 商店

HP 78/80，金币 434，药水 0号 火焰药水，22 张牌 / 0 张已升级，7 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）+〔费 1，伤害字段 20〕 | 78 | 可买 |  |
| cards/1 | 欺凌（`Bully`）+〔费 0，伤害字段 4〕 | 76 | 可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 25 | 可买 | 特价 |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 48 | 可买 |  |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 77 | 可买 |  |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 90 | 可买 |  |
| cards/6 | 狠揍（`BeatDown`）〔费 3〕 | 176 | 可买 |  |
| relics/0 | 爬行动物饰品（`ReptileTrinket`） | 246 | 可买 |  |
| relics/1 | 小邮箱（`TinyMailbox`） | 248 | 可买 |  |
| relics/2 | 微型帐篷（`MiniatureTent`） | 193 | 可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 48 | 可买 |  |
| potions/1 | 格挡药水（`BlockPotion`） | 48 | 可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 21 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 御血术+〔费 1，伤害字段 20〕 · 78 金币、`ShopBuyCard { idx: 1 }` · 欺凌+〔费 0，伤害字段 4〕 · 76 金币、`ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 25 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 77 金币、`ShopBuyCard { idx: 5 }` · 究极防御〔费 1，格挡字段 11〕 · 90 金币、`ShopBuyCard { idx: 6 }` · 狠揍〔费 3〕 · 176 金币、`ShopBuyRelic { idx: 0 }` · 爬行动物饰品 · 246 金币、`ShopBuyRelic { idx: 1 }` · 小邮箱 · 248 金币、`ShopBuyRelic { idx: 2 }` · 微型帐篷 · 193 金币、`ShopBuyPotion { idx: 0 }` · 肌肉药水 · 48 金币、`ShopBuyPotion { idx: 1 }` · 格挡药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 51 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，附魔 Sown=1，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 头槌〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 12 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 13 }` · 劫掠〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 14 }` · 预备打击〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 17 }` · 地狱之刃〔费 1〕、`ShopRemoveCard { deck_idx: 18 }` · 原始力量〔费 0〕、`ShopRemoveCard { deck_idx: 19 }` · 地狱狂徒〔费 2〕、`ShopRemoveCard { deck_idx: 20 }` · 放松〔费 3，格挡字段 16〕、`ShopRemoveCard { deck_idx: 21 }` · 放松〔费 3，格挡字段 16〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 0 }` · 御血术+〔费 1，伤害字段 20〕 · 78 金币
- **结算** · 金币 434 → 356 · 牌组 + 御血术+〔费 1，伤害字段 20〕 ×1

<a id="s188"></a>
### 步 188 · 第 2 幕 F18 · 商店

HP 78/80，金币 356，药水 0号 火焰药水，23 张牌 / 1 张已升级，7 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）+〔费 1，伤害字段 20〕 | 999999 | 当前不可买 |  |
| cards/1 | 欺凌（`Bully`）+〔费 0，伤害字段 4〕 | 76 | 可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 25 | 可买 | 特价 |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 48 | 可买 |  |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 77 | 可买 |  |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 90 | 可买 |  |
| cards/6 | 狠揍（`BeatDown`）〔费 3〕 | 176 | 可买 |  |
| relics/0 | 爬行动物饰品（`ReptileTrinket`） | 246 | 可买 |  |
| relics/1 | 小邮箱（`TinyMailbox`） | 248 | 可买 |  |
| relics/2 | 微型帐篷（`MiniatureTent`） | 193 | 可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 48 | 可买 |  |
| potions/1 | 格挡药水（`BlockPotion`） | 48 | 可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 22 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 1 }` · 欺凌+〔费 0，伤害字段 4〕 · 76 金币、`ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 25 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 77 金币、`ShopBuyCard { idx: 5 }` · 究极防御〔费 1，格挡字段 11〕 · 90 金币、`ShopBuyCard { idx: 6 }` · 狠揍〔费 3〕 · 176 金币、`ShopBuyRelic { idx: 0 }` · 爬行动物饰品 · 246 金币、`ShopBuyRelic { idx: 1 }` · 小邮箱 · 248 金币、`ShopBuyRelic { idx: 2 }` · 微型帐篷 · 193 金币、`ShopBuyPotion { idx: 0 }` · 肌肉药水 · 48 金币、`ShopBuyPotion { idx: 1 }` · 格挡药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 51 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，附魔 Sown=1，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 头槌〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 12 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 13 }` · 劫掠〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 14 }` · 预备打击〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 17 }` · 地狱之刃〔费 1〕、`ShopRemoveCard { deck_idx: 18 }` · 原始力量〔费 0〕、`ShopRemoveCard { deck_idx: 19 }` · 地狱狂徒〔费 2〕、`ShopRemoveCard { deck_idx: 20 }` · 放松〔费 3，格挡字段 16〕、`ShopRemoveCard { deck_idx: 21 }` · 放松〔费 3，格挡字段 16〕、`ShopRemoveCard { deck_idx: 22 }` · 御血术+〔费 1，伤害字段 20〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyCard { idx: 1 }` · 欺凌+〔费 0，伤害字段 4〕 · 76 金币
- **结算** · 金币 356 → 280 · 牌组 + 欺凌+〔费 0，伤害字段 4〕 ×1

<a id="s189"></a>
### 步 189 · 第 2 幕 F18 · 商店

HP 78/80，金币 280，药水 0号 火焰药水，24 张牌 / 2 张已升级，7 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）+〔费 1，伤害字段 20〕 | 999999 | 当前不可买 |  |
| cards/1 | 欺凌（`Bully`）+〔费 0，伤害字段 4〕 | 999999 | 当前不可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 25 | 可买 | 特价 |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 48 | 可买 |  |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 77 | 可买 |  |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 90 | 可买 |  |
| cards/6 | 狠揍（`BeatDown`）〔费 3〕 | 176 | 可买 |  |
| relics/0 | 爬行动物饰品（`ReptileTrinket`） | 246 | 可买 |  |
| relics/1 | 小邮箱（`TinyMailbox`） | 248 | 可买 |  |
| relics/2 | 微型帐篷（`MiniatureTent`） | 193 | 可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 48 | 可买 |  |
| potions/1 | 格挡药水（`BlockPotion`） | 48 | 可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 23 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 25 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 77 金币、`ShopBuyCard { idx: 5 }` · 究极防御〔费 1，格挡字段 11〕 · 90 金币、`ShopBuyCard { idx: 6 }` · 狠揍〔费 3〕 · 176 金币、`ShopBuyRelic { idx: 0 }` · 爬行动物饰品 · 246 金币、`ShopBuyRelic { idx: 1 }` · 小邮箱 · 248 金币、`ShopBuyRelic { idx: 2 }` · 微型帐篷 · 193 金币、`ShopBuyPotion { idx: 0 }` · 肌肉药水 · 48 金币、`ShopBuyPotion { idx: 1 }` · 格挡药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 51 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，附魔 Sown=1，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 头槌〔费 1，伤害字段 9〕、`ShopRemoveCard { deck_idx: 12 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 13 }` · 劫掠〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 14 }` · 预备打击〔费 1，伤害字段 7〕、`ShopRemoveCard { deck_idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 愤怒〔费 0，伤害字段 6〕、`ShopRemoveCard { deck_idx: 17 }` · 地狱之刃〔费 1〕、`ShopRemoveCard { deck_idx: 18 }` · 原始力量〔费 0〕、`ShopRemoveCard { deck_idx: 19 }` · 地狱狂徒〔费 2〕、`ShopRemoveCard { deck_idx: 20 }` · 放松〔费 3，格挡字段 16〕、`ShopRemoveCard { deck_idx: 21 }` · 放松〔费 3，格挡字段 16〕、`ShopRemoveCard { deck_idx: 22 }` · 御血术+〔费 1，伤害字段 20〕、`ShopRemoveCard { deck_idx: 23 }` · 欺凌+〔费 0，伤害字段 4〕、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyRelic { idx: 2 }` · 微型帐篷 · 193 金币
- **结算** · 金币 280 → 87 · 遗物 微型帐篷 无 → (None, True)

<a id="s190"></a>
### 步 190 · 第 2 幕 F18 · 商店

HP 78/80，金币 87，药水 0号 火焰药水，24 张牌 / 2 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）+〔费 1，伤害字段 20〕 | 999999 | 当前不可买 |  |
| cards/1 | 欺凌（`Bully`）+〔费 0，伤害字段 4〕 | 999999 | 当前不可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 25 | 可买 | 特价 |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 48 | 可买 |  |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 77 | 可买 |  |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 90 | 当前不可买 |  |
| cards/6 | 狠揍（`BeatDown`）〔费 3〕 | 176 | 当前不可买 |  |
| relics/0 | 爬行动物饰品（`ReptileTrinket`） | 246 | 当前不可买 |  |
| relics/1 | 小邮箱（`TinyMailbox`） | 248 | 当前不可买 |  |
| relics/2 | 微型帐篷（`MiniatureTent`） | 999999 | 当前不可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 48 | 可买 |  |
| potions/1 | 格挡药水（`BlockPotion`） | 48 | 可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 51 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 25 金币、`ShopBuyCard { idx: 3 }` · 耸肩无视〔费 1，格挡字段 8〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 凶恶〔费 1〕 · 77 金币、`ShopBuyPotion { idx: 0 }` · 肌肉药水 · 48 金币、`ShopBuyPotion { idx: 1 }` · 格挡药水 · 48 金币、`ShopBuyPotion { idx: 2 }` · 攻击药水 · 51 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ShopBuyPotion { idx: 2 }` · 攻击药水 · 51 金币
- **结算** · 金币 87 → 36 · 药水 火焰药水 → 火焰药水、攻击药水

<a id="s191"></a>
### 步 191 · 第 2 幕 F18 · 商店

HP 78/80，金币 36，药水 0号 火焰药水、1号 攻击药水，24 张牌 / 2 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 御血术（`Hemokinesis`）+〔费 1，伤害字段 20〕 | 999999 | 当前不可买 |  |
| cards/1 | 欺凌（`Bully`）+〔费 0，伤害字段 4〕 | 999999 | 当前不可买 |  |
| cards/2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | 25 | 可买 | 特价 |
| cards/3 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | 48 | 当前不可买 |  |
| cards/4 | 凶恶（`ViciousCard`）〔费 1〕 | 77 | 当前不可买 |  |
| cards/5 | 究极防御（`UltimateDefend`）〔费 1，格挡字段 11〕 | 90 | 当前不可买 |  |
| cards/6 | 狠揍（`BeatDown`）〔费 3〕 | 176 | 当前不可买 |  |
| relics/0 | 爬行动物饰品（`ReptileTrinket`） | 246 | 当前不可买 |  |
| relics/1 | 小邮箱（`TinyMailbox`） | 248 | 当前不可买 |  |
| relics/2 | 微型帐篷（`MiniatureTent`） | 999999 | 当前不可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 48 | 当前不可买 |  |
| potions/1 | 格挡药水（`BlockPotion`） | 48 | 当前不可买 |  |
| potions/2 | 攻击药水（`AttackPotion`） | 999999 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 坚毅〔费 1，格挡字段 7〕 · 25 金币、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`、`DiscardPotion { potion_slot: 1 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s210"></a>
### 步 210 · 第 2 幕 F19 · 战后奖励

HP 74/80，金币 36，药水 无，24 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/AttackPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s212"></a>
### 步 212 · 第 2 幕 F19 · 战后奖励

HP 74/80，金币 36，药水 无，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/AttackPotion、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/AttackPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/AttackPotion
- **结算** · 药水 无 → 攻击药水

<a id="s213"></a>
### 步 213 · 第 2 幕 F19 · 战后奖励

HP 74/80，金币 36，药水 0号 攻击药水，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 36 → 46

<a id="s215"></a>
### 步 215 · 第 2 幕 F20 · 事件 `SpiritGrafter`

HP 74/80，金币 46，药水 0号 攻击药水，25 张牌 / 3 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · let_it_in · Heal 25 HP, gain Metamorphosis card.、`EventChoice { idx: 1 }` · rejection · Remove 1 card, take 9 damage.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · let_it_in · Heal 25 HP, gain Metamorphosis card.
- **结算** · HP 74 → 80 · 牌组 + 羽化〔费 2〕 ×1

<a id="s217"></a>
### 步 217 · 第 2 幕 F21 · 营火

HP 80/80，金币 46，药水 0号 攻击药水，26 张牌 / 3 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s218"></a>
### 步 218 · 第 2 幕 F21 · 营火

HP 80/80，金币 46，药水 0号 攻击药水，26 张牌 / 3 张已升级，8 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 9 }` · 痛击〔费 2，附魔 Sown=1，伤害字段 8〕、`SmithCard { idx: 10 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 11 }` · 头槌〔费 1，伤害字段 9〕、`SmithCard { idx: 12 }` · 熔融之拳〔费 1，伤害字段 10〕、`SmithCard { idx: 13 }` · 劫掠〔费 1，伤害字段 6〕、`SmithCard { idx: 14 }` · 预备打击〔费 1，伤害字段 7〕、`SmithCard { idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`SmithCard { idx: 16 }` · 愤怒〔费 0，伤害字段 6〕、`SmithCard { idx: 17 }` · 地狱之刃〔费 1〕、`SmithCard { idx: 18 }` · 原始力量〔费 0〕、`SmithCard { idx: 19 }` · 地狱狂徒〔费 2〕、`SmithCard { idx: 20 }` · 放松〔费 3，格挡字段 16〕、`SmithCard { idx: 21 }` · 放松〔费 3，格挡字段 16〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 20 }` · 放松〔费 3，格挡字段 16〕
- **结算** · 牌组 − 放松〔费 3，格挡字段 16〕 ×1、+ 放松+〔费 3，格挡字段 18〕 ×1

<a id="s219"></a>
### 步 219 · 第 2 幕 F21 · 营火

HP 80/80，金币 46，药水 0号 攻击药水，26 张牌 / 4 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · 公开库存相同

<a id="s221"></a>
### 步 221 · 第 2 幕 F22 · 事件 `PotionCourier`

HP 80/80，金币 46，药水 0号 攻击药水，26 张牌 / 4 张已升级，8 件遗物。

- **可选** · `EventChoice { idx: 0 }` · grab · Gain 3 Foul Potions.、`EventChoice { idx: 1 }` · ransack · Gain 1 uncommon potion.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · grab · Gain 3 Foul Potions.
- **结算** · 公开库存相同

<a id="s222"></a>
### 步 222 · 第 2 幕 F22 · 战后奖励

HP 80/80，金币 46，药水 0号 攻击药水，26 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/FoulPotion、`TakeReward { idx: 1 }` · Potion/FoulPotion、`TakeReward { idx: 2 }` · Potion/FoulPotion、`SkipReward { idx: 0 }` · Potion/FoulPotion、`SkipReward { idx: 1 }` · Potion/FoulPotion、`SkipReward { idx: 2 }` · Potion/FoulPotion、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · Potion/FoulPotion
- **结算** · 药水 攻击药水 → 攻击药水、污浊药水

<a id="s223"></a>
### 步 223 · 第 2 幕 F22 · 战后奖励

HP 80/80，金币 46，药水 0号 攻击药水、1号 污浊药水，26 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/FoulPotion、`TakeReward { idx: 1 }` · Potion/FoulPotion、`SkipReward { idx: 0 }` · Potion/FoulPotion、`SkipReward { idx: 1 }` · Potion/FoulPotion、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`、`DiscardPotion { potion_slot: 1 }`
- **实际** · `TakeReward { idx: 1 }` · Potion/FoulPotion
- **结算** · 药水 攻击药水、污浊药水 → 攻击药水、污浊药水、污浊药水

<a id="s224"></a>
### 步 224 · 第 2 幕 F22 · 战后奖励

HP 80/80，金币 46，药水 0号 攻击药水、1号 污浊药水、2号 污浊药水，26 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Potion/FoulPotion、`SkipReward { idx: 0 }` · Potion/FoulPotion、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`、`DiscardPotion { potion_slot: 1 }`、`DiscardPotion { potion_slot: 2 }`
- **实际** · `TakeReward { idx: 0 }` · Potion/FoulPotion
- **结算** · 公开库存相同

<a id="s225"></a>
### 步 225 · 第 2 幕 F22 · 地图

HP 80/80，金币 46，药水 0号 攻击药水、1号 污浊药水、2号 污浊药水，26 张牌 / 4 张已升级，8 件遗物。

- **当时公开的 swap** · `"FoulPotion"`
- **可选** · `PotionSwap { discard_slot: None }`、`PotionSwap { discard_slot: Some(0) }`、`PotionSwap { discard_slot: Some(1) }`、`PotionSwap { discard_slot: Some(2) }`
- **实际** · `PotionSwap { discard_slot: Some(1) }`
- **结算** · 公开库存相同

<a id="s240"></a>
### 步 240 · 第 2 幕 F23 · 战后奖励

HP 67/80，金币 46，药水 无，26 张牌 / 4 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Potion/BlessingOfTheForge、`TakeReward { idx: 2 }` · Relic/BookOfFiveRings、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Potion/BlessingOfTheForge、`SkipReward { idx: 2 }` · Relic/BookOfFiveRings、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/BookOfFiveRings
- **结算** · 遗物 五轮书 无 → (None, True)

<a id="s241"></a>
### 步 241 · 第 2 幕 F23 · 战后奖励

HP 67/80，金币 46，药水 无，26 张牌 / 4 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Potion/BlessingOfTheForge、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Potion/BlessingOfTheForge、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s243"></a>
### 步 243 · 第 2 幕 F23 · 战后奖励

HP 67/80，金币 46，药水 无，27 张牌 / 5 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Potion/BlessingOfTheForge、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Potion/BlessingOfTheForge、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BlessingOfTheForge
- **结算** · 药水 无 → 熔炉的祝福

<a id="s244"></a>
### 步 244 · 第 2 幕 F23 · 战后奖励

HP 67/80，金币 46，药水 0号 熔炉的祝福，27 张牌 / 5 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`SkipReward { idx: 0 }` · Gold/26、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/26
- **结算** · 金币 46 → 72

<a id="s246"></a>
### 步 246 · 第 2 幕 F24 · 战后奖励

HP 67/80，金币 104，药水 0号 熔炉的祝福，27 张牌 / 5 张已升级，9 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/PenNib、`SkipReward { idx: 0 }` · Chest/PenNib、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/PenNib
- **结算** · 遗物 钢笔尖 无 → (None, True)

<a id="s262"></a>
### 步 262 · 第 2 幕 F25 · 战后奖励

HP 55/80，金币 104，药水 无，27 张牌 / 5 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Relic/StoneCracker、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Relic/StoneCracker、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s264"></a>
### 步 264 · 第 2 幕 F25 · 战后奖励

HP 55/80，金币 104，药水 无，28 张牌 / 6 张已升级，10 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`TakeReward { idx: 1 }` · Relic/StoneCracker、`SkipReward { idx: 0 }` · Gold/31、`SkipReward { idx: 1 }` · Relic/StoneCracker、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Relic/StoneCracker
- **结算** · 遗物 碎石钻 无 → (None, True)

<a id="s265"></a>
### 步 265 · 第 2 幕 F25 · 战后奖励

HP 55/80，金币 104，药水 无，28 张牌 / 6 张已升级，11 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/31、`SkipReward { idx: 0 }` · Gold/31、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/31
- **结算** · 金币 104 → 135

<a id="s267"></a>
### 步 267 · 第 2 幕 F26 · 营火

HP 55/80，金币 135，药水 无，28 张牌 / 6 张已升级，11 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 55 → 79

<a id="s268"></a>
### 步 268 · 第 2 幕 F26 · 营火

HP 79/80，金币 135，药水 无，28 张牌 / 6 张已升级，11 件遗物。

- **可选** · `RestOption { idx: 0 }` · Smith { enabled: true }、`LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s289"></a>
### 步 289 · 第 2 幕 F27 · 战后奖励

HP 50/80，金币 135，药水 无，28 张牌 / 6 张已升级，11 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`TakeReward { idx: 1 }` · Potion/Clarity、`TakeReward { idx: 2 }` · Relic/FestivePopper、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/28、`SkipReward { idx: 1 }` · Potion/Clarity、`SkipReward { idx: 2 }` · Relic/FestivePopper、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Relic/FestivePopper
- **结算** · 遗物 节日拉炮 无 → (None, True)

<a id="s290"></a>
### 步 290 · 第 2 幕 F27 · 战后奖励

HP 50/80，金币 135，药水 无，28 张牌 / 6 张已升级，12 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`TakeReward { idx: 1 }` · Potion/Clarity、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/28、`SkipReward { idx: 1 }` · Potion/Clarity、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/Clarity
- **结算** · 药水 无 → 明晰提取物

<a id="s291"></a>
### 步 291 · 第 2 幕 F27 · 战后奖励

HP 50/80，金币 135，药水 0号 明晰提取物，28 张牌 / 6 张已升级，12 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/28、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s293"></a>
### 步 293 · 第 2 幕 F27 · 战后奖励

HP 50/80，金币 135，药水 0号 明晰提取物，29 张牌 / 7 张已升级，12 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/28、`SkipReward { idx: 0 }` · Gold/28、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/28
- **结算** · 金币 135 → 163

<a id="s310"></a>
### 步 310 · 第 2 幕 F28 · 战后奖励

HP 43/80，金币 163，药水 无，29 张牌 / 7 张已升级，12 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/BlessingOfTheForge、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/BlessingOfTheForge、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s312"></a>
### 步 312 · 第 2 幕 F28 · 战后奖励

HP 43/80，金币 163，药水 无，30 张牌 / 8 张已升级，12 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Potion/BlessingOfTheForge、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Potion/BlessingOfTheForge、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/BlessingOfTheForge
- **结算** · 药水 无 → 熔炉的祝福

<a id="s313"></a>
### 步 313 · 第 2 幕 F28 · 战后奖励

HP 43/80，金币 163，药水 0号 熔炉的祝福，30 张牌 / 8 张已升级，12 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 163 → 174

<a id="s315"></a>
### 步 315 · 第 2 幕 F29 · 事件 `TeaMaster`

HP 43/80，金币 174，药水 0号 熔炉的祝福，30 张牌 / 8 张已升级，12 件遗物。

- **可选** · `EventChoice { idx: 0 }` · bone_tea · Gain Bone Tea relic.、`EventChoice { idx: 1 }` · ember_tea · Gain Ember Tea relic.、`EventChoice { idx: 2 }` · discourtesy · Free: gain Tea of Discourtesy relic.、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 1 }` · ember_tea · Gain Ember Tea relic.
- **结算** · 金币 174 → 24 · 遗物 余烬茶 无 → (5, True)

<a id="s317"></a>
### 步 317 · 第 2 幕 F30 · 营火

HP 43/80，金币 24，药水 0号 熔炉的祝福，30 张牌 / 8 张已升级，13 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 43 → 67

<a id="s318"></a>
### 步 318 · 第 2 幕 F30 · 营火

HP 67/80，金币 24，药水 0号 熔炉的祝福，30 张牌 / 8 张已升级，13 件遗物。

- **可选** · `RestOption { idx: 0 }` · Smith { enabled: true }、`LeaveShop`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 幕入口 | (1, 1) 普通战斗（精英 3、营火 3、商店 2、未知 2） · logit -0.5038 / (3, 1) 普通战斗（精英 7、营火 9、商店 1、未知 9） · logit -0.3064 / (5, 1) 普通战斗（精英 7、营火 9、商店 2、未知 7） · logit -0.1064 | (5, 1) |
| 14 | 1 | 1 | [5, 1] | (4, 2) 普通战斗（精英 7、营火 8、商店 1、未知 7） · logit -0.0221 / (6, 2) 普通战斗（精英 5、营火 6、商店 1、未知 3） · logit 0.5101 | (6, 2) |
| 33 | 1 | 2 | [6, 2] | (6, 3) 商店（精英 5、营火 6、商店 1、未知 3） · logit 5.8191 | (6, 3) |
| 36 | 1 | 3 | [6, 3] | (6, 4) 普通战斗（精英 5、营火 6、商店 0、未知 3） · logit 0.7564 | (6, 4) |
| 53 | 1 | 4 | [6, 4] | (6, 5) 营火（精英 5、营火 6、商店 0、未知 3） · logit -0.4712 | (6, 5) |
| 55 | 1 | 5 | [6, 5] | (6, 6) 精英（精英 5、营火 5、商店 0、未知 3） · logit -5.7385 | (6, 6) |
| 73 | 1 | 6 | [6, 6] | (5, 7) 未知（精英 4、营火 5、商店 0、未知 3） · logit 5.3730 | (5, 7) |
| 75 | 1 | 7 | [5, 7] | (4, 8) 营火（精英 2、营火 3、商店 0、未知 1） · logit 10.8735 / (5, 8) 普通战斗（精英 1、营火 2、商店 0、未知 1） · logit 1.5394 / (6, 8) 精英（精英 2、营火 2、商店 0、未知 1） · logit -5.8277 | (4, 8) |
| 77 | 1 | 8 | [4, 8] | (4, 9) 宝箱（精英 2、营火 2、商店 0、未知 1） · logit 0.5597 | (4, 9) |
| 79 | 1 | 9 | [4, 9] | (3, 10) 普通战斗（精英 2、营火 2、商店 0、未知 1） · logit -3.6251 | (3, 10) |
| 93 | 1 | 10 | [3, 10] | (3, 11) 精英（精英 2、营火 2、商店 0、未知 1） · logit -5.5188 | (3, 11) |
| 117 | 1 | 11 | [3, 11] | (3, 12) 营火（精英 1、营火 2、商店 0、未知 1） · logit 7.9725 | (3, 12) |
| 119 | 1 | 12 | [3, 12] | (4, 13) 未知（精英 1、营火 1、商店 0、未知 1） · logit 1.5032 | (4, 13) |
| 122 | 1 | 13 | [4, 13] | (4, 14) 精英（精英 1、营火 1、商店 0、未知 0） · logit -0.3942 | (4, 14) |
| 142 | 1 | 14 | [4, 14] | (4, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 4.8824 | (4, 15) |
| 144 | 1 | 15 | [4, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.1491 | (3, 16) |
| 171 | 2 | 16 | 幕入口 | (1, 1) 普通战斗（精英 3、营火 4、商店 1、未知 4） · logit -0.2515 / (2, 1) 普通战斗（精英 4、营火 4、商店 1、未知 5） · logit 2.5398 / (4, 1) 普通战斗（精英 8、营火 7、商店 1、未知 9） · logit 1.1788 | (2, 1) |
| 186 | 2 | 17 | [2, 1] | (2, 2) 商店（精英 4、营火 4、商店 1、未知 5） · logit -0.7698 | (2, 2) |
| 192 | 2 | 18 | [2, 2] | (2, 3) 普通战斗（精英 4、营火 4、商店 0、未知 5） · logit 0.8915 | (2, 3) |
| 214 | 2 | 19 | [2, 3] | (2, 4) 未知（精英 4、营火 4、商店 0、未知 5） · logit 5.1941 | (2, 4) |
| 216 | 2 | 20 | [2, 4] | (2, 5) 营火（精英 4、营火 4、商店 0、未知 4） · logit 10.5620 | (2, 5) |
| 220 | 2 | 21 | [2, 5] | (2, 6) 未知（精英 4、营火 3、商店 0、未知 4） · logit -0.1052 | (2, 6) |
| 227 | 2 | 22 | [2, 6] | (2, 7) 精英（精英 4、营火 3、商店 0、未知 3） · logit -5.5413 | (2, 7) |
| 245 | 2 | 23 | [2, 7] | (1, 8) 宝箱（精英 3、营火 3、商店 0、未知 3） · logit -0.2677 | (1, 8) |
| 247 | 2 | 24 | [1, 8] | (0, 9) 精英（精英 3、营火 3、商店 0、未知 3） · logit -5.2103 | (0, 9) |
| 266 | 2 | 25 | [0, 9] | (0, 10) 营火（精英 2、营火 3、商店 0、未知 3） · logit 2.4221 / (1, 10) 普通战斗（精英 2、营火 2、商店 0、未知 3） · logit -0.3510 | (0, 10) |
| 269 | 2 | 26 | [0, 10] | (0, 11) 精英（精英 2、营火 2、商店 0、未知 3） · logit -5.6819 | (0, 11) |
| 294 | 2 | 27 | [0, 11] | (0, 12) 未知（精英 1、营火 2、商店 0、未知 2） · logit 3.2115 / (1, 12) 普通战斗（精英 1、营火 1、商店 0、未知 1） · logit -4.3992 | (0, 12) |
| 314 | 2 | 28 | [0, 12] | (0, 13) 未知（精英 0、营火 1、商店 0、未知 1） · logit 6.2093 / (1, 13) 精英（精英 1、营火 1、商店 0、未知 0） · logit -4.4319 | (0, 13) |
| 316 | 2 | 29 | [0, 13] | (0, 14) 营火（精英 0、营火 1、商店 0、未知 0） · logit 3.5957 | (0, 14) |
| 319 | 2 | 30 | [0, 14] | (3, 15) Boss（精英 0、营火 0、商店 0、未知 0） · logit -2.4611 | (3, 15) |
