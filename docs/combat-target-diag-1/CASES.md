# 开发案例与复演指引

下表和各例都只描述开发集。差值按左侧减右侧计算。相同场景可能符合多个类别。样例取各类别按锁定清单出现的首例，独立验收没有参与选例。

完整本回合及下回合的动作、实例、承诺、原生伤害和证明指针保存在 `examples.gz`。`case-index.gz` 连接外置 `catalog.gz` 的全部候选和实战。每条路径执行到承诺边界后都恢复 P。箭头后为敌人实例号，方括号表示实际揭晓。

|类别|原始带符合的对照数|
|---|---:|
|集火减少战损|123|
|主动分火有益|60|
|本轮未找到击杀且下轮结果不同|27|
|C 近分而下轮不同|25|
|C 排序与续战相反|81|
|普通攻击离开后返回|67|
|临时偏离后返回有益|2|
|合理延迟|21|
|等待反而受损|182|
|立即击杀减少当轮战损|188|
|千足虫可击倒窗口|34|
|压血后同步清场|7|
|千足虫延后受益|6|
|千足虫立即受益|22|
|女王与火炬头|7|
|帝皇蟹转向|58|
|异蛙失败例|3|
|三骑士初选|9|

## 信息揭晓后重新选目标

SLUMBERING_BEETLE_NORMAL，世界 2088691214，入口 14.10。在第 4 步发生 unknown_draw，原目标仍可选。下一个普通攻击重新选择，计入新段。

Thunderclap → PommelStrike→3〔揭晓〕 → ViciousCard → Unrelenting→2 → Stomp〔揭晓〕 → CrimsonMantle → EndTurn〔揭晓〕

## 等待反而受损

RUBY_RAIDERS_NORMAL，世界 1132646675，actual #0，入口 0.4，玩家回合 1 的第 0 步。首次计划差异在第 0 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -6.207。

- **wait** 终局 40 HP，当轮实际损血 8，整战耗药 2。
  - 第 1 回合 StrikeIronclad→3＊ → Bash→3＊ → EndTurn＊
  - 第 2 回合 SneckoOil〔揭晓〕 → StrikeIronclad→3 → EnergyPotion → InfernalBlade〔揭晓〕 → TearAsunder→4 → Thunderclap → Anger→4 → DefendIronclad → StrikeIronclad→2 → EndTurn
- **kill** 终局 46 HP，当轮实际损血 8，整战耗药 2。
  - 第 1 回合 StrikeIronclad→4＊ → Bash→4＊ → EndTurn＊
  - 第 2 回合 SneckoOil〔揭晓〕 → EnergyPotion → Thunderclap → InfernalBlade〔揭晓〕 → DefendIronclad → Spite→2 → Anger→2 → StrikeIronclad→2 → TearAsunder→3 → EndTurn

## 立即击杀减少当轮战损

DECIMILLIPEDE_ELITE，世界 1403223785，actual #1，入口 8.12，玩家回合 3 的第 7 步。首次计划差异在第 7 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -4.639。

- **wait** 终局 0 HP，当轮实际损血 14，整战耗药 1。
  - 第 3 回合 DingyDagger→3＊ → DefendIronclad＊ → Uppercut→4＊ → EndTurn＊
  - 第 4 回合 PommelStrike→3〔揭晓〕 → Taunt→2 → UltimateStrike→2 → EndTurn
- **kill** 终局 28 HP，当轮实际损血 7，整战耗药 1。
  - 第 3 回合 DingyDagger→2＊ → DefendIronclad＊ → Uppercut→3＊ → EndTurn＊
  - 第 4 回合 PommelStrike→2〔揭晓〕 → UltimateStrike→2 → Taunt→4 → EndTurn〔揭晓〕

## 千足虫可击倒窗口

DECIMILLIPEDE_ELITE，世界 1403223785，actual #1，入口 8.12，玩家回合 3 的第 7 步。首次计划差异在第 7 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -4.639。

- **wait** 终局 0 HP，当轮实际损血 14，整战耗药 1。
  - 第 3 回合 DingyDagger→3＊ → DefendIronclad＊ → Uppercut→4＊ → EndTurn＊
  - 第 4 回合 PommelStrike→3〔揭晓〕 → Taunt→2 → UltimateStrike→2 → EndTurn
- **kill** 终局 28 HP，当轮实际损血 7，整战耗药 1。
  - 第 3 回合 DingyDagger→2＊ → DefendIronclad＊ → Uppercut→3＊ → EndTurn＊
  - 第 4 回合 PommelStrike→2〔揭晓〕 → UltimateStrike→2 → Taunt→4 → EndTurn〔揭晓〕

## 千足虫立即受益

DECIMILLIPEDE_ELITE，世界 1403223785，actual #1，入口 8.12，玩家回合 3 的第 7 步。首次计划差异在第 7 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -4.639。

