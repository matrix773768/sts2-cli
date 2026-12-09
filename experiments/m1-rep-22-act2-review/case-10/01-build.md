# case-10 · 局外构筑结果

自然 seed `4022710445` · 第一幕 通过，F16 · 第二幕 死亡，F29 · Legacy-A2 / B2-NBC / FULL。

[先读不含答案的决策题](00-decisions.md) · [最终战斗](02-combat.md) · [完整证据索引](evidence.json)

**开局实际奖励** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic. · 遗物 万花筒 无 → (None, True)。 [开局完整菜单](#s0)

## 地图与逐层结算

第 1 幕 · 墨影幻灵（`VANTOM_BOSS`），从原生步骤 0 起可见。
第 2 幕 · 帝皇蟹（`KAISER_CRAB_BOSS`），从原生步骤 250 起可见。

| 幕 | 层 | 地图坐标 | 已访房型 | 战斗结算 | 到层 HP·金币·药水 | 离层 HP·金币·药水 | 牌数/升级/遗物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 无 | 事件 `Neow` | 无 | 64/80 · 99 金 · 无 | 64/80 · 99 金 · 无 | 11/0/1 → 13/0/2 |
| 1 | 1 | (4, 1) | 弱怪 | 缩小甲虫（`SHRINKER_BEETLE_WEAK`） 胜 64 → 67 HP | 64/80 · 99 金 · 无 | 67/80 · 112 金 · 无 | 13/0/2 → 14/0/2 |
| 1 | 2 | (4, 2) | 商店 | 无 | 67/80 · 112 金 · 无 | 67/80 · 3 金 · 无 | 14/0/2 → 16/0/2 |
| 1 | 3 | (3, 3) | 弱怪 | 一群史莱姆（`SLIMES_WEAK`） 胜 67 → 73 HP | 67/80 · 3 金 · 无 | 73/80 · 15 金 · 无 | 16/0/2 → 17/0/2 |
| 1 | 4 | (2, 4) | 弱怪 | 毛绒伏地虫（`FUZZY_WURM_CRAWLER_WEAK`） 胜 73 → 75 HP | 73/80 · 15 金 · 无 | 75/80 · 28 金 · 癫狂之触 | 17/0/2 → 18/0/2 |
| 1 | 5 | (2, 5) | 普通 | 密林植物（`SNAPPING_JAXFRUIT_NORMAL`） 胜 75 → 65 HP | 75/80 · 28 金 · 癫狂之触 | 65/80 · 36 金 · 无色药水 | 18/0/2 → 19/0/2 |
| 1 | 6 | (2, 6) | 普通 | 两只小啃兽（`NIBBITS_NORMAL`） 胜 65 → 63 HP | 65/80 · 36 金 · 无色药水 | 63/80 · 46 金 · 异鱼之油 | 19/0/2 → 19/0/2 |
| 1 | 7 | (2, 7) | 营火 | 无 | 63/80 · 46 金 · 异鱼之油 | 80/80 · 46 金 · 异鱼之油 | 19/0/2 → 19/0/2 |
| 1 | 8 | (1, 8) | 普通 | 真菌与史莱姆（`FLYCONID_NORMAL`） 胜 80 → 66 HP | 80/80 · 46 金 · 异鱼之油 | 66/80 · 56 金 · 无 | 19/0/2 → 20/0/2 |
| 1 | 9 | (0, 9) | 无 | 无 | 66/80 · 93 金 · 无 | 66/80 · 93 金 · 无 | 20/0/2 → 20/0/3 |
| 1 | 10 | (1, 10) | 营火 | 无 | 66/80 · 93 金 · 无 | 80/80 · 93 金 · 无 | 20/0/3 → 20/0/3 |
| 1 | 11 | (2, 11) | 普通 | 蛮兽（`MAWLER_NORMAL`） 胜 80 → 68 HP | 80/80 · 93 金 · 无 | 68/80 · 121 金 · 无 | 20/0/3 → 20/0/3 |
| 1 | 12 | (2, 12) | 普通 | 墨宝（`INKLETS_NORMAL`） 胜 68 → 66 HP | 68/80 · 121 金 · 无 | 66/80 · 147 金 · 无 | 20/0/3 → 21/0/3 |
| 1 | 13 | (2, 13) | 事件 `WoodCarvings` | 无 | 66/80 · 147 金 · 无 | 66/80 · 147 金 · 无 | 21/0/3 → 21/0/3 |
| 1 | 14 | (2, 14) | 精英 | 异蛙寄生虫（`PHROG_PARASITE_ELITE`） 胜 66 → 59 HP | 66/80 · 147 金 · 无 | 59/80 · 188 金 · 格挡药水 | 21/0/3 → 22/0/4 |
| 1 | 15 | (1, 15) | 营火 | 无 | 59/80 · 188 金 · 格挡药水 | 80/80 · 188 金 · 格挡药水 | 22/0/4 → 22/0/4 |
| 1 | 16 | (3, 16) | Boss 奖励、Boss | 墨影幻灵（`VANTOM_BOSS`） 胜 80 → 33 HP | 80/80 · 188 金 · 格挡药水 | 70/80 · 278 金 · 速度药水 | 22/0/4 → 23/0/4 |
| 2 | 16 | 无 | 无 | 无 | 70/80 · 278 金 · 速度药水 | 70/80 · 278 金 · 速度药水 | 23/0/5 → 23/0/5 |
| 2 | 17 | (5, 1) | 弱怪 | 地道虫（`TUNNELER_WEAK`） 胜 70 → 76 HP | 70/80 · 278 金 · 速度药水 | 76/80 · 302 金 · 鲜血药水 | 23/0/5 → 24/0/5 |
| 2 | 18 | (5, 2) | 事件 `SlipperyBridge` | 无 | 76/80 · 302 金 · 鲜血药水 | 76/80 · 302 金 · 鲜血药水 | 24/0/5 → 23/0/5 |
| 2 | 19 | (6, 3) | 事件 `StoneOfAllTime` | 无 | 76/80 · 302 金 · 鲜血药水 | 70/80 · 302 金 · 鲜血药水 | 23/0/5 → 23/0/5 |
| 2 | 20 | (5, 4) | 弱怪 | 盛碗虫（`BOWLBUGS_WEAK`） 胜 70 → 80 HP | 70/80 · 302 金 · 鲜血药水 | 85/85 · 329 金 · 无 | 23/0/5 → 24/1/5 |
| 2 | 21 | (5, 5) | 商店 | 无 | 85/85 · 329 金 · 无 | 85/85 · 28 金 · 无 | 24/1/5 → 25/1/6 |
| 2 | 22 | (5, 6) | 营火 | 无 | 85/85 · 28 金 · 无 | 85/85 · 28 金 · 无 | 25/1/6 → 25/2/6 |
| 2 | 23 | (5, 7) | 精英 | 蜂群术士（`ENTOMANCER_ELITE`） 胜 85 → 33 HP | 85/85 · 28 金 · 无 | 33/85 · 46 金 · 赌徒特酿 | 25/2/6 → 25/2/7 |
| 2 | 24 | (6, 8) | 无 | 无 | 33/85 · 91 金 · 赌徒特酿 | 33/85 · 91 金 · 赌徒特酿 | 25/2/7 → 25/2/8 |
| 2 | 25 | (6, 9) | 营火 | 无 | 33/85 · 91 金 · 赌徒特酿 | 58/85 · 91 金 · 赌徒特酿 | 25/2/8 → 25/2/8 |
| 2 | 26 | (6, 10) | 普通 | 一对自动机械（`CHOMPERS_NORMAL`） 胜 58 → 64 HP | 58/85 · 91 金 · 赌徒特酿 | 64/85 · 109 金 · 无 | 25/2/8 → 26/2/8 |
| 2 | 27 | (6, 11) | 普通 | 虱虫之祖（`LOUSE_PROGENITOR_NORMAL`） 胜 64 → 54 HP | 64/85 · 109 金 · 无 | 54/85 · 127 金 · 无 | 26/2/8 → 27/2/8 |
| 2 | 28 | (5, 12) | 商店 | 无 | 54/85 · 127 金 · 无 | 54/85 · 32 金 · 无 | 27/2/8 → 29/2/8 |
| 2 | 29 | (4, 13) | 精英 | 残杀千足虫（`DECIMILLIPEDE_ELITE`） 死 54 → 0 HP | 54/85 · 32 金 · 无 | 0/85 · 32 金 · 无 | 29/2/8 → 29/2/8 |

## 构筑快照

下列是实际永久库存。最新卡面、附魔、原生卡牌实例 ID 和复活计数可从证据索引还原。

### 初始构筑

第 1 幕 F0，HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×5、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕
- **遗物及原生计数** · 燃烧之血〔计数 —〕

### 第一幕 Boss 前

第 1 幕 F16，HP 80/80，金币 188，药水 0号 格挡药水，22 张牌 / 0 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、唤起（`Invoke`）〔费 1〕、眼部攻击（`GoForTheEyes`）〔费 0，伤害字段 3〕、拆卸（`Dismantle`）〔费 1，伤害字段 8〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、啄击（`Peck`）〔费 1，伤害字段 2〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、紫水晶茄子〔计数 0〕、船夹板〔计数 —〕

### 第一幕 Boss 击杀结算后

第 1 幕 F16，HP 33/80，金币 188，药水 无，22 张牌 / 0 张已升级，4 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、唤起（`Invoke`）〔费 1〕、眼部攻击（`GoForTheEyes`）〔费 0，伤害字段 3〕、拆卸（`Dismantle`）〔费 1，伤害字段 8〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、啄击（`Peck`）〔费 1，伤害字段 2〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、紫水晶茄子〔计数 0〕、船夹板〔计数 0〕

### 第二幕合法入口

第 2 幕 F16，HP 70/80，金币 278，药水 0号 速度药水，23 张牌 / 0 张已升级，5 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、唤起（`Invoke`）〔费 1〕、眼部攻击（`GoForTheEyes`）〔费 0，伤害字段 3〕、拆卸（`Dismantle`）〔费 1，伤害字段 8〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、跃跃欲试（`ExpectAFight`）〔费 3，附魔 Imbued=1，格挡字段 15〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 ×2、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、啄击（`Peck`）〔费 1，伤害字段 2〕、恶魔形态（`DemonFormCard`）〔费 3〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、紫水晶茄子〔计数 0〕、船夹板〔计数 0〕、放电异虾〔计数 —〕

### 第二幕达到入口层 +7 后首个局外状态

第 2 幕 F23，HP 33/85，金币 28，药水 无，25 张牌 / 2 张已升级，6 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、唤起（`Invoke`）〔费 1〕、眼部攻击（`GoForTheEyes`）〔费 0，伤害字段 3〕、拆卸（`Dismantle`）〔费 1，伤害字段 8〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、跃跃欲试（`ExpectAFight`）+〔费 3，附魔 Imbued=1，格挡字段 20〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、熔融之拳（`MoltenFist`）〔费 1，附魔 Vigorous=8，伤害字段 10〕、啄击（`Peck`）〔费 1，伤害字段 2〕、恶魔形态（`DemonFormCard`）〔费 3〕、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、耸肩无视（`ShrugItOff`）+〔费 1，格挡字段 11〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、紫水晶茄子〔计数 0〕、船夹板〔计数 0〕、放电异虾〔计数 0〕、波纹水盆〔计数 0〕

### 最终战斗入口永久构筑

第 2 幕 F29，HP 54/85，金币 32，药水 无，29 张牌 / 2 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、唤起（`Invoke`）〔费 1〕、眼部攻击（`GoForTheEyes`）〔费 0，伤害字段 3〕、拆卸（`Dismantle`）〔费 1，伤害字段 8〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、跃跃欲试（`ExpectAFight`）+〔费 3，附魔 Imbued=1，格挡字段 20〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、熔融之拳（`MoltenFist`）〔费 1，附魔 Vigorous=8，伤害字段 10〕、啄击（`Peck`）〔费 1，伤害字段 2〕、恶魔形态（`DemonFormCard`）〔费 3〕、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、耸肩无视（`ShrugItOff`）+〔费 1，格挡字段 11〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、紫水晶茄子〔计数 0〕、船夹板〔计数 0〕、放电异虾〔计数 0〕、波纹水盆〔计数 0〕、圆顶礼帽〔计数 0〕、节日拉炮〔计数 0〕

### 真实终止库存

第 2 幕 F29，HP 0/85，金币 32，药水 无，29 张牌 / 2 张已升级，8 件遗物。

- **卡牌** · 打击（`StrikeIronclad`）〔费 1，伤害字段 6〕 ×4、防御（`DefendIronclad`）〔费 1，格挡字段 5〕 ×4、痛击（`Bash`）〔费 2，伤害字段 8〕、进阶之灾（`AscendersBane`）〔原生费用 -1〕、唤起（`Invoke`）〔费 1〕、眼部攻击（`GoForTheEyes`）〔费 0，伤害字段 3〕、拆卸（`Dismantle`）〔费 1，伤害字段 8〕、上勾拳（`Uppercut`）〔费 2，伤害字段 13〕、跃跃欲试（`ExpectAFight`）+〔费 3，附魔 Imbued=1，格挡字段 20〕、完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕、欺凌（`Bully`）〔费 0，伤害字段 4〕、与我一战！（`FightMe`）〔费 2，伤害字段 5〕 ×2、熔融之拳（`MoltenFist`）〔费 1，附魔 Vigorous=8，伤害字段 10〕、啄击（`Peck`）〔费 1，伤害字段 2〕、恶魔形态（`DemonFormCard`）〔费 3〕、闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕、耸肩无视（`ShrugItOff`）+〔费 1，格挡字段 11〕、御血术（`Hemokinesis`）〔费 1，伤害字段 15〕、熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕、双重打击（`TwinStrike`）〔费 1，伤害字段 5〕、剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕、踩踏（`Stomp`）〔费 3，伤害字段 12〕
- **遗物及原生计数** · 燃烧之血〔计数 0〕、万花筒〔计数 0〕、紫水晶茄子〔计数 0〕、船夹板〔计数 0〕、放电异虾〔计数 0〕、波纹水盆〔计数 3〕、圆顶礼帽〔计数 0〕、节日拉炮〔计数 0〕

## 真实卡牌奖励

B-XL 读出来自同身份重放并逐项复核实际选择。带 `—` 的奖励步骤由历史路径的固定回退处理，实际菜单照常保留。中文名称为已有索引别名，实际卡面字段来自 v0.113.0。

<a id="s2"></a>
### 卡奖 · 步 2 · 第 1 幕 F0

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 宇宙冷漠（`CosmicIndifference`）〔费 1，格挡字段 6〕 | [宇宙冷漠](../cards.md#card-cosmicindifference) · 获得格挡，从弃牌堆选一张牌放到抽牌堆顶。 | 合法 | 0.213053 | 未选 |
| 1 | 唤起（`Invoke`）〔费 1〕 | [唤起](../cards.md#card-invoke) · 下一回合获得 2 点召唤和 2 能量，升级后两者各为 3。 | 合法 | 0.307121 | 实际选择 |
| 2 | 全息影像（`Hologram`）〔费 1，格挡字段 3〕 | [全息影像](../cards.md#card-hologram) | 合法 | 0.215495 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.247183 | 未选 |

**实际结算** · 牌组 + 唤起〔费 1〕 ×1。

<a id="s4"></a>
### 卡奖 · 步 4 · 第 1 幕 F0

HP 64/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 眼部攻击（`GoForTheEyes`）〔费 0，伤害字段 3〕 | [眼部攻击](../cards.md#card-gofortheeyes) · Go for the Eyes. Cost 0. Deal `base_damage`; if the target currently intends to attack, apply 1 Weak (2 upgraded). | 合法 | 0.416107 | 实际选择 |
| 1 | `ArrowStab`〔费 1，伤害字段 9〕 | [`ArrowStab`](../cards.md#card-arrowstab) · 攻击单个敌人。有箭且手牌有空位时，可从弃牌堆选一张 Shoot 牌入手。 | 合法 | 0.305905 | 未选 |
| 2 | 负能量脉冲（`NegativePulse`）〔费 1，格挡字段 5〕 | [负能量脉冲](../cards.md#card-negativepulse) · Negative Pulse (Common, 1 energy, Skill, AllEnemies). Gain 5 Block, then apply 7 Doom to ALL enemies. | 合法 | 0.285521 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.307121 | 未选 |

**实际结算** · 牌组 + 眼部攻击〔费 0，伤害字段 3〕 ×1。

<a id="s23"></a>
### 卡奖 · 步 23 · 第 1 幕 F1

HP 67/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起、眼部攻击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.448803 | 未选 |
| 1 | 拆卸（`Dismantle`）〔费 1，伤害字段 8〕 | [拆卸](../cards.md#card-dismantle) | 合法 | 0.477823 | 实际选择 |
| 2 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | 0.425671 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.436744 | 未选 |

**实际结算** · 牌组 + 拆卸〔费 1，伤害字段 8〕 ×1。

<a id="s47"></a>
### 卡奖 · 步 47 · 第 1 幕 F3

HP 73/80，金币 3，药水 无，16 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕 | [预备打击](../cards.md#card-setupstrikecard) · 攻击并在本回合获得 3 力量，升级后为 4。 | 合法 | 0.520845 | 未选 |
| 1 | 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕 | [火焰屏障](../cards.md#card-flamebarriercard) · Flame Barrier (Uncommon, 2 energy, 12 block, Self). Apply `FlameBarrier` power (which fires Thorns-like 4 damage back on incoming attacks). | 合法 | 0.475417 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.527222 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.507060 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s69"></a>
### 卡奖 · 步 69 · 第 1 幕 F4

HP 75/80，金币 15，药水 0号 癫狂之触，17 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试、熔融之拳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.555924 | 实际选择 |
| 1 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | [余烬](../cards.md#card-cinder) · 攻击单个敌人，再随机消耗手中一张牌。 | 合法 | 0.494144 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.545558 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.527458 | 未选 |

**实际结算** · 牌组 + 完美打击〔费 2，伤害字段 6〕 ×1。

<a id="s90"></a>
### 卡奖 · 步 90 · 第 1 幕 F5

HP 65/80，金币 28，药水 0号 无色药水，18 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试、熔融之拳、完美打击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.439010 | 未选 |
| 1 | 欺凌（`Bully`）〔费 0，伤害字段 4〕 | [欺凌](../cards.md#card-bully) · 攻击单个敌人。按目标每层易伤追加 2 点伤害，升级后追加 3 点。 | 合法 | 0.520234 | 实际选择 |
| 2 | 重振精神（`SecondWind`）〔费 1〕 | [重振精神](../cards.md#card-secondwind) · Second Wind (Uncommon, 1 energy). Exhaust all non-Attacks in hand, gain 5/7 block per exhausted card. | 合法 | 0.402497 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.479484 | 未选 |

**实际结算** · 牌组 + 欺凌〔费 0，伤害字段 4〕 ×1。

<a id="s112"></a>
### 卡奖 · 步 112 · 第 1 幕 F6

HP 63/80，金币 36，药水 无，19 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试、熔融之拳、完美打击、欺凌

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | [御血术](../cards.md#card-hemokinesis) · Hemokinesis (Uncommon, 1 energy, 15/20 damage). Lose 2 HP. | 合法 | 0.479941 | 未选 |
| 1 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.489753 | 未选 |
| 2 | 凶恶（`ViciousCard`）〔费 1〕 | [凶恶](../cards.md#card-viciouscard) · Vicious (Uncommon, 1 energy, Power). | 合法 | 0.454355 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.520110 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s136"></a>
### 卡奖 · 步 136 · 第 1 幕 F8

HP 66/80，金币 46，药水 无，19 张牌 / 0 张已升级，2 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试、熔融之拳、完美打击、欺凌

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.378088 | 未选 |
| 1 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | [与我一战！](../cards.md#card-fightme) | 合法 | 0.498694 | 实际选择 |
| 2 | 欺凌（`Bully`）〔费 0，伤害字段 4〕 | [欺凌](../cards.md#card-bully) · 攻击单个敌人。按目标每层易伤追加 2 点伤害，升级后追加 3 点。 | 合法 | 0.455321 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.419949 | 未选 |

**实际结算** · 牌组 + 与我一战！〔费 2，伤害字段 5〕 ×1。

<a id="s159"></a>
### 卡奖 · 步 159 · 第 1 幕 F11

HP 68/80，金币 93，药水 无，20 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试、熔融之拳、完美打击、欺凌、与我一战！

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 突破（`Breakthrough`）〔费 1，伤害字段 9〕 | [突破](../cards.md#card-breakthrough) · 先失去 1 HP，再伤害所有敌人。 | 合法 | 0.292996 | 未选 |
| 1 | 武装（`Armaments`）〔费 1，格挡字段 5〕 | [武装](../cards.md#card-armaments) · Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card). | 合法 | 0.249477 | 未选 |
| 2 | 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕 | [坚毅](../cards.md#card-truegrit) · True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice. | 合法 | 0.265911 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.312397 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s176"></a>
### 卡奖 · 步 176 · 第 1 幕 F12

HP 66/80，金币 121，药水 无，20 张牌 / 0 张已升级，3 件遗物。

**选前牌组** · 打击 ×5、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试、熔融之拳、完美打击、欺凌、与我一战！

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 凶恶（`ViciousCard`）〔费 1〕 | [凶恶](../cards.md#card-viciouscard) · Vicious (Uncommon, 1 energy, Power). | 合法 | 0.305812 | 未选 |
| 1 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.341060 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.375273 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.362812 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s205"></a>
### 卡奖 · 步 205 · 第 1 幕 F14

HP 59/80，金币 147，药水 0号 格挡药水，21 张牌 / 0 张已升级，4 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试、熔融之拳 ×2、完美打击、欺凌、与我一战！、啄击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 地狱之刃（`InfernalBlade`）〔费 1〕 | [地狱之刃](../cards.md#card-infernalblade) · Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn. | 合法 | 0.732060 | 未选 |
| 1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | [御血术](../cards.md#card-hemokinesis) · Hemokinesis (Uncommon, 1 energy, 15/20 damage). Lose 2 HP. | 合法 | 0.680877 | 未选 |
| 2 | 与我一战！（`FightMe`）〔费 2，伤害字段 5〕 | [与我一战！](../cards.md#card-fightme) | 合法 | 0.812983 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.701755 | 未选 |

**实际结算** · 牌组 + 与我一战！〔费 2，伤害字段 5〕 ×1。

<a id="s246"></a>
### 卡奖 · 步 246 · 第 1 幕 F16

HP 33/80，金币 188，药水 0号 速度药水，22 张牌 / 0 张已升级，4 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试、熔融之拳 ×2、完美打击、欺凌、与我一战！ ×2、啄击

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 祭品（`Offering`）〔费 0〕 | [祭品](../cards.md#card-offering) · Offering (Rare, 0 energy, Exhaust). Lose 6 HP, gain 2 energy, draw 3. | 合法 | 0.344199 | 未选 |
| 1 | 恶魔形态（`DemonFormCard`）〔费 3〕 | [恶魔形态](../cards.md#card-demonformcard) · Demon Form (Rare, 3 energy, Power). +2 Strength each turn. | 合法 | 0.408003 | 实际选择 |
| 2 | 主宰（`Dominate`）〔费 1〕 | [主宰](../cards.md#card-dominate) · Dominate (Uncommon, 1 energy, Skill, Enemy). | 合法 | 0.313876 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.275802 | 未选 |

**实际结算** · 牌组 + 恶魔形态〔费 3〕 ×1。

<a id="s268"></a>
### 卡奖 · 步 268 · 第 2 幕 F17

HP 76/80，金币 278，药水 无，23 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试〔附魔 Imbued=1〕、熔融之拳 ×2、完美打击、欺凌、与我一战！ ×2、啄击、恶魔形态

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕 | [闪电霹雳](../cards.md#card-thunderclap) · Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1). | 合法 | 0.993970 | 实际选择 |
| 1 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.993927 | 未选 |
| 2 | 彼岸咆哮（`HowlFromBeyond`）+〔费 3，伤害字段 24〕 | [彼岸咆哮](../cards.md#card-howlfrombeyond) · Howl from Beyond (Uncommon, 3 energy, `AllEnemies` 16 damage). | 合法 | 0.993634 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.992976 | 未选 |

**实际结算** · 牌组 + 闪电霹雳〔费 1，伤害字段 4〕 ×1。

<a id="s292"></a>
### 卡奖 · 步 292 · 第 2 幕 F20

HP 80/80，金币 302，药水 0号 果汁，23 张牌 / 0 张已升级，5 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试〔附魔 Imbued=1〕、完美打击、欺凌、与我一战！ ×2、熔融之拳〔附魔 Vigorous=8〕、啄击、恶魔形态、闪电霹雳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 无惧疼痛（`FeelNoPainCard`）〔费 1〕 | [无惧疼痛](../cards.md#card-feelnopaincard) · Feel No Pain (Uncommon, 1 energy, Power). Gain block-on-exhaust. | 合法 | 0.992485 | 未选 |
| 1 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.994408 | 未选 |
| 2 | 耸肩无视（`ShrugItOff`）+〔费 1，格挡字段 11〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.994437 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.993468 | 未选 |

**实际结算** · 牌组 + 耸肩无视+〔费 1，格挡字段 11〕 ×1。

<a id="s327"></a>
### 卡奖 · 步 327 · 第 2 幕 F23

HP 33/85，金币 28，药水 0号 赌徒特酿，25 张牌 / 2 张已升级，6 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试+〔附魔 Imbued=1〕、完美打击、欺凌、与我一战！ ×2、熔融之拳〔附魔 Vigorous=8〕、啄击、恶魔形态、闪电霹雳、耸肩无视+、御血术

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕 | [铁斩波](../cards.md#card-ironwave) · Iron Wave (Common, 1 energy, 5 damage + 5 block). | 合法 | 0.934728 | 未选 |
| 1 | 破灭（`Havoc`）〔费 1〕 | [破灭](../cards.md#card-havoc) · Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust). | 合法 | 0.926969 | 未选 |
| 2 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | [灰烬打击](../cards.md#card-ashenstrike) · 攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。 | 合法 | 0.936053 | 未选 |
| 跳过 | 跳过 | — | 合法 | 0.938048 | 实际选择 |

**实际结算** · 公开库存相同。

<a id="s353"></a>
### 卡奖 · 步 353 · 第 2 幕 F26

HP 64/85，金币 91，药水 无，25 张牌 / 2 张已升级，8 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试+〔附魔 Imbued=1〕、完美打击、欺凌、与我一战！ ×2、熔融之拳〔附魔 Vigorous=8〕、啄击、恶魔形态、闪电霹雳、耸肩无视+、御血术

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕 | [耸肩无视](../cards.md#card-shrugitoff) · Shrug It Off (Common, 1 energy, 8 block, draw 1). | 合法 | 0.987202 | 未选 |
| 1 | 头槌（`Headbutt`）〔费 1，伤害字段 9〕 | [头槌](../cards.md#card-headbutt) · Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile. | 合法 | 0.987440 | 未选 |
| 2 | 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕 | [熔融之拳](../cards.md#card-moltenfist) | 合法 | 0.988833 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.987737 | 未选 |

**实际结算** · 牌组 + 熔融之拳〔费 1，伤害字段 10〕 ×1。

<a id="s370"></a>
### 卡奖 · 步 370 · 第 2 幕 F27

HP 54/85，金币 109，药水 无，26 张牌 / 2 张已升级，8 件遗物。

**选前牌组** · 打击 ×4、防御 ×4、痛击、进阶之灾、唤起、眼部攻击、拆卸、上勾拳、跃跃欲试+〔附魔 Imbued=1〕、完美打击、欺凌、与我一战！ ×2、熔融之拳〔附魔 Vigorous=8〕、啄击、恶魔形态、闪电霹雳、耸肩无视+、御血术、熔融之拳

| 奖励槽 | 原生奖励卡面 | 机制索引 | 可选性 | B-XL 读出 | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕 | [完美打击](../cards.md#card-perfectedstrike) · 攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。 | 合法 | 0.978199 | 未选 |
| 1 | 旋风斩（`Whirlwind`）〔原生费用 -1，伤害字段 5〕 | [旋风斩](../cards.md#card-whirlwind) | 合法 | 0.975488 | 未选 |
| 2 | 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕 | [双重打击](../cards.md#card-twinstrike) · Twin Strike (Common, 1 energy, 5 dmg × 2). | 合法 | 0.978616 | 实际选择 |
| 跳过 | 跳过 | — | 合法 | 0.977520 | 未选 |

**实际结算** · 牌组 + 双重打击〔费 1，伤害字段 5〕 ×1。

## 营火、商店、事件及其他局外菜单

各行的合法动作来自当时原生菜单。开局奖励、事件选项与幕间 Ancient 也按真实步骤列出。

<a id="s0"></a>
### 步 0 · 第 1 幕 F0 · 事件 `Neow`

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，1 件遗物。

- **可选** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.、`EventChoice { idx: 1 }` · positive_2 · Gain a positive relic.、`EventChoice { idx: 2 }` · cursed · Gain a cursed relic.
- **实际** · `EventChoice { idx: 0 }` · positive_1 · Gain a positive relic.
- **结算** · 遗物 万花筒 无 → (None, True)

<a id="s1"></a>
### 步 1 · 第 1 幕 F0 · 战后奖励

HP 64/80，金币 99，药水 无，11 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · CardPick、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · CardPick
- **结算** · 公开库存相同

<a id="s3"></a>
### 步 3 · 第 1 幕 F0 · 战后奖励

HP 64/80，金币 99，药水 无，12 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s22"></a>
### 步 22 · 第 1 幕 F1 · 战后奖励

HP 67/80，金币 99，药水 无，13 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s24"></a>
### 步 24 · 第 1 幕 F1 · 战后奖励

HP 67/80，金币 99，药水 无，14 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 99 → 112

<a id="s26"></a>
### 步 26 · 第 1 幕 F2 · 商店

HP 67/80，金币 112，药水 无，14 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | 77 | 可买 |  |
| cards/1 | 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 | 37 | 可买 | 特价 |
| cards/2 | 跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕 | 72 | 可买 |  |
| cards/3 | 放血（`Bloodletting`）〔费 0〕 | 72 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 76 | 可买 |  |
| cards/5 | 勒紧（`Fasten`）〔费 1〕 | 89 | 可买 |  |
| cards/6 | 炼制药水（`Alchemize`）〔费 1〕 | 175 | 当前不可买 |  |
| relics/0 | 打击木偶（`StrikeDummy`） | 165 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 197 | 当前不可买 |  |
| relics/2 | 工具箱（`Toolbox`） | 184 | 当前不可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 51 | 可买 |  |
| potions/1 | 能力药水（`PowerPotion`） | 50 | 可买 |  |
| potions/2 | 虚弱药水（`WeakPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 13 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 灰烬打击〔费 1，伤害字段 6〕 · 77 金币、`ShopBuyCard { idx: 1 }` · 上勾拳〔费 2，伤害字段 13〕 · 37 金币、`ShopBuyCard { idx: 2 }` · 跃跃欲试〔费 3，格挡字段 15〕 · 72 金币、`ShopBuyCard { idx: 3 }` · 放血〔费 0〕 · 72 金币、`ShopBuyCard { idx: 4 }` · 杂耍〔费 1〕 · 76 金币、`ShopBuyCard { idx: 5 }` · 勒紧〔费 1〕 · 89 金币、`ShopBuyPotion { idx: 0 }` · 肌肉药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 能力药水 · 50 金币、`ShopBuyPotion { idx: 2 }` · 虚弱药水 · 52 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 9 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 11 }` · 唤起〔费 1〕、`ShopRemoveCard { deck_idx: 12 }` · 眼部攻击〔费 0，伤害字段 3〕、`ShopRemoveCard { deck_idx: 13 }` · 拆卸〔费 1，伤害字段 8〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 上勾拳〔费 2，伤害字段 13〕 · 37 金币
- **结算** · 金币 112 → 75 · 牌组 + 上勾拳〔费 2，伤害字段 13〕 ×1

<a id="s27"></a>
### 步 27 · 第 1 幕 F2 · 商店

HP 67/80，金币 75，药水 无，15 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | 77 | 当前不可买 |  |
| cards/1 | 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 | 999999 | 当前不可买 | 特价 |
| cards/2 | 跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕 | 72 | 可买 |  |
| cards/3 | 放血（`Bloodletting`）〔费 0〕 | 72 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 76 | 当前不可买 |  |
| cards/5 | 勒紧（`Fasten`）〔费 1〕 | 89 | 当前不可买 |  |
| cards/6 | 炼制药水（`Alchemize`）〔费 1〕 | 175 | 当前不可买 |  |
| relics/0 | 打击木偶（`StrikeDummy`） | 165 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 197 | 当前不可买 |  |
| relics/2 | 工具箱（`Toolbox`） | 184 | 当前不可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 51 | 可买 |  |
| potions/1 | 能力药水（`PowerPotion`） | 50 | 可买 |  |
| potions/2 | 虚弱药水（`WeakPotion`） | 52 | 可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `ShopBuyCard { idx: 2 }` · 跃跃欲试〔费 3，格挡字段 15〕 · 72 金币、`ShopBuyCard { idx: 3 }` · 放血〔费 0〕 · 72 金币、`ShopBuyPotion { idx: 0 }` · 肌肉药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 能力药水 · 50 金币、`ShopBuyPotion { idx: 2 }` · 虚弱药水 · 52 金币、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 2 }` · 跃跃欲试〔费 3，格挡字段 15〕 · 72 金币
- **结算** · 金币 75 → 3 · 牌组 + 跃跃欲试〔费 3，格挡字段 15〕 ×1

<a id="s28"></a>
### 步 28 · 第 1 幕 F2 · 商店

HP 67/80，金币 3，药水 无，16 张牌 / 0 张已升级，2 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕 | 77 | 当前不可买 |  |
| cards/1 | 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕 | 999999 | 当前不可买 | 特价 |
| cards/2 | 跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕 | 999999 | 当前不可买 |  |
| cards/3 | 放血（`Bloodletting`）〔费 0〕 | 72 | 当前不可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 76 | 当前不可买 |  |
| cards/5 | 勒紧（`Fasten`）〔费 1〕 | 89 | 当前不可买 |  |
| cards/6 | 炼制药水（`Alchemize`）〔费 1〕 | 175 | 当前不可买 |  |
| relics/0 | 打击木偶（`StrikeDummy`） | 165 | 当前不可买 |  |
| relics/1 | 锚（`Anchor`） | 197 | 当前不可买 |  |
| relics/2 | 工具箱（`Toolbox`） | 184 | 当前不可买 |  |
| potions/0 | 肌肉药水（`FlexPotion`） | 51 | 当前不可买 |  |
| potions/1 | 能力药水（`PowerPotion`） | 50 | 当前不可买 |  |
| potions/2 | 虚弱药水（`WeakPotion`） | 52 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s46"></a>
### 步 46 · 第 1 幕 F3 · 战后奖励

HP 73/80，金币 3，药水 无，16 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s48"></a>
### 步 48 · 第 1 幕 F3 · 战后奖励

HP 73/80，金币 3，药水 无，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 3 → 15

<a id="s67"></a>
### 步 67 · 第 1 幕 F4 · 战后奖励

HP 75/80，金币 15，药水 无，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Potion/TouchOfInsanity、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Potion/TouchOfInsanity、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/TouchOfInsanity
- **结算** · 药水 无 → 癫狂之触

<a id="s68"></a>
### 步 68 · 第 1 幕 F4 · 战后奖励

HP 75/80，金币 15，药水 0号 癫狂之触，17 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s70"></a>
### 步 70 · 第 1 幕 F4 · 战后奖励

HP 75/80，金币 15，药水 0号 癫狂之触，18 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 15 → 28

<a id="s88"></a>
### 步 88 · 第 1 幕 F5 · 战后奖励

HP 65/80，金币 28，药水 无，18 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 1 }` · Potion/ColorlessPotion、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 1 }` · Potion/ColorlessPotion、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/ColorlessPotion
- **结算** · 药水 无 → 无色药水

<a id="s89"></a>
### 步 89 · 第 1 幕 F5 · 战后奖励

HP 65/80，金币 28，药水 0号 无色药水，18 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/8、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s91"></a>
### 步 91 · 第 1 幕 F5 · 战后奖励

HP 65/80，金币 28，药水 0号 无色药水，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/8、`SkipReward { idx: 0 }` · Gold/8、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/8
- **结算** · 金币 28 → 36

<a id="s111"></a>
### 步 111 · 第 1 幕 F6 · 战后奖励

HP 63/80，金币 36，药水 无，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/FyshOil、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/FyshOil、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s113"></a>
### 步 113 · 第 1 幕 F6 · 战后奖励

HP 63/80，金币 36，药水 无，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · Potion/FyshOil、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · Potion/FyshOil、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Potion/FyshOil
- **结算** · 药水 无 → 异鱼之油

<a id="s114"></a>
### 步 114 · 第 1 幕 F6 · 战后奖励

HP 63/80，金币 36，药水 0号 异鱼之油，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 36 → 46

<a id="s116"></a>
### 步 116 · 第 1 幕 F7 · 营火

HP 63/80，金币 46，药水 0号 异鱼之油，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 63 → 80

<a id="s135"></a>
### 步 135 · 第 1 幕 F8 · 战后奖励

HP 66/80，金币 46，药水 无，19 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`TakeReward { idx: 1 }` · CardPick、`SkipReward { idx: 0 }` · Gold/10、`SkipReward { idx: 1 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · CardPick
- **结算** · 公开库存相同

<a id="s137"></a>
### 步 137 · 第 1 幕 F8 · 战后奖励

HP 66/80，金币 46，药水 无，20 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/10、`SkipReward { idx: 0 }` · Gold/10、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/10
- **结算** · 金币 46 → 56

<a id="s139"></a>
### 步 139 · 第 1 幕 F9 · 战后奖励

HP 66/80，金币 93，药水 无，20 张牌 / 0 张已升级，2 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/AmethystAubergine、`SkipReward { idx: 0 }` · Chest/AmethystAubergine、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Chest/AmethystAubergine
- **结算** · 遗物 紫水晶茄子 无 → (None, True)

<a id="s141"></a>
### 步 141 · 第 1 幕 F10 · 营火

HP 66/80，金币 93，药水 无，20 张牌 / 0 张已升级，3 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 66 → 80

<a id="s158"></a>
### 步 158 · 第 1 幕 F11 · 战后奖励

HP 68/80，金币 93，药水 无，20 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s160"></a>
### 步 160 · 第 1 幕 F11 · 战后奖励

HP 68/80，金币 93，药水 无，20 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/13、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 93 → 108

<a id="s161"></a>
### 步 161 · 第 1 幕 F11 · 战后奖励

HP 68/80，金币 108，药水 无，20 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/13、`SkipReward { idx: 0 }` · Gold/13、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/13
- **结算** · 金币 108 → 121

<a id="s175"></a>
### 步 175 · 第 1 幕 F12 · 战后奖励

HP 66/80，金币 121，药水 无，20 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s177"></a>
### 步 177 · 第 1 幕 F12 · 战后奖励

HP 66/80，金币 121，药水 无，21 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 121 → 136

<a id="s178"></a>
### 步 178 · 第 1 幕 F12 · 战后奖励

HP 66/80，金币 136，药水 无，21 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/11
- **结算** · 金币 136 → 147

<a id="s180"></a>
### 步 180 · 第 1 幕 F13 · 事件 `WoodCarvings`

HP 66/80，金币 147，药水 无，21 张牌 / 0 张已升级，3 件遗物。

- **可选** · `EventChoice { idx: 0 }` · bird · Transform a Basic card into Peck.、`EventChoice { idx: 1 }` · snake · Enchant a card with Slither.、`EventChoice { idx: 2 }` · torus · Transform a Basic card into Toric Toughness.
- **实际** · `EventChoice { idx: 0 }` · bird · Transform a Basic card into Peck.
- **结算** · 公开库存相同

<a id="s181"></a>
### 步 181 · 第 1 幕 F13 · 地图

HP 66/80，金币 147，药水 无，21 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TransformDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕、`TransformDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`TransformDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`TransformDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`TransformDeckCard { idx: 8 }` · 防御〔费 1，格挡字段 5〕、`TransformDeckCard { idx: 9 }` · 痛击〔费 2，伤害字段 8〕
- **实际** · `TransformDeckCard { idx: 4 }` · 打击〔费 1，伤害字段 6〕
- **结算** · 牌组 − 打击〔费 1，伤害字段 6〕 ×1、+ 啄击〔费 1，伤害字段 2〕 ×1

<a id="s202"></a>
### 步 202 · 第 1 幕 F14 · 战后奖励

HP 59/80，金币 147，药水 无，21 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Potion/BlockPotion、`TakeReward { idx: 3 }` · Relic/HornCleat、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Potion/BlockPotion、`SkipReward { idx: 3 }` · Relic/HornCleat、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Potion/BlockPotion
- **结算** · 药水 无 → 格挡药水

<a id="s203"></a>
### 步 203 · 第 1 幕 F14 · 战后奖励

HP 59/80，金币 147，药水 0号 格挡药水，21 张牌 / 0 张已升级，3 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · Relic/HornCleat、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · Relic/HornCleat、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · Relic/HornCleat
- **结算** · 遗物 船夹板 无 → (None, True)

<a id="s204"></a>
### 步 204 · 第 1 幕 F14 · 战后奖励

HP 59/80，金币 147，药水 0号 格挡药水，21 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 4 }` · CardPick
- **结算** · 公开库存相同

<a id="s206"></a>
### 步 206 · 第 1 幕 F14 · 战后奖励

HP 59/80，金币 147，药水 0号 格挡药水，22 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 147 → 162

<a id="s207"></a>
### 步 207 · 第 1 幕 F14 · 战后奖励

HP 59/80，金币 162，药水 0号 格挡药水，22 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`SkipReward { idx: 0 }` · Gold/26、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/26
- **结算** · 金币 162 → 188

<a id="s209"></a>
### 步 209 · 第 1 幕 F15 · 营火

HP 59/80，金币 188，药水 0号 格挡药水，22 张牌 / 0 张已升级，4 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 59 → 80

<a id="s244"></a>
### 步 244 · 第 1 幕 F16 · 战后奖励

HP 33/80，金币 188，药水 无，22 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Potion/SpeedPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Potion/SpeedPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Potion/SpeedPotion
- **结算** · 药水 无 → 速度药水

<a id="s245"></a>
### 步 245 · 第 1 幕 F16 · 战后奖励

HP 33/80，金币 188，药水 0号 速度药水，22 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s247"></a>
### 步 247 · 第 1 幕 F16 · 战后奖励

HP 33/80，金币 188，药水 0号 速度药水，23 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/75、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 188 → 203

<a id="s248"></a>
### 步 248 · 第 1 幕 F16 · 战后奖励

HP 33/80，金币 203，药水 0号 速度药水，23 张牌 / 0 张已升级，4 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/75、`SkipReward { idx: 0 }` · Gold/75、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/75
- **结算** · HP 33 → 70 · 金币 203 → 278

<a id="s249"></a>
### 步 249 · 第 1 幕 F16 · Boss 奖励

HP 70/80，金币 278，药水 0号 速度药水，23 张牌 / 0 张已升级，4 件遗物。

- **可选** · `PickBossRelic { idx: 0 }` · 放电异虾、`PickBossRelic { idx: 1 }` · 炼金箱、`PickBossRelic { idx: 2 }` · 欧洛巴斯之触、`DiscardPotion { potion_slot: 0 }`
- **实际** · `PickBossRelic { idx: 0 }` · 放电异虾
- **结算** · 遗物 放电异虾 无 → (None, True)

<a id="s250"></a>
### 步 250 · 第 2 幕 F16 · 地图

HP 70/80，金币 278，药水 0号 速度药水，23 张牌 / 0 张已升级，5 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕
- **实际** · `EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕
- **结算** · 牌组 − 跃跃欲试〔费 3，格挡字段 15〕 ×1、+ 跃跃欲试〔费 3，附魔 Imbued=1，格挡字段 15〕 ×1

<a id="s267"></a>
### 步 267 · 第 2 幕 F17 · 战后奖励

HP 76/80，金币 278，药水 无，23 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Potion/BloodPotion、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Potion/BloodPotion、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s269"></a>
### 步 269 · 第 2 幕 F17 · 战后奖励

HP 76/80，金币 278，药水 无，24 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Potion/BloodPotion、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Potion/BloodPotion、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Potion/BloodPotion
- **结算** · 药水 无 → 鲜血药水

<a id="s270"></a>
### 步 270 · 第 2 幕 F17 · 战后奖励

HP 76/80，金币 278，药水 0号 鲜血药水，24 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/9、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 278 → 293

<a id="s271"></a>
### 步 271 · 第 2 幕 F17 · 战后奖励

HP 76/80，金币 293，药水 0号 鲜血药水，24 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/9、`SkipReward { idx: 0 }` · Gold/9、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Gold/9
- **结算** · 金币 293 → 302

<a id="s273"></a>
### 步 273 · 第 2 幕 F18 · 事件 `SlipperyBridge`

HP 76/80，金币 302，药水 0号 鲜血药水，24 张牌 / 0 张已升级，5 件遗物。

- **可选** · `EventChoice { idx: 0 }` · overcome · Lose a random card.、`EventChoice { idx: 1 }` · hold_on · Take 3 damage, reroll card.、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `EventChoice { idx: 0 }` · overcome · Lose a random card.
- **结算** · 牌组 − 熔融之拳〔费 1，伤害字段 10〕 ×1

<a id="s275"></a>
### 步 275 · 第 2 幕 F19 · 事件 `StoneOfAllTime`

HP 76/80，金币 302，药水 0号 鲜血药水，23 张牌 / 0 张已升级，5 件遗物。

- **可选** · `EventChoice { idx: 0 }` · lift · Discard a potion, gain 10 Max HP.、`EventChoice { idx: 1 }` · push · Take 6 damage, enchant a card with Vigorous +8.
- **实际** · `EventChoice { idx: 1 }` · push · Take 6 damage, enchant a card with Vigorous +8.
- **结算** · HP 76 → 70

<a id="s276"></a>
### 步 276 · 第 2 幕 F19 · 地图

HP 70/80，金币 302，药水 0号 鲜血药水，23 张牌 / 0 张已升级，5 件遗物。

- **可选** · `EnchantDeckCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`EnchantDeckCard { idx: 4 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`EnchantDeckCard { idx: 8 }` · 痛击〔费 2，伤害字段 8〕、`EnchantDeckCard { idx: 9 }` · 进阶之灾〔原生费用 -1〕、`EnchantDeckCard { idx: 10 }` · 唤起〔费 1〕、`EnchantDeckCard { idx: 11 }` · 眼部攻击〔费 0，伤害字段 3〕、`EnchantDeckCard { idx: 12 }` · 拆卸〔费 1，伤害字段 8〕、`EnchantDeckCard { idx: 13 }` · 上勾拳〔费 2，伤害字段 13〕、`EnchantDeckCard { idx: 14 }` · 跃跃欲试〔费 3，附魔 Imbued=1，格挡字段 15〕
- **实际** · `EnchantDeckCard { idx: 11 }` · 眼部攻击〔费 0，伤害字段 3〕
- **结算** · 牌组 − 熔融之拳〔费 1，伤害字段 10〕 ×1、+ 熔融之拳〔费 1，附魔 Vigorous=8，伤害字段 10〕 ×1

<a id="s290"></a>
### 步 290 · 第 2 幕 F20 · 战后奖励

HP 80/80，金币 302，药水 无，23 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Potion/FruitJuice、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Potion/FruitJuice、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Potion/FruitJuice
- **结算** · 药水 无 → 果汁

<a id="s291"></a>
### 步 291 · 第 2 幕 F20 · 战后奖励

HP 80/80，金币 302，药水 0号 果汁，23 张牌 / 0 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · CardPick、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · CardPick
- **结算** · 公开库存相同

<a id="s293"></a>
### 步 293 · 第 2 幕 F20 · 战后奖励

HP 80/80，金币 302，药水 0号 果汁，24 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 302 → 317

<a id="s294"></a>
### 步 294 · 第 2 幕 F20 · 战后奖励

HP 80/80，金币 317，药水 0号 果汁，24 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`、`UsePotionOutOfCombat { potion_slot: 0 }`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `UsePotionOutOfCombat { potion_slot: 0 }`
- **结算** · HP 80 → 85 · 最大 HP 80 → 85 · 药水 果汁 → 无

<a id="s295"></a>
### 步 295 · 第 2 幕 F20 · 战后奖励

HP 85/85，金币 317，药水 无，24 张牌 / 1 张已升级，5 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `TakeReward { idx: 0 }` · Gold/12
- **结算** · 金币 317 → 329

<a id="s297"></a>
### 步 297 · 第 2 幕 F21 · 商店

HP 85/85，金币 329，药水 无，24 张牌 / 1 张已升级，5 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 50 | 可买 |  |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 78 | 可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 50 | 可买 |  |
| cards/3 | 燃烧契约（`BurningPact`）〔费 1〕 | 72 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 36 | 可买 | 特价 |
| cards/5 | 震荡波（`Shockwave`）〔费 2〕 | 84 | 可买 |  |
| cards/6 | 滚石（`RollingBoulder`）〔费 3〕 | 175 | 可买 |  |
| relics/0 | 波纹水盆（`RippleBasin`） | 223 | 可买 |  |
| relics/1 | 锁镰（`Kusarigama`） | 206 | 可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 200 | 可买 |  |
| potions/0 | 能力药水（`PowerPotion`） | 51 | 可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 51 | 可买 |  |
| potions/2 | 赌徒特酿（`GamblersBrew`） | 74 | 可买 |  |
| 删牌 | 当前可删对象 23 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 余烬〔费 2，伤害字段 18〕 · 50 金币、`ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 78 金币、`ShopBuyCard { idx: 2 }` · 挑衅〔费 1，格挡字段 6〕 · 50 金币、`ShopBuyCard { idx: 3 }` · 燃烧契约〔费 1〕 · 72 金币、`ShopBuyCard { idx: 4 }` · 杂耍〔费 1〕 · 36 金币、`ShopBuyCard { idx: 5 }` · 震荡波〔费 2〕 · 84 金币、`ShopBuyCard { idx: 6 }` · 滚石〔费 3〕 · 175 金币、`ShopBuyRelic { idx: 0 }` · 波纹水盆 · 223 金币、`ShopBuyRelic { idx: 1 }` · 锁镰 · 206 金币、`ShopBuyRelic { idx: 2 }` · 肮脏地毯 · 200 金币、`ShopBuyPotion { idx: 0 }` · 能力药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 火焰药水 · 51 金币、`ShopBuyPotion { idx: 2 }` · 赌徒特酿 · 74 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 10 }` · 唤起〔费 1〕、`ShopRemoveCard { deck_idx: 11 }` · 眼部攻击〔费 0，伤害字段 3〕、`ShopRemoveCard { deck_idx: 12 }` · 拆卸〔费 1，伤害字段 8〕、`ShopRemoveCard { deck_idx: 13 }` · 上勾拳〔费 2，伤害字段 13〕、`ShopRemoveCard { deck_idx: 14 }` · 跃跃欲试〔费 3，附魔 Imbued=1，格挡字段 15〕、`ShopRemoveCard { deck_idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 欺凌〔费 0，伤害字段 4〕、`ShopRemoveCard { deck_idx: 17 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 18 }` · 熔融之拳〔费 1，附魔 Vigorous=8，伤害字段 10〕、`ShopRemoveCard { deck_idx: 19 }` · 啄击〔费 1，伤害字段 2〕、`ShopRemoveCard { deck_idx: 20 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 21 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 22 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ShopRemoveCard { deck_idx: 23 }` · 耸肩无视+〔费 1，格挡字段 11〕、`LeaveShop`
- **实际** · `ShopBuyRelic { idx: 0 }` · 波纹水盆 · 223 金币
- **结算** · 金币 329 → 106 · 遗物 波纹水盆 无 → (None, True)

<a id="s298"></a>
### 步 298 · 第 2 幕 F21 · 商店

HP 85/85，金币 106，药水 无，24 张牌 / 1 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 50 | 可买 |  |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 78 | 可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 50 | 可买 |  |
| cards/3 | 燃烧契约（`BurningPact`）〔费 1〕 | 72 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 36 | 可买 | 特价 |
| cards/5 | 震荡波（`Shockwave`）〔费 2〕 | 84 | 可买 |  |
| cards/6 | 滚石（`RollingBoulder`）〔费 3〕 | 175 | 当前不可买 |  |
| relics/0 | 波纹水盆（`RippleBasin`） | 999999 | 当前不可买 |  |
| relics/1 | 锁镰（`Kusarigama`） | 206 | 当前不可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 200 | 当前不可买 |  |
| potions/0 | 能力药水（`PowerPotion`） | 51 | 可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 51 | 可买 |  |
| potions/2 | 赌徒特酿（`GamblersBrew`） | 74 | 可买 |  |
| 删牌 | 当前可删对象 23 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 余烬〔费 2，伤害字段 18〕 · 50 金币、`ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 78 金币、`ShopBuyCard { idx: 2 }` · 挑衅〔费 1，格挡字段 6〕 · 50 金币、`ShopBuyCard { idx: 3 }` · 燃烧契约〔费 1〕 · 72 金币、`ShopBuyCard { idx: 4 }` · 杂耍〔费 1〕 · 36 金币、`ShopBuyCard { idx: 5 }` · 震荡波〔费 2〕 · 84 金币、`ShopBuyPotion { idx: 0 }` · 能力药水 · 51 金币、`ShopBuyPotion { idx: 1 }` · 火焰药水 · 51 金币、`ShopBuyPotion { idx: 2 }` · 赌徒特酿 · 74 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 10 }` · 唤起〔费 1〕、`ShopRemoveCard { deck_idx: 11 }` · 眼部攻击〔费 0，伤害字段 3〕、`ShopRemoveCard { deck_idx: 12 }` · 拆卸〔费 1，伤害字段 8〕、`ShopRemoveCard { deck_idx: 13 }` · 上勾拳〔费 2，伤害字段 13〕、`ShopRemoveCard { deck_idx: 14 }` · 跃跃欲试〔费 3，附魔 Imbued=1，格挡字段 15〕、`ShopRemoveCard { deck_idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 欺凌〔费 0，伤害字段 4〕、`ShopRemoveCard { deck_idx: 17 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 18 }` · 熔融之拳〔费 1，附魔 Vigorous=8，伤害字段 10〕、`ShopRemoveCard { deck_idx: 19 }` · 啄击〔费 1，伤害字段 2〕、`ShopRemoveCard { deck_idx: 20 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 21 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 22 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ShopRemoveCard { deck_idx: 23 }` · 耸肩无视+〔费 1，格挡字段 11〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 御血术〔费 1，伤害字段 15〕 · 78 金币
- **结算** · 金币 106 → 28 · 牌组 + 御血术〔费 1，伤害字段 15〕 ×1

<a id="s299"></a>
### 步 299 · 第 2 幕 F21 · 商店

HP 85/85，金币 28，药水 无，25 张牌 / 1 张已升级，6 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 余烬（`Cinder`）〔费 2，伤害字段 18〕 | 50 | 当前不可买 |  |
| cards/1 | 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕 | 999999 | 当前不可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 50 | 当前不可买 |  |
| cards/3 | 燃烧契约（`BurningPact`）〔费 1〕 | 72 | 当前不可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 36 | 当前不可买 | 特价 |
| cards/5 | 震荡波（`Shockwave`）〔费 2〕 | 84 | 当前不可买 |  |
| cards/6 | 滚石（`RollingBoulder`）〔费 3〕 | 175 | 当前不可买 |  |
| relics/0 | 波纹水盆（`RippleBasin`） | 999999 | 当前不可买 |  |
| relics/1 | 锁镰（`Kusarigama`） | 206 | 当前不可买 |  |
| relics/2 | 肮脏地毯（`DingyRug`） | 200 | 当前不可买 |  |
| potions/0 | 能力药水（`PowerPotion`） | 51 | 当前不可买 |  |
| potions/1 | 火焰药水（`FirePotion`） | 51 | 当前不可买 |  |
| potions/2 | 赌徒特酿（`GamblersBrew`） | 74 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

<a id="s301"></a>
### 步 301 · 第 2 幕 F22 · 营火

HP 85/85，金币 28，药水 无，25 张牌 / 1 张已升级，6 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }
- **实际** · `RestOption { idx: 1 }` · Smith { enabled: true }
- **结算** · 公开库存相同

<a id="s302"></a>
### 步 302 · 第 2 幕 F22 · 营火

HP 85/85，金币 28，药水 无，25 张牌 / 1 张已升级，6 件遗物。

- **可选** · `SmithCard { idx: 0 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 1 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 2 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 3 }` · 打击〔费 1，伤害字段 6〕、`SmithCard { idx: 4 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 5 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 6 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 7 }` · 防御〔费 1，格挡字段 5〕、`SmithCard { idx: 8 }` · 痛击〔费 2，伤害字段 8〕、`SmithCard { idx: 9 }` · 进阶之灾〔原生费用 -1〕、`SmithCard { idx: 10 }` · 唤起〔费 1〕、`SmithCard { idx: 11 }` · 眼部攻击〔费 0，伤害字段 3〕、`SmithCard { idx: 12 }` · 拆卸〔费 1，伤害字段 8〕、`SmithCard { idx: 13 }` · 上勾拳〔费 2，伤害字段 13〕、`SmithCard { idx: 14 }` · 跃跃欲试〔费 3，附魔 Imbued=1，格挡字段 15〕、`SmithCard { idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`SmithCard { idx: 16 }` · 欺凌〔费 0，伤害字段 4〕、`SmithCard { idx: 17 }` · 与我一战！〔费 2，伤害字段 5〕、`SmithCard { idx: 18 }` · 熔融之拳〔费 1，附魔 Vigorous=8，伤害字段 10〕、`SmithCard { idx: 19 }` · 啄击〔费 1，伤害字段 2〕、`SmithCard { idx: 20 }` · 与我一战！〔费 2，伤害字段 5〕、`SmithCard { idx: 21 }` · 恶魔形态〔费 3〕、`SmithCard { idx: 22 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ConfirmDeckSelection`
- **实际** · `SmithCard { idx: 13 }` · 上勾拳〔费 2，伤害字段 13〕
- **结算** · 牌组 − 跃跃欲试〔费 3，附魔 Imbued=1，格挡字段 15〕 ×1、+ 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕 ×1

<a id="s325"></a>
### 步 325 · 第 2 幕 F23 · 战后奖励

HP 33/85，金币 28，药水 无，25 张牌 / 2 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · Potion/GamblersBrew、`TakeReward { idx: 3 }` · Relic/BowlerHat、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · Potion/GamblersBrew、`SkipReward { idx: 3 }` · Relic/BowlerHat、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · Potion/GamblersBrew
- **结算** · 药水 无 → 赌徒特酿

<a id="s326"></a>
### 步 326 · 第 2 幕 F23 · 战后奖励

HP 33/85，金币 28，药水 0号 赌徒特酿，25 张牌 / 2 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · Relic/BowlerHat、`TakeReward { idx: 4 }` · CardPick、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · Relic/BowlerHat、`SkipReward { idx: 4 }` · CardPick、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 4 }` · CardPick
- **结算** · 公开库存相同

<a id="s328"></a>
### 步 328 · 第 2 幕 F23 · 战后奖励

HP 33/85，金币 28，药水 0号 赌徒特酿，25 张牌 / 2 张已升级，6 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 3 }` · Relic/BowlerHat、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 3 }` · Relic/BowlerHat、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 3 }` · Relic/BowlerHat
- **结算** · 遗物 圆顶礼帽 无 → (None, True)

<a id="s329"></a>
### 步 329 · 第 2 幕 F23 · 战后奖励

HP 33/85，金币 28，药水 0号 赌徒特酿，25 张牌 / 2 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/26、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 28 → 46

<a id="s330"></a>
### 步 330 · 第 2 幕 F23 · 战后奖励

HP 33/85，金币 46，药水 0号 赌徒特酿，25 张牌 / 2 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/26、`SkipReward { idx: 0 }` · Gold/26、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `ProceedRewards`
- **结算** · 公开库存相同

<a id="s332"></a>
### 步 332 · 第 2 幕 F24 · 战后奖励

HP 33/85，金币 91，药水 0号 赌徒特酿，25 张牌 / 2 张已升级，7 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Chest/FestivePopper、`SkipReward { idx: 0 }` · Chest/FestivePopper、`ProceedRewards`、`DiscardPotion { potion_slot: 0 }`
- **实际** · `TakeReward { idx: 0 }` · Chest/FestivePopper
- **结算** · 遗物 节日拉炮 无 → (None, True)

<a id="s334"></a>
### 步 334 · 第 2 幕 F25 · 营火

HP 33/85，金币 91，药水 0号 赌徒特酿，25 张牌 / 2 张已升级，8 件遗物。

- **可选** · `RestOption { idx: 0 }` · Rest、`RestOption { idx: 1 }` · Smith { enabled: true }、`DiscardPotion { potion_slot: 0 }`
- **实际** · `RestOption { idx: 0 }` · Rest
- **结算** · HP 33 → 58

<a id="s352"></a>
### 步 352 · 第 2 幕 F26 · 战后奖励

HP 64/85，金币 91，药水 无，25 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s354"></a>
### 步 354 · 第 2 幕 F26 · 战后奖励

HP 64/85，金币 91，药水 无，26 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/11、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 91 → 109

<a id="s355"></a>
### 步 355 · 第 2 幕 F26 · 战后奖励

HP 64/85，金币 109，药水 无，26 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/11、`SkipReward { idx: 0 }` · Gold/11、`ProceedRewards`
- **实际** · `ProceedRewards`
- **结算** · 公开库存相同

<a id="s369"></a>
### 步 369 · 第 2 幕 F27 · 战后奖励

HP 54/85，金币 109，药水 无，26 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Gold/15、`TakeReward { idx: 2 }` · CardPick、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Gold/15、`SkipReward { idx: 2 }` · CardPick、`ProceedRewards`
- **实际** · `TakeReward { idx: 2 }` · CardPick
- **结算** · 公开库存相同

<a id="s371"></a>
### 步 371 · 第 2 幕 F27 · 战后奖励

HP 54/85，金币 109，药水 无，27 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`TakeReward { idx: 1 }` · Gold/15、`SkipReward { idx: 0 }` · Gold/12、`SkipReward { idx: 1 }` · Gold/15、`ProceedRewards`
- **实际** · `TakeReward { idx: 1 }` · Gold/15
- **结算** · 金币 109 → 127

<a id="s372"></a>
### 步 372 · 第 2 幕 F27 · 战后奖励

HP 54/85，金币 127，药水 无，27 张牌 / 2 张已升级，8 件遗物。

- **可选** · `TakeReward { idx: 0 }` · Gold/12、`SkipReward { idx: 0 }` · Gold/12、`ProceedRewards`
- **实际** · `ProceedRewards`
- **结算** · 公开库存相同

<a id="s374"></a>
### 步 374 · 第 2 幕 F28 · 商店

HP 54/85，金币 127，药水 无，27 张牌 / 2 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | 24 | 可买 | 特价 |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 71 | 可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 49 | 可买 |  |
| cards/3 | 战栗（`Tremble`）〔费 1〕 | 48 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 78 | 可买 |  |
| cards/5 | 生产制造（`Production`）〔费 0〕 | 83 | 可买 |  |
| cards/6 | 熵（`Entropy`）〔费 1〕 | 173 | 当前不可买 |  |
| relics/0 | 骇人头盔（`IntimidatingHelmet`） | 249 | 当前不可买 |  |
| relics/1 | 药水腰带（`PotionBelt`） | 160 | 当前不可买 |  |
| relics/2 | 星系仪（`Orrery`） | 195 | 当前不可买 |  |
| potions/0 | 无色药水（`ColorlessPotion`） | 48 | 可买 |  |
| potions/1 | 攻击药水（`AttackPotion`） | 50 | 可买 |  |
| potions/2 | 痊愈药水（`CureAll`） | 73 | 可买 |  |
| 删牌 | 当前可删对象 26 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 0 }` · 剑柄打击〔费 1，伤害字段 9〕 · 24 金币、`ShopBuyCard { idx: 1 }` · 踩踏〔费 3，伤害字段 12〕 · 71 金币、`ShopBuyCard { idx: 2 }` · 挑衅〔费 1，格挡字段 6〕 · 49 金币、`ShopBuyCard { idx: 3 }` · 战栗〔费 1〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 杂耍〔费 1〕 · 78 金币、`ShopBuyCard { idx: 5 }` · 生产制造〔费 0〕 · 83 金币、`ShopBuyPotion { idx: 0 }` · 无色药水 · 48 金币、`ShopBuyPotion { idx: 1 }` · 攻击药水 · 50 金币、`ShopBuyPotion { idx: 2 }` · 痊愈药水 · 73 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 10 }` · 唤起〔费 1〕、`ShopRemoveCard { deck_idx: 11 }` · 眼部攻击〔费 0，伤害字段 3〕、`ShopRemoveCard { deck_idx: 12 }` · 拆卸〔费 1，伤害字段 8〕、`ShopRemoveCard { deck_idx: 13 }` · 上勾拳〔费 2，伤害字段 13〕、`ShopRemoveCard { deck_idx: 14 }` · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、`ShopRemoveCard { deck_idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 欺凌〔费 0，伤害字段 4〕、`ShopRemoveCard { deck_idx: 17 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 18 }` · 熔融之拳〔费 1，附魔 Vigorous=8，伤害字段 10〕、`ShopRemoveCard { deck_idx: 19 }` · 啄击〔费 1，伤害字段 2〕、`ShopRemoveCard { deck_idx: 20 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 21 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 22 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ShopRemoveCard { deck_idx: 23 }` · 耸肩无视+〔费 1，格挡字段 11〕、`ShopRemoveCard { deck_idx: 24 }` · 御血术〔费 1，伤害字段 15〕、`ShopRemoveCard { deck_idx: 25 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 26 }` · 双重打击〔费 1，伤害字段 5〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 0 }` · 剑柄打击〔费 1，伤害字段 9〕 · 24 金币
- **结算** · 金币 127 → 103 · 牌组 + 剑柄打击〔费 1，伤害字段 9〕 ×1

<a id="s375"></a>
### 步 375 · 第 2 幕 F28 · 商店

HP 54/85，金币 103，药水 无，28 张牌 / 2 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | 999999 | 当前不可买 | 特价 |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 71 | 可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 49 | 可买 |  |
| cards/3 | 战栗（`Tremble`）〔费 1〕 | 48 | 可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 78 | 可买 |  |
| cards/5 | 生产制造（`Production`）〔费 0〕 | 83 | 可买 |  |
| cards/6 | 熵（`Entropy`）〔费 1〕 | 173 | 当前不可买 |  |
| relics/0 | 骇人头盔（`IntimidatingHelmet`） | 249 | 当前不可买 |  |
| relics/1 | 药水腰带（`PotionBelt`） | 160 | 当前不可买 |  |
| relics/2 | 星系仪（`Orrery`） | 195 | 当前不可买 |  |
| potions/0 | 无色药水（`ColorlessPotion`） | 48 | 可买 |  |
| potions/1 | 攻击药水（`AttackPotion`） | 50 | 可买 |  |
| potions/2 | 痊愈药水（`CureAll`） | 73 | 可买 |  |
| 删牌 | 当前可删对象 27 | 100 | 可选 |  |

- **可选** · `ShopBuyCard { idx: 1 }` · 踩踏〔费 3，伤害字段 12〕 · 71 金币、`ShopBuyCard { idx: 2 }` · 挑衅〔费 1，格挡字段 6〕 · 49 金币、`ShopBuyCard { idx: 3 }` · 战栗〔费 1〕 · 48 金币、`ShopBuyCard { idx: 4 }` · 杂耍〔费 1〕 · 78 金币、`ShopBuyCard { idx: 5 }` · 生产制造〔费 0〕 · 83 金币、`ShopBuyPotion { idx: 0 }` · 无色药水 · 48 金币、`ShopBuyPotion { idx: 1 }` · 攻击药水 · 50 金币、`ShopBuyPotion { idx: 2 }` · 痊愈药水 · 73 金币、`ShopRemoveCard { deck_idx: 0 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 1 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 2 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 3 }` · 打击〔费 1，伤害字段 6〕、`ShopRemoveCard { deck_idx: 4 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 5 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 6 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 7 }` · 防御〔费 1，格挡字段 5〕、`ShopRemoveCard { deck_idx: 8 }` · 痛击〔费 2，伤害字段 8〕、`ShopRemoveCard { deck_idx: 10 }` · 唤起〔费 1〕、`ShopRemoveCard { deck_idx: 11 }` · 眼部攻击〔费 0，伤害字段 3〕、`ShopRemoveCard { deck_idx: 12 }` · 拆卸〔费 1，伤害字段 8〕、`ShopRemoveCard { deck_idx: 13 }` · 上勾拳〔费 2，伤害字段 13〕、`ShopRemoveCard { deck_idx: 14 }` · 跃跃欲试+〔费 3，附魔 Imbued=1，格挡字段 20〕、`ShopRemoveCard { deck_idx: 15 }` · 完美打击〔费 2，伤害字段 6〕、`ShopRemoveCard { deck_idx: 16 }` · 欺凌〔费 0，伤害字段 4〕、`ShopRemoveCard { deck_idx: 17 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 18 }` · 熔融之拳〔费 1，附魔 Vigorous=8，伤害字段 10〕、`ShopRemoveCard { deck_idx: 19 }` · 啄击〔费 1，伤害字段 2〕、`ShopRemoveCard { deck_idx: 20 }` · 与我一战！〔费 2，伤害字段 5〕、`ShopRemoveCard { deck_idx: 21 }` · 恶魔形态〔费 3〕、`ShopRemoveCard { deck_idx: 22 }` · 闪电霹雳〔费 1，伤害字段 4〕、`ShopRemoveCard { deck_idx: 23 }` · 耸肩无视+〔费 1，格挡字段 11〕、`ShopRemoveCard { deck_idx: 24 }` · 御血术〔费 1，伤害字段 15〕、`ShopRemoveCard { deck_idx: 25 }` · 熔融之拳〔费 1，伤害字段 10〕、`ShopRemoveCard { deck_idx: 26 }` · 双重打击〔费 1，伤害字段 5〕、`ShopRemoveCard { deck_idx: 27 }` · 剑柄打击〔费 1，伤害字段 9〕、`LeaveShop`
- **实际** · `ShopBuyCard { idx: 1 }` · 踩踏〔费 3，伤害字段 12〕 · 71 金币
- **结算** · 金币 103 → 32 · 牌组 + 踩踏〔费 3，伤害字段 12〕 ×1

<a id="s376"></a>
### 步 376 · 第 2 幕 F28 · 商店

HP 54/85，金币 32，药水 无，29 张牌 / 2 张已升级，8 件遗物。

| 槽位 | 商品 | 价格 | 当前合法 | 备注 |
| --- | --- | --- | --- | --- |
| cards/0 | 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕 | 999999 | 当前不可买 | 特价 |
| cards/1 | 踩踏（`Stomp`）〔费 3，伤害字段 12〕 | 999999 | 当前不可买 |  |
| cards/2 | 挑衅（`Taunt`）〔费 1，格挡字段 6〕 | 49 | 当前不可买 |  |
| cards/3 | 战栗（`Tremble`）〔费 1〕 | 48 | 当前不可买 |  |
| cards/4 | 杂耍（`JugglingCard`）〔费 1〕 | 78 | 当前不可买 |  |
| cards/5 | 生产制造（`Production`）〔费 0〕 | 83 | 当前不可买 |  |
| cards/6 | 熵（`Entropy`）〔费 1〕 | 173 | 当前不可买 |  |
| relics/0 | 骇人头盔（`IntimidatingHelmet`） | 249 | 当前不可买 |  |
| relics/1 | 药水腰带（`PotionBelt`） | 160 | 当前不可买 |  |
| relics/2 | 星系仪（`Orrery`） | 195 | 当前不可买 |  |
| potions/0 | 无色药水（`ColorlessPotion`） | 48 | 当前不可买 |  |
| potions/1 | 攻击药水（`AttackPotion`） | 50 | 当前不可买 |  |
| potions/2 | 痊愈药水（`CureAll`） | 73 | 当前不可买 |  |
| 删牌 | 当前可删对象 0 | 100 | 当前不可用 |  |

- **可选** · `LeaveShop`
- **实际** · `LeaveShop`
- **结算** · 公开库存相同

## 公开路线分叉

坐标沿用当时的公开地图。可达数是从所示下一节点沿可见有向边能到的不同节点数，包含下一节点。未知房型保留为未知。REP-5 logits 来自同策略重放。

| 原生步 | 幕 | 层 | 当前节点 | 公开合法下一节点及下游可达房型数 | 访问节点 |
| --- | --- | --- | --- | --- | --- |
| 5 | 1 | 0 | 幕入口 | (0, 1) 普通战斗（精英 4、营火 4、商店 1、未知 4） · logit -0.1396 / (2, 1) 普通战斗（精英 4、营火 4、商店 1、未知 7） · logit 0.1652 / (4, 1) 普通战斗（精英 6、营火 6、商店 3、未知 5） · logit 3.2175 / (5, 1) 普通战斗（精英 8、营火 9、商店 2、未知 8） · logit 0.4314 | (4, 1) |
| 25 | 1 | 1 | [4, 1] | (4, 2) 商店（精英 6、营火 6、商店 3、未知 5） · logit 6.3037 | (4, 2) |
| 29 | 1 | 2 | [4, 2] | (3, 3) 未知（精英 6、营火 6、商店 2、未知 5） · logit 0.8876 | (3, 3) |
| 49 | 1 | 3 | [3, 3] | (2, 4) 普通战斗（精英 6、营火 6、商店 2、未知 4） · logit -0.4403 | (2, 4) |
| 71 | 1 | 4 | [2, 4] | (2, 5) 普通战斗（精英 6、营火 6、商店 2、未知 4） · logit -3.1540 | (2, 5) |
| 92 | 1 | 5 | [2, 5] | (2, 6) 普通战斗（精英 6、营火 6、商店 2、未知 4） · logit 0.1351 | (2, 6) |
| 115 | 1 | 6 | [2, 6] | (2, 7) 营火（精英 4、营火 3、商店 1、未知 3） · logit 1.2298 / (3, 7) 精英（精英 2、营火 3、商店 1、未知 1） · logit -5.3144 | (2, 7) |
| 117 | 1 | 7 | [2, 7] | (1, 8) 普通战斗（精英 3、营火 2、商店 0、未知 3） · logit 3.5896 / (2, 8) 精英（精英 4、营火 2、商店 1、未知 3） · logit -5.6606 | (1, 8) |
| 138 | 1 | 8 | [1, 8] | (0, 9) 宝箱（精英 3、营火 2、商店 0、未知 3） · logit 2.9445 | (0, 9) |
| 140 | 1 | 9 | [0, 9] | (0, 10) 普通战斗（精英 1、营火 1、商店 0、未知 2） · logit -1.5013 / (1, 10) 营火（精英 3、营火 2、商店 0、未知 3） · logit 5.9122 | (1, 10) |
| 142 | 1 | 10 | [1, 10] | (0, 11) 精英（精英 1、营火 1、商店 0、未知 2） · logit -6.0578 / (2, 11) 普通战斗（精英 2、营火 1、商店 0、未知 1） · logit -3.7478 | (2, 11) |
| 162 | 1 | 11 | [2, 11] | (1, 12) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -5.2210 / (2, 12) 普通战斗（精英 1、营火 1、商店 0、未知 1） · logit -0.6237 | (2, 12) |
| 179 | 1 | 12 | [2, 12] | (2, 13) 未知（精英 1、营火 1、商店 0、未知 1） · logit -2.1432 | (2, 13) |
| 182 | 1 | 13 | [2, 13] | (2, 14) 精英（精英 1、营火 1、商店 0、未知 0） · logit -4.1496 | (2, 14) |
| 208 | 1 | 14 | [2, 14] | (1, 15) 营火（精英 0、营火 1、商店 0、未知 0） · logit 5.9842 | (1, 15) |
| 210 | 1 | 15 | [1, 15] | (3, 16) Boss（精英 0、营火 0、商店 0、未知 0） · logit -0.1499 | (3, 16) |
| 251 | 2 | 16 | 幕入口 | (0, 1) 普通战斗（精英 3、营火 6、商店 0、未知 5） · logit 0.4477 / (5, 1) 普通战斗（精英 8、营火 9、商店 3、未知 9） · logit 0.8502 | (5, 1) |
| 272 | 2 | 17 | [5, 1] | (5, 2) 未知（精英 8、营火 9、商店 3、未知 9） · logit 2.8684 / (6, 2) 普通战斗（精英 5、营火 5、商店 2、未知 4） · logit 1.0664 | (5, 2) |
| 274 | 2 | 18 | [5, 2] | (4, 3) 普通战斗（精英 8、营火 9、商店 3、未知 6） · logit 0.9895 / (6, 3) 未知（精英 5、营火 5、商店 2、未知 4） · logit 5.7244 | (6, 3) |
| 277 | 2 | 19 | [6, 3] | (5, 4) 未知（精英 5、营火 5、商店 2、未知 2） · logit 5.1093 / (6, 4) 普通战斗（精英 5、营火 5、商店 2、未知 2） · logit 0.9422 | (5, 4) |
| 296 | 2 | 20 | [5, 4] | (5, 5) 商店（精英 5、营火 5、商店 2、未知 1） · logit 5.4294 | (5, 5) |
| 300 | 2 | 21 | [5, 5] | (4, 6) 精英（精英 2、营火 1、商店 0、未知 0） · logit -3.3925 / (5, 6) 营火（精英 3、营火 4、商店 1、未知 0） · logit 2.6892 / (6, 6) 未知（精英 3、营火 3、商店 1、未知 1） · logit -0.8535 | (5, 6) |
| 303 | 2 | 22 | [5, 6] | (5, 7) 精英（精英 3、营火 3、商店 1、未知 0） · logit -5.9348 | (5, 7) |
| 331 | 2 | 23 | [5, 7] | (6, 8) 宝箱（精英 2、营火 3、商店 1、未知 0） · logit 7.0724 | (6, 8) |
| 333 | 2 | 24 | [6, 8] | (6, 9) 营火（精英 2、营火 3、商店 1、未知 0） · logit 1.9738 | (6, 9) |
| 335 | 2 | 25 | [6, 9] | (6, 10) 普通战斗（精英 2、营火 2、商店 1、未知 0） · logit -1.7018 | (6, 10) |
| 356 | 2 | 26 | [6, 10] | (6, 11) 普通战斗（精英 2、营火 2、商店 1、未知 0） · logit 1.1503 | (6, 11) |
| 373 | 2 | 27 | [6, 11] | (5, 12) 商店（精英 1、营火 1、商店 1、未知 0） · logit -0.9431 / (6, 12) 普通战斗（精英 1、营火 1、商店 0、未知 0） · logit -3.3857 | (5, 12) |
| 377 | 2 | 28 | [5, 12] | (4, 13) 精英（精英 1、营火 1、商店 0、未知 0） · logit -3.0773 | (4, 13) |