- **wait** 终局 0 HP，当轮实际损血 14，整战耗药 1。
  - 第 3 回合 DingyDagger→3＊ → DefendIronclad＊ → Uppercut→4＊ → EndTurn＊
  - 第 4 回合 PommelStrike→3〔揭晓〕 → Taunt→2 → UltimateStrike→2 → EndTurn
- **kill** 终局 28 HP，当轮实际损血 7，整战耗药 1。
  - 第 3 回合 DingyDagger→2＊ → DefendIronclad＊ → Uppercut→3＊ → EndTurn＊
  - 第 4 回合 PommelStrike→2〔揭晓〕 → UltimateStrike→2 → Taunt→4 → EndTurn〔揭晓〕

## C 近分而下轮不同

KAISER_CRAB_BOSS，世界 1132646675，actual #2，入口 0.10，玩家回合 2 的第 6 步。首次计划差异在第 6 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -0.023。

- **pureS** 终局 0 HP，当轮实际损血 27，整战耗药 0。
  - 第 2 回合 Anger→3＊ → TwinStrike→2＊ → StrikeIronclad→2＊ → DefendIronclad＊ → EndTurn＊
  - 第 3 回合 Bash→2 → Spite→3 → Thunderclap → EndTurn
- **pureF** 终局 0 HP，当轮实际损血 27，整战耗药 0。
  - 第 2 回合 Anger→2＊ → TwinStrike→2＊ → StrikeIronclad→2＊ → DefendIronclad＊ → EndTurn＊
  - 第 3 回合 Thunderclap → Uppercut→2 → Spite→3 → EndTurn

## 帝皇蟹转向

KAISER_CRAB_BOSS，世界 1132646675，actual #2，入口 0.10，玩家回合 2 的第 6 步。首次计划差异在第 6 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -0.205。

- **other** 终局 0 HP，当轮实际损血 34，整战耗药 0。
  - 第 2 回合 Anger→2＊ → EndTurn＊
  - 第 3 回合 Thunderclap → Spite→2 → Uppercut→2 → EndTurn
- **focus** 终局 0 HP，当轮实际损血 26，整战耗药 0。
  - 第 2 回合 Anger→3＊ → EndTurn＊
  - 第 3 回合 Bash→2 → Spite→3 → Thunderclap → EndTurn

## 合理延迟

DECIMILLIPEDE_ELITE，世界 482732322，actual #3，入口 86.13，玩家回合 1 的第 3 步。首次计划差异在第 3 步。同出牌实例与次序，仅改指向。 可比 C 分差为 6.579。

- **wait** 终局 41 HP，当轮实际损血 16，整战耗药 0。
  - 第 1 回合 GiantRock→3＊ → DefendIronclad＊ → EndTurn＊
  - 第 2 回合 IronWave→3 → StrikeIronclad→4 → StrikeIronclad→2 → Stomp〔揭晓〕 → EndTurn
- **kill** 终局 40 HP，当轮实际损血 16，整战耗药 0。
  - 第 1 回合 GiantRock→4＊ → DefendIronclad＊ → EndTurn＊
  - 第 2 回合 IronWave→3 → StrikeIronclad→3 → StrikeIronclad→3 → Stomp〔揭晓〕 → EndTurn〔揭晓〕

## 千足虫延后受益

DECIMILLIPEDE_ELITE，世界 482732322，actual #3，入口 86.13，玩家回合 1 的第 3 步。首次计划差异在第 3 步。同出牌实例与次序，仅改指向。 可比 C 分差为 6.579。

- **wait** 终局 41 HP，当轮实际损血 16，整战耗药 0。
  - 第 1 回合 GiantRock→3＊ → DefendIronclad＊ → EndTurn＊
  - 第 2 回合 IronWave→3 → StrikeIronclad→4 → StrikeIronclad→2 → Stomp〔揭晓〕 → EndTurn
- **kill** 终局 40 HP，当轮实际损血 16，整战耗药 0。
  - 第 1 回合 GiantRock→4＊ → DefendIronclad＊ → EndTurn＊
  - 第 2 回合 IronWave→3 → StrikeIronclad→3 → StrikeIronclad→3 → Stomp〔揭晓〕 → EndTurn〔揭晓〕

## 集火减少战损

DECIMILLIPEDE_ELITE，世界 2085335812，actual #4，入口 22.10，玩家回合 4 的第 17 步。首次计划差异在第 17 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -15.577。

- **split** 终局 10 HP，当轮实际损血 17，整战耗药 0。
  - 第 4 回合 StrikeIronclad→4＊ → EndTurn＊
  - 第 5 回合 SwordBoomerang〔揭晓〕 → StrikeIronclad→4
- **focus** 终局 26 HP，当轮实际损血 1，整战耗药 0。
  - 第 4 回合 StrikeIronclad→3＊ → EndTurn＊
  - 第 5 回合 FightMe→4 → SwordBoomerang

## 压血后同步清场

DECIMILLIPEDE_ELITE，世界 2085335812，actual #4，入口 22.10，玩家回合 4 的第 17 步。首次计划差异在第 17 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -15.577。

- **wait** 终局 10 HP，当轮实际损血 17，整战耗药 0。
  - 第 4 回合 StrikeIronclad→4＊ → EndTurn＊
  - 第 5 回合 SwordBoomerang〔揭晓〕 → StrikeIronclad→4
- **kill** 终局 26 HP，当轮实际损血 1，整战耗药 0。
  - 第 4 回合 StrikeIronclad→3＊ → EndTurn＊
  - 第 5 回合 FightMe→4 → SwordBoomerang

## C 排序与续战相反

DECIMILLIPEDE_ELITE，世界 1000871860，actual #5，入口 116.10，玩家回合 4 的第 14 步。首次计划差异在第 14 步。属于联合决策。 可比 C 分差为 -13.384。

- **other** 终局 24 HP，当轮实际损血 20，整战耗药 0。
  - 第 4 回合 Anger→2＊ → MoltenFist→4＊ → MoltenFist→2＊ → DefendIronclad＊ → EndTurn＊
  - 第 5 回合 Anger→2 → Anger→2 → StrikeIronclad→2 → DefendIronclad → StrikeIronclad→3 → EndTurn〔揭晓〕
- **focus** 终局 22 HP，当轮实际损血 9，整战耗药 0。
  - 第 4 回合 DefendIronclad＊ → MoltenFist→4＊ → Anger→3＊ → MoltenFist→3＊ → EndTurn＊
  - 第 5 回合 Anger→2 → Anger→2 → StrikeIronclad→2 → DefendIronclad → StrikeIronclad→2 → EndTurn〔揭晓〕

## 普通攻击离开后返回

DECIMILLIPEDE_ELITE，世界 1313638471，actual #7，入口 53.11，玩家回合 2 的第 5 步。首次计划差异在第 6 步。属于联合决策。 可比 C 分差为 -0.000。

- **back** 终局 61 HP，当轮实际损血 1，整战耗药 0。
  - 第 2 回合 SetupStrikeCard→4＊ → StrikeIronclad→3＊ → Unrelenting→4＊ → StrikeIronclad→3＊ → DefendIronclad＊ → EndTurn＊
  - 第 3 回合 Inflame → Thunderclap → StrikeIronclad→3 → EndTurn〔揭晓〕
- **one** 终局 61 HP，当轮实际损血 1，整战耗药 0。
  - 第 2 回合 SetupStrikeCard→4＊ → Unrelenting→4＊ → StrikeIronclad→3＊ → StrikeIronclad→3＊ → DefendIronclad＊ → EndTurn＊
  - 第 3 回合 Inflame → Thunderclap → StrikeIronclad→3 → EndTurn〔揭晓〕

## 主动分火有益

DECIMILLIPEDE_ELITE，世界 269254794，actual #11，入口 154.13，玩家回合 1 的第 0 步。首次计划差异在第 3 步。同出牌实例与次序，仅改指向。 可比 C 分差为 7.320。

- **pureS** 终局 59 HP，当轮实际损血 28，整战耗药 1。
  - 第 1 回合 TwinStrike→2＊ → FlexPotion＊ → Thunderclap＊ → StrikeIronclad→3＊ → EndTurn＊
  - 第 2 回合 StrikeIronclad→3 → SetupStrikeCard→3 → Rampage→2 → DefendIronclad → DefendIronclad → EndTurn
- **pureF** 终局 58 HP，当轮实际损血 16，整战耗药 1。
  - 第 1 回合 TwinStrike→2＊ → FlexPotion＊ → Thunderclap＊ → StrikeIronclad→2＊ → EndTurn＊
  - 第 2 回合 SetupStrikeCard→3 → DefendIronclad → DefendIronclad → Rampage→3 → StrikeIronclad→3 → EndTurn〔揭晓〕

## 本轮未找到击杀且下轮结果不同

KAISER_CRAB_BOSS，世界 493018677，actual #55，入口 118.13，玩家回合 4 的第 21 步。首次计划差异在第 21 步。同出牌实例与次序，仅改指向。 可比 C 分差为 2.064。

- **split** 终局 36 HP，当轮实际损血 17，整战耗药 1。
  - 第 4 回合 SetupStrikeCard→2＊ → StrikeIronclad→3＊ → StrikeIronclad→3＊ → DefendIronclad＊ → EndTurn＊
  - 第 5 回合 TwinStrike→2 → Bash→2 → Anger→2 → StrikeIronclad→2 → StrikeIronclad→2 → EndTurn
- **focus** 终局 33 HP，当轮实际损血 17，整战耗药 1。
  - 第 4 回合 SetupStrikeCard→3＊ → StrikeIronclad→3＊ → StrikeIronclad→3＊ → DefendIronclad＊ → EndTurn＊
  - 第 5 回合 TwinStrike→2 → Bash→2 → Anger→2 → StrikeIronclad→2 → StrikeIronclad→2 → EndTurn

## 异蛙失败例

PHROG_PARASITE_ELITE，世界 144852591，actual #123，入口 23.3，玩家回合 5 的第 15 步。首次计划差异在第 15 步。同出牌实例与次序，仅改指向。 可比 C 分差为 -0.911。

- **split** 终局 0 HP，当轮实际损血 16，整战耗药 0。
  - 第 5 回合 StrikeIronclad→4＊ → StrikeIronclad→6＊ → DefendIronclad＊ → EndTurn＊
  - 第 6 回合 StrikeIronclad→4 → StrikeIronclad→4 → StrikeIronclad→6 → EndTurn
- **focus** 终局 8 HP，当轮实际损血 16，整战耗药 0。
  - 第 5 回合 StrikeIronclad→3＊ → StrikeIronclad→3＊ → DefendIronclad＊ → EndTurn＊
  - 第 6 回合 StrikeIronclad→3 → StrikeIronclad→3 → StrikeIronclad→4 → EndTurn

## 临时偏离后返回有益

PHANTASMAL_GARDENERS_ELITE，世界 896044749，actual #164，入口 57.4，玩家回合 4 的第 14 步。首次计划差异在第 14 步。属于联合决策。 可比 C 分差为 -1.841。

- **back** 终局 20 HP，当轮实际损血 8，整战耗药 1。
  - 第 4 回合 StrikeIronclad→2＊ → StrikeIronclad→3＊ → StrikeIronclad→2＊ → EndTurn＊
  - 第 5 回合 Thunderclap → PommelStrike→3〔揭晓〕 → StrikeIronclad→3 → EndTurn
- **one** 终局 14 HP，当轮实际损血 8，整战耗药 1。
  - 第 4 回合 StrikeIronclad→4＊ → StrikeIronclad→2＊ → StrikeIronclad→3＊ → EndTurn＊
  - 第 5 回合 Uppercut→3 → DefendIronclad → EndTurn

## 三骑士初选

KNIGHTS_ELITE，世界 1729382901，third #0，入口 0.18，玩家回合 3 的第 14 步。首次计划差异在第 14 步。属于联合决策。 可比 C 分差为 -0.015。

- **other** 终局 77 HP，当轮实际损血 0，整战耗药 2。
  - 第 3 回合 Headbutt→3＊ → CombatResolveChoice { option: Some(1) }＊ → PommelStrike→4＊ → Rampage→3＊ → EndTurn＊
  - 第 4 回合 TwinStrike→4 → IronWave→4 → SetupStrikeCard→4 → StrikeIronclad→4 → EndTurn
- **focus** 终局 77 HP，当轮实际损血 0，整战耗药 2。
  - 第 3 回合 Headbutt→4＊ → CombatResolveChoice { option: Some(4) }＊ → PommelStrike→3＊ → Rampage→3＊ → StrikeIronclad→4＊ → EndTurn＊
  - 第 4 回合 TwinStrike→4 → Thunderclap → SetupStrikeCard→4 → EndTurn

## 女王与火炬头

QUEEN_BOSS，世界 1729382901，third #3，入口 4.20，玩家回合 2 的第 11 步。首次计划差异在第 14 步。同出牌实例与次序，仅改指向。 可比 C 分差为 0.143。

- **wait** 终局 0 HP，当轮实际损血 0，整战耗药 2。
  - 第 2 回合 StrikeIronclad→2＊ → OneTwoPunchCard＊ → SetupStrikeCard→2＊ → StrikeIronclad→3＊ → TwinStrike→3＊ → Anger→3＊ → EndTurn＊
  - 第 3 回合 Bash→2 → IronWave→2 → StrikeIronclad→2 → DefendIronclad → EndTurn
- **kill** 终局 0 HP，当轮实际损血 0，整战耗药 2。
  - 第 2 回合 StrikeIronclad→2＊ → OneTwoPunchCard＊ → SetupStrikeCard→2＊ → StrikeIronclad→2＊ → TwinStrike→2＊ → Anger→2＊ → EndTurn＊
  - 第 3 回合 Bash→3 → IronWave→3 → StrikeIronclad→3 → DefendIronclad → EndTurn

＊ 标记本次强制承诺。未标记动作由共同续策按各自当时的公开信息决定。各例只显示从分歧点开始的动作，之前完全相同的行动可由根指针恢复。
