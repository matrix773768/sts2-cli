# REP-10A.1　U4096 首胜逐层复盘

这是训练供体世界 `4015134112` 的一次自然 A10 NoSL 开局。冻结 U4096 与 REP-5 用预定 Actor 随机种子 4015134112、温度 1.5 完成 623 个合法动作。原生指纹 `518f672ec4cd394d`，四个 Boss 全部击破，终局 Victory，剩余 22 HP。

按原生动作顺序阅读。地图坐标为（列，幕内行），楼层为全局层数。手牌括号内是当时费用，牌名后的 +1 表示升级。每回合列出首次玩家决策前的敌方意图与手牌，动作后列出实际 HP 写入和公开状态变化。敌方扣血按剩余 HP 封顶；玩家治疗与累计损血分列。回合中每次决策完整手牌、能量与意图可在该战斗的 JSON 中核对。

第 4 层花 85 金购入究极打击（UltimateStrike）。第 7 层异蛙寄生虫战从 81 HP 降至 18，第 10 层精英战从 50 降至 17。第 8、11 层的休息接在这两战之后。到第 15 层，休息先将 HP 从 55 提至 90，下一次地图移动及 Boss 入场结算后达到 107/107。

第二幕第 28 层精英战从 98 HP 降到 31，第 29 层商店删除一张防御。第三幕第 45 层拆卸（Dismantle）结束试验体战，第 46 层由究极打击击破永世沙漏。战斗入口记录同时保留局外携带和实战药水栏，后者包含战斗生成的药水形状的石头（PotionShapedRock）。

[逐层资源账本](../experiments/m1-rep-10a1/floors.json) · [三幕地图与连边](../experiments/m1-rep-10a1/maps.json) · [四个 Boss 入口与幕末构筑](../experiments/m1-rep-10a1/builds.json) · [逐卡原生属性与附魔](../experiments/m1-rep-10a1/build-card-details.json) · [全部局外菜单与选择](../experiments/m1-rep-10a1/outside-actions.json)

## 第 1 幕

### 第 0 层 · 幕入口

所在坐标 起点。本层处理前后 HP 64/80 → 64/80，金币 99 → 99。

**局外行动**

- `1` Neow → positive_1 / Gain a positive relic.。选项 positive_1 / positive_2 / cursed；遗物+石炉加湿器（StoneHumidifier）。
- `2` 走向 (2,1) Monster。可达 (2,1) Monster / (4,1) Monster / (6,1) Monster。

### 第 1 层

所在坐标 [2, 1]。本层处理前后 HP 64/80 → 43/80，金币 99 → 112。

**一群史莱姆（SLIMES_WEAK）**（Weak），入场 64 HP，结算 43 HP。累计扣血 27，治疗 6，消耗药水 0 瓶，共 6 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/01.json)

**回合 1**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、痛击（Bash）（2）。
敌方：树枝史莱姆（小）（TwigSlimeS） 12/12 HP，Attack 5×1；树枝史莱姆（中）（TwigSlimeM） 28/28 HP，StatusCard；树叶史莱姆（小）（LeafSlimeS） 15/15 HP，Attack 4×1。

- `3` 痛击（Bash） → 树枝史莱姆（中）（TwigSlimeM）[1]。TwigSlimeM −8 HP，能量 3→1，树枝史莱姆（中）（TwigSlimeM）[1] Vulnerable 0→2。
- `4` 打击（StrikeIronclad） → 树枝史莱姆（小）（TwigSlimeS）[0]。TwigSlimeS −6 HP，能量 1→0。
- `5` 结束回合。玩家 −9 HP，能量 0→3，树枝史莱姆（中）（TwigSlimeM）[1] Vulnerable 2→1。

**回合 2**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）。
敌方：树枝史莱姆（小）（TwigSlimeS） 6/12 HP，Attack 5×1；树枝史莱姆（中）（TwigSlimeM） 20/28 HP，Attack 12×1；树叶史莱姆（小）（LeafSlimeS） 15/15 HP，StatusCard。

- `6` 打击（StrikeIronclad） → 树枝史莱姆（小）（TwigSlimeS）[0]。TwigSlimeS −6 HP，能量 3→2。
- `7` 打击（StrikeIronclad） → 树叶史莱姆（小）（LeafSlimeS）[2]。LeafSlimeS −6 HP，能量 2→1。
- `8` 防御（DefendIronclad）。格挡 0→5，能量 1→0。
- `9` 结束回合。玩家 −7 HP，格挡 5→0，能量 0→3，树枝史莱姆（中）（TwigSlimeM）[1] Vulnerable 1→0。

**回合 3**　能量 3，格挡 0。手牌：进阶之灾（AscendersBane）（0）、黏液（Slimed）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）。
敌方：树枝史莱姆（中）（TwigSlimeM） 20/28 HP，Attack 12×1；树叶史莱姆（小）（LeafSlimeS） 9/15 HP，Attack 4×1。

- `10` 防御（DefendIronclad）。格挡 0→5，能量 3→2。
- `11` 黏液（Slimed）。能量 2→1，入手 防御（DefendIronclad）。
- `12` 打击（StrikeIronclad） → 树枝史莱姆（中）（TwigSlimeM）[1]。TwigSlimeM −6 HP，能量 1→0。
- `13` 结束回合。玩家 −11 HP，格挡 5→0，能量 0→3。

**回合 4**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、痛击（Bash）（2）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）。
敌方：树枝史莱姆（中）（TwigSlimeM） 14/28 HP，StatusCard；树叶史莱姆（小）（LeafSlimeS） 9/15 HP，StatusCard。

- `14` 痛击（Bash） → 树枝史莱姆（中）（TwigSlimeM）[1]。TwigSlimeM −8 HP，能量 3→1，树枝史莱姆（中）（TwigSlimeM）[1] Vulnerable 0→2。
- `15` 打击（StrikeIronclad） → 树枝史莱姆（中）（TwigSlimeM）[1]。TwigSlimeM −6 HP，能量 1→0。
- `16` 结束回合。能量 0→3，树枝史莱姆（中）（TwigSlimeM）[1] Vulnerable 2→1。

**回合 5**　能量 3，格挡 0。手牌：黏液（Slimed）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）。
敌方：树叶史莱姆（小）（LeafSlimeS） 9/15 HP，Attack 4×1。

- `17` 黏液（Slimed）。能量 3→2，入手 打击（StrikeIronclad）。
- `18` 打击（StrikeIronclad） → 树叶史莱姆（小）（LeafSlimeS）[2]。LeafSlimeS −6 HP，能量 2→1。
- `19` 防御（DefendIronclad）。格挡 0→5，能量 1→0。
- `20` 结束回合。格挡 5→0，能量 0→3，树枝史莱姆（中）（TwigSlimeM）[1] Vulnerable 1→0。

**回合 6**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、黏液（Slimed）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、痛击（Bash）（2）。
敌方：树叶史莱姆（小）（LeafSlimeS） 3/15 HP，StatusCard。

- `21` 黏液（Slimed）。能量 3→2，入手 防御（DefendIronclad）。
- `22` 防御（DefendIronclad）。格挡 0→5，能量 2→1。
- `23` 打击（StrikeIronclad） → 树叶史莱姆（小）（LeafSlimeS）[2]。LeafSlimeS −3 HP，治疗 +6，转入 Rewards，HP 43。

**局外行动**

- `24` 领取 CardPick。
- `25` 选择 挑衅（Taunt）。候选 挑衅（Taunt）、暴走（Rampage）、耸肩无视（ShrugItOff） / 跳过；牌组+挑衅（Taunt）。
- `26` 领取 Gold/13。金币 99→112。
- `27` 走向 (1,2) Unknown。可达 (1,2) Unknown / (2,2) Shop。

### 第 2 层

所在坐标 [1, 2]。本层处理前后 HP 43/80 → 43/80，金币 112 → 112。

**局外行动**

- `28` AromaOfChaos → maintain_control / Upgrade 1 card。选项 let_go / maintain_control。
- `29` 升级 打击（StrikeIronclad）。牌组+打击（StrikeIronclad）+1；牌组−打击（StrikeIronclad）。
- `30` 走向 (0,3) Unknown。可达 (0,3) Unknown / (2,3) Monster。

### 第 3 层

所在坐标 [0, 3]。本层处理前后 HP 43/80 → 43/80，金币 112 → 112。

**局外行动**

- `31` WoodCarvings → bird / Transform a Basic card into Peck.。选项 bird / snake / torus。
- `32` 转化 打击（StrikeIronclad）。牌组+啄击（Peck）；牌组−打击（StrikeIronclad）。
- `33` 走向 (0,4) Shop。可达 (0,4) Shop。

### 第 4 层

所在坐标 [0, 4]。本层处理前后 HP 43/80 → 43/80，金币 112 → 27。

**局外行动**

- `34` 购买 究极打击（UltimateStrike）（85 金）。金币 112→27；牌组+究极打击（UltimateStrike）。
- `35` 离开商店。
- `36` 走向 (0,5) Unknown。可达 (0,5) Unknown。

### 第 5 层

所在坐标 [0, 5]。本层处理前后 HP 43/80 → 50/87，金币 27 → 27。

**局外行动**

- `37` ByrdonisNest → eat / +7 Max HP。选项 eat / take；HP 43/80→50/87。
- `38` 走向 (0,6) RestSite。可达 (0,6) RestSite。

### 第 6 层

所在坐标 [0, 6]。本层处理前后 HP 50/87 → 81/92，金币 27 → 27。

**局外行动**

- `39` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 50/87→81/92。
- `40` 走向 (0,7) Elite。可达 (0,7) Elite。

### 第 7 层

所在坐标 [0, 7]。本层处理前后 HP 81/92 → 18/92，金币 27 → 58。

**异蛙寄生虫（PHROG_PARASITE_ELITE）**（Elite），入场 81 HP，结算 18 HP。累计扣血 69，治疗 6，消耗药水 0 瓶，共 10 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/07.json)

**回合 1**　能量 3，格挡 0。手牌：挑衅（Taunt）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、痛击（Bash）（2）。
敌方：异蛙寄生虫（PhrogParasite） 68/68 HP，StatusCard。

- `41` 痛击（Bash） → 异蛙寄生虫（PhrogParasite）[0]。PhrogParasite −8 HP，能量 3→1，异蛙寄生虫（PhrogParasite）[0] Vulnerable 0→2。
- `42` 挑衅（Taunt） → 异蛙寄生虫（PhrogParasite）[0]。格挡 0→6，能量 1→0，异蛙寄生虫（PhrogParasite）[0] Vulnerable 2→3。
- `43` 结束回合。格挡 6→0，能量 0→3，异蛙寄生虫（PhrogParasite）[0] Vulnerable 3→2。

**回合 2**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、啄击（Peck）（1）、究极打击（UltimateStrike）（1）、打击（StrikeIronclad）+1（1）、打击（StrikeIronclad）（1）。
敌方：异蛙寄生虫（PhrogParasite） 60/68 HP，MultiAttack 5×4。

- `44` 啄击（Peck） → 异蛙寄生虫（PhrogParasite）[0]。PhrogParasite −9 HP，能量 3→2。
- `45` 究极打击（UltimateStrike） → 异蛙寄生虫（PhrogParasite）[0]。PhrogParasite −21 HP，能量 2→1。
- `46` 打击（StrikeIronclad）+1 → 异蛙寄生虫（PhrogParasite）[0]。PhrogParasite −13 HP，能量 1→0。
- `47` 结束回合。玩家 −20 HP，能量 0→3，异蛙寄生虫（PhrogParasite）[0] Vulnerable 2→1。

**回合 3**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、进阶之灾（AscendersBane）（0）、打击（StrikeIronclad）（1）、挑衅（Taunt）（1）、防御（DefendIronclad）（1）。
敌方：异蛙寄生虫（PhrogParasite） 17/68 HP，StatusCard。

- `48` 挑衅（Taunt） → 异蛙寄生虫（PhrogParasite）[0]。格挡 0→6，能量 3→2，异蛙寄生虫（PhrogParasite）[0] Vulnerable 1→2。
- `49` 打击（StrikeIronclad） → 异蛙寄生虫（PhrogParasite）[0]。PhrogParasite −9 HP，能量 2→1。
- `50` 防御（DefendIronclad）。格挡 6→11，能量 1→0。
- `51` 结束回合。格挡 11→0，能量 0→3，异蛙寄生虫（PhrogParasite）[0] Vulnerable 2→1。

**回合 4**　能量 3，格挡 0。手牌：感染（Infection）（0）、防御（DefendIronclad）（1）、感染（Infection）（0）、打击（StrikeIronclad）+1（1）、啄击（Peck）（1）。
敌方：异蛙寄生虫（PhrogParasite） 8/68 HP，MultiAttack 5×4。

- `52` 啄击（Peck） → 异蛙寄生虫（PhrogParasite）[0]。PhrogParasite −8 HP，能量 3→2，异蛙寄生虫（PhrogParasite）[0] Infested 4→0，敌方槽 1 出现 扭动虫（Wriggler）[1]（18 HP），敌方槽 2 出现 扭动虫（Wriggler）[2]（19 HP），敌方槽 3 出现 扭动虫（Wriggler）[3]（22 HP），敌方槽 4 出现 扭动虫（Wriggler）[4]（21 HP）。
- `53` 打击（StrikeIronclad）+1 → 扭动虫（Wriggler）[4]。Wriggler −9 HP，能量 2→1。
- `54` 防御（DefendIronclad）。格挡 0→5，能量 1→0。
- `55` 结束回合。玩家 −1 HP，格挡 5→0，能量 0→3，异蛙寄生虫（PhrogParasite）[0] Vulnerable 1→0。

**回合 5**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、痛击（Bash）（2）、究极打击（UltimateStrike）（1）、感染（Infection）（0）、打击（StrikeIronclad）（1）。
敌方：扭动虫（Wriggler） 18/18 HP，Attack 7×1；扭动虫（Wriggler） 19/19 HP，Buff；扭动虫（Wriggler） 22/22 HP，Attack 7×1；扭动虫（Wriggler） 12/21 HP，Buff。

- `56` 究极打击（UltimateStrike） → 扭动虫（Wriggler）[2]。Wriggler −14 HP，能量 3→2。
- `57` 痛击（Bash） → 扭动虫（Wriggler）[4]。Wriggler −8 HP，能量 2→0，扭动虫（Wriggler）[4] Vulnerable 0→2。
- `58` 结束回合。玩家 −17 HP，能量 0→3，扭动虫（Wriggler）[2] Strength 0→2，扭动虫（Wriggler）[4] Vulnerable 2→1，扭动虫（Wriggler）[4] Strength 0→2。

**回合 6**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、感染（Infection）（0）、感染（Infection）（0）、啄击（Peck）（1）、挑衅（Taunt）（1）。
敌方：扭动虫（Wriggler） 18/18 HP，Buff；扭动虫（Wriggler） 5/19 HP，Attack 9×1；扭动虫（Wriggler） 22/22 HP，Buff；扭动虫（Wriggler） 4/21 HP，Attack 9×1。

- `59` 啄击（Peck） → 扭动虫（Wriggler）[4]。Wriggler −4 HP，能量 3→2。
- `60` 挑衅（Taunt） → 扭动虫（Wriggler）[2]。格挡 0→6，能量 2→1，扭动虫（Wriggler）[2] Vulnerable 0→1。
- `61` 打击（StrikeIronclad） → 扭动虫（Wriggler）[2]。Wriggler −5 HP，能量 1→0。
- `62` 结束回合。格挡 6→0，能量 0→3，扭动虫（Wriggler）[1] Strength 0→2，扭动虫（Wriggler）[2] Vulnerable 1→0，扭动虫（Wriggler）[3] Strength 0→2，扭动虫（Wriggler）[4] Vulnerable 1→0。

**回合 7**　能量 3，格挡 0。手牌：感染（Infection）（0）、感染（Infection）（0）、防御（DefendIronclad）（1）、感染（Infection）（0）、打击（StrikeIronclad）+1（1）。
敌方：扭动虫（Wriggler） 18/18 HP，Attack 9×1；扭动虫（Wriggler） 22/22 HP，Attack 9×1。

- `63` 防御（DefendIronclad）。格挡 0→5，能量 3→2。
- `64` 打击（StrikeIronclad）+1 → 扭动虫（Wriggler）[1]。Wriggler −9 HP，能量 2→1。
- `65` 结束回合。玩家 −22 HP，格挡 5→0，能量 1→3。

**回合 8**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、感染（Infection）（0）、感染（Infection）（0）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）。
敌方：扭动虫（Wriggler） 9/18 HP，Buff；扭动虫（Wriggler） 22/22 HP，Buff。

- `66` 究极打击（UltimateStrike） → 扭动虫（Wriggler）[3]。Wriggler −14 HP，能量 3→2。
- `67` 防御（DefendIronclad）。格挡 0→5，能量 2→1。
- `68` 防御（DefendIronclad）。格挡 5→10，能量 1→0。
- `69` 结束回合。格挡 10→0，能量 0→3，扭动虫（Wriggler）[1] Strength 2→4，扭动虫（Wriggler）[3] Strength 2→4。

**回合 9**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）、感染（Infection）（0）、痛击（Bash）（2）、防御（DefendIronclad）（1）。
敌方：扭动虫（Wriggler） 9/18 HP，Attack 11×1；扭动虫（Wriggler） 8/22 HP，Attack 11×1。

- `70` 打击（StrikeIronclad） → 扭动虫（Wriggler）[3]。Wriggler −6 HP，能量 3→2。
- `71` 打击（StrikeIronclad） → 扭动虫（Wriggler）[3]。Wriggler −2 HP，能量 2→1。
- `72` 防御（DefendIronclad）。格挡 0→5，能量 1→0。
- `73` 结束回合。玩家 −9 HP，格挡 5→0，能量 0→3。

**回合 10**　能量 3，格挡 0。手牌：感染（Infection）（0）、打击（StrikeIronclad）（1）、感染（Infection）（0）、痛击（Bash）（2）、打击（StrikeIronclad）（1）。
敌方：扭动虫（Wriggler） 9/18 HP，Buff。

- `74` 打击（StrikeIronclad） → 扭动虫（Wriggler）[1]。Wriggler −6 HP，能量 3→2。
- `75` 打击（StrikeIronclad） → 扭动虫（Wriggler）[1]。Wriggler −3 HP，治疗 +6，转入 Rewards，HP 18。

**局外行动**

- `76` 领取 CardPick。
- `77` 选择 怨恨（Spite）。候选 旋风斩（Whirlwind）、怨恨（Spite）、ExpectAFight / 跳过；牌组+怨恨（Spite）。
- `78` 领取 Relic/StrikeDummy。遗物+打击木偶（StrikeDummy）。
- `79` 领取 Gold/31。金币 27→58。
- `80` 走向 (0,8) RestSite。可达 (0,8) RestSite。

### 第 8 层

所在坐标 [0, 8]。本层处理前后 HP 18/92 → 50/97，金币 58 → 58。

**局外行动**

- `81` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 18/92→50/97。
- `82` 走向 (0,9) Treasure。可达 (0,9) Treasure；金币 58→93。

### 第 9 层

所在坐标 [0, 9]。本层处理前后 HP 50/97 → 50/97，金币 93 → 93。

**局外行动**

- `83` 领取 Chest/OrnamentalFan。遗物+精致折扇（OrnamentalFan）。
- `84` 走向 (1,10) Elite。可达 (1,10) Elite。

### 第 10 层

所在坐标 [1, 10]。本层处理前后 HP 50/97 → 17/97，金币 93 → 121。

**多尼斯异鸟（BYRDONIS_ELITE）**（Elite），入场 50 HP，结算 17 HP。累计扣血 39，治疗 6，消耗药水 0 瓶，共 4 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/10.json)

**回合 1**　能量 3，格挡 0。手牌：啄击（Peck）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、怨恨（Spite）（0）。
敌方：多尼斯异鸟（Byrdonis） 90/90 HP，Attack 19×1。

- `85` 啄击（Peck） → 多尼斯异鸟（Byrdonis）[0]。Byrdonis −6 HP，能量 3→2。
- `86` 怨恨（Spite） → 多尼斯异鸟（Byrdonis）[0]。Byrdonis −5 HP。
- `87` 防御（DefendIronclad）。格挡 0→5，能量 2→1。
- `88` 防御（DefendIronclad）。格挡 5→10，能量 1→0。
- `89` 结束回合。玩家 −9 HP，格挡 10→0，能量 0→3，多尼斯异鸟（Byrdonis）[0] Strength 0→1。

**回合 2**　能量 3，格挡 0。手牌：究极打击（UltimateStrike）（1）、打击（StrikeIronclad）（1）、打击（StrikeIronclad）+1（1）、防御（DefendIronclad）（1）、痛击（Bash）（2）。
敌方：多尼斯异鸟（Byrdonis） 79/90 HP，MultiAttack 5×3。

- `90` 痛击（Bash） → 多尼斯异鸟（Byrdonis）[0]。Byrdonis −8 HP，能量 3→1，多尼斯异鸟（Byrdonis）[0] Vulnerable 0→2。
- `91` 究极打击（UltimateStrike） → 多尼斯异鸟（Byrdonis）[0]。Byrdonis −25 HP，能量 1→0。
- `92` 结束回合。玩家 −15 HP，能量 0→3，多尼斯异鸟（Byrdonis）[0] Strength 1→2，多尼斯异鸟（Byrdonis）[0] Vulnerable 2→1。

**回合 3**　能量 3，格挡 0。手牌：进阶之灾（AscendersBane）（0）、打击（StrikeIronclad）（1）、挑衅（Taunt）（1）、防御（DefendIronclad）（1）、啄击（Peck）（1）。
敌方：多尼斯异鸟（Byrdonis） 46/90 HP，Attack 21×1。

- `93` 挑衅（Taunt） → 多尼斯异鸟（Byrdonis）[0]。格挡 0→6，能量 3→2，多尼斯异鸟（Byrdonis）[0] Vulnerable 1→2。
- `94` 啄击（Peck） → 多尼斯异鸟（Byrdonis）[0]。Byrdonis −9 HP，能量 2→1。
- `95` 打击（StrikeIronclad） → 多尼斯异鸟（Byrdonis）[0]。Byrdonis −13 HP，能量 1→0。
- `96` 结束回合。玩家 −15 HP，格挡 6→0，能量 0→3，多尼斯异鸟（Byrdonis）[0] Strength 2→3，多尼斯异鸟（Byrdonis）[0] Vulnerable 2→1。

**回合 4**　能量 3，格挡 0。手牌：怨恨（Spite）（0）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）。
敌方：多尼斯异鸟（Byrdonis） 24/90 HP，MultiAttack 7×3。

- `97` 究极打击（UltimateStrike） → 多尼斯异鸟（Byrdonis）[0]。Byrdonis −24 HP，治疗 +6，转入 Rewards，HP 17。

**局外行动**

- `98` 领取 Relic/CaptainsWheel。遗物+舵盘（CaptainsWheel）。
- `99` 领取 CardPick。
- `100` 选择 惊逃（StampedeCard）。候选 惊逃（StampedeCard）、战栗（Tremble）、旋风斩（Whirlwind） / 跳过；牌组+惊逃（StampedeCard）。
- `101` 领取 Gold/28。金币 93→121。
- `102` 走向 (0,11) RestSite。可达 (0,11) RestSite / (2,11) Monster。

### 第 11 层

所在坐标 [0, 11]。本层处理前后 HP 17/97 → 51/102，金币 121 → 121。

**局外行动**

- `103` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 17/97→51/102。
- `104` 走向 (0,12) Elite。可达 (0,12) Elite。

### 第 12 层

所在坐标 [0, 12]。本层处理前后 HP 51/102 → 50/102，金币 121 → 153。

**旧日雕像（BYGONE_EFFIGY_ELITE）**（Elite），入场 51 HP，结算 50 HP。累计扣血 7，治疗 6，消耗药水 0 瓶，共 4 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/12.json)

**回合 1**　能量 3，格挡 0。手牌：怨恨（Spite）（0）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、啄击（Peck）（1）、打击（StrikeIronclad）（1）。
敌方：旧日雕像（BygoneEffigy） 132/132 HP，Sleep。

- `105` 打击（StrikeIronclad） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −9 HP，能量 3→2。
- `106` 怨恨（Spite） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −5 HP。
- `107` 打击（StrikeIronclad） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −10 HP，格挡 0→4，能量 2→1。
- `108` 啄击（Peck） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −6 HP，能量 1→0。
- `109` 结束回合。格挡 4→0，能量 0→3。

**回合 2**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、痛击（Bash）（2）、挑衅（Taunt）（1）、进阶之灾（AscendersBane）（0）、防御（DefendIronclad）（1）。
敌方：旧日雕像（BygoneEffigy） 102/132 HP，Buff。

- `110` 痛击（Bash） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −8 HP，能量 3→1，旧日雕像（BygoneEffigy）[0] Vulnerable 0→2。
- `111` 挑衅（Taunt） → 旧日雕像（BygoneEffigy）[0]。格挡 0→6，能量 1→0，旧日雕像（BygoneEffigy）[0] Vulnerable 2→3。
- `112` 结束回合。格挡 6→18，能量 0→3，旧日雕像（BygoneEffigy）[0] Vulnerable 3→2，旧日雕像（BygoneEffigy）[0] Strength 0→10。

**回合 3**　能量 3，格挡 18。手牌：防御（DefendIronclad）（1）、惊逃（StampedeCard）（2）、打击（StrikeIronclad）+1（1）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）。
敌方：旧日雕像（BygoneEffigy） 94/132 HP，Attack 25×1。

- `113` 惊逃（StampedeCard）。能量 3→1，Stampede 0→1。
- `114` 究极打击（UltimateStrike） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −28 HP，能量 1→0。
- `115` 结束回合。BygoneEffigy −21 HP，玩家 −7 HP，格挡 18→0，能量 0→3，旧日雕像（BygoneEffigy）[0] Vulnerable 2→1。

**回合 4**　能量 3，格挡 0。手牌：怨恨（Spite）（0）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、啄击（Peck）（1）、痛击（Bash）（2）。
敌方：旧日雕像（BygoneEffigy） 45/132 HP，Attack 25×1。

- `116` 啄击（Peck） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −9 HP，能量 3→2。
- `117` 怨恨（Spite） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −8 HP。
- `118` 痛击（Bash） → 旧日雕像（BygoneEffigy）[0]。BygoneEffigy −14 HP，格挡 0→4，能量 2→0，旧日雕像（BygoneEffigy）[0] Vulnerable 1→3。
- `119` 结束回合。BygoneEffigy −14 HP，治疗 +6，转入 Rewards，HP 50。

**局外行动**

- `120` 跳过 CardPick。原局未打开；另行从同一物理历史领取后显示 燃烧契约（BurningPact）、无情猛攻（Unrelenting）、熔融之拳（MoltenFist）。
- `121` 领取 Potion/ColorlessPotion。药水+无色药水（ColorlessPotion）。
- `122` 领取 Relic/Pantograph。遗物+缩放仪（Pantograph）。
- `123` 领取 Gold/32。金币 121→153。
- `124` 走向 (0,13) Monster。可达 (0,13) Monster。

### 第 13 层

所在坐标 [0, 13]。本层处理前后 HP 50/102 → 56/102，金币 153 → 164。

**毛绒伏地虫（FUZZY_WURM_CRAWLER_WEAK）**（Weak），入场 50 HP，结算 56 HP。累计扣血 0，治疗 6，消耗药水 1 瓶，共 3 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/13.json)

**回合 1**　能量 3，格挡 0。手牌：惊逃（StampedeCard）（2）、打击（StrikeIronclad）+1（1）、怨恨（Spite）（0）、打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）。
敌方：毛绒伏地虫（FuzzyWurmCrawler） 58/58 HP，Attack 6×1。

- `125` 使用 无色药水（ColorlessPotion）。公开 HP、格挡及能量无变化。
- `126` 选择 UltimateDefend。入手 究极防御（UltimateDefend）。
- `127` 打击（StrikeIronclad）+1 → 毛绒伏地虫（FuzzyWurmCrawler）[0]。FuzzyWurmCrawler −12 HP，能量 3→2。
- `128` 惊逃（StampedeCard）。能量 2→0，Stampede 0→1。
- `129` 究极防御（UltimateDefend）。格挡 0→11。
- `130` 怨恨（Spite） → 毛绒伏地虫（FuzzyWurmCrawler）[0]。FuzzyWurmCrawler −5 HP。
- `131` 结束回合。FuzzyWurmCrawler −9 HP，格挡 11→0，能量 0→3。

**回合 2**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）、防御（DefendIronclad）（1）、挑衅（Taunt）（1）、防御（DefendIronclad）（1）。
敌方：毛绒伏地虫（FuzzyWurmCrawler） 32/58 HP，Buff。

- `132` 挑衅（Taunt） → 毛绒伏地虫（FuzzyWurmCrawler）[0]。格挡 0→6，能量 3→2，毛绒伏地虫（FuzzyWurmCrawler）[0] Vulnerable 0→1。
- `133` 究极打击（UltimateStrike） → 毛绒伏地虫（FuzzyWurmCrawler）[0]。FuzzyWurmCrawler −25 HP，能量 2→1。
- `134` 防御（DefendIronclad）。格挡 6→11，能量 1→0。
- `135` 结束回合。格挡 11→18，能量 0→3，毛绒伏地虫（FuzzyWurmCrawler）[0] Vulnerable 1→0，毛绒伏地虫（FuzzyWurmCrawler）[0] Strength 0→7。

**回合 3**　能量 3，格挡 18。手牌：防御（DefendIronclad）（1）、啄击（Peck）（1）、打击（StrikeIronclad）（1）、进阶之灾（AscendersBane）（0）、痛击（Bash）（2）。
敌方：毛绒伏地虫（FuzzyWurmCrawler） 7/58 HP，Attack 13×1。

- `136` 痛击（Bash） → 毛绒伏地虫（FuzzyWurmCrawler）[0]。FuzzyWurmCrawler −7 HP，治疗 +6，转入 Rewards，HP 56。

**局外行动**

- `137` 领取 CardPick。
- `138` 选择 跳过。候选 愤怒（Anger）、破灭（Havoc）、重锤（Bludgeon） / 跳过。
- `139` 领取 Gold/11。金币 153→164。
- `140` 走向 (0,14) Monster。可达 (0,14) Monster。

### 第 14 层

所在坐标 [0, 14]。本层处理前后 HP 56/102 → 55/102，金币 164 → 171。

**一只落单的小啃兽（NIBBITS_WEAK）**（Weak），入场 56 HP，结算 55 HP。累计扣血 7，治疗 6，消耗药水 0 瓶，共 2 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/14.json)

**回合 1**　能量 3，格挡 0。手牌：痛击（Bash）（2）、究极打击（UltimateStrike）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、挑衅（Taunt）（1）。
敌方：小啃兽（Nibbit） 45/45 HP，Attack 13×1。

- `141` 挑衅（Taunt） → 小啃兽（Nibbit）[0]。格挡 0→6，能量 3→2，小啃兽（Nibbit）[0] Vulnerable 0→1。
- `142` 究极打击（UltimateStrike） → 小啃兽（Nibbit）[0]。Nibbit −25 HP，能量 2→1。
- `143` 打击（StrikeIronclad） → 小啃兽（Nibbit）[0]。Nibbit −13 HP，能量 1→0。
- `144` 结束回合。玩家 −7 HP，格挡 6→0，能量 0→3，小啃兽（Nibbit）[0] Vulnerable 1→0。

**回合 2**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、进阶之灾（AscendersBane）（0）、打击（StrikeIronclad）+1（1）、防御（DefendIronclad）（1）、啄击（Peck）（1）。
敌方：小啃兽（Nibbit） 7/45 HP，Attack 7×1。

- `145` 啄击（Peck） → 小啃兽（Nibbit）[0]。Nibbit −6 HP，能量 3→2。
- `146` 打击（StrikeIronclad） → 小啃兽（Nibbit）[0]。Nibbit −1 HP，治疗 +6，转入 Rewards，HP 55。

**局外行动**

- `147` 领取 CardPick。
- `148` 选择 挑衅（Taunt）。候选 凶恶（ViciousCard）、铁斩波（IronWave）、挑衅（Taunt） / 跳过；牌组+挑衅（Taunt）。
- `149` 领取 Gold/7。金币 164→171。
- `150` 走向 (1,15) RestSite。可达 (1,15) RestSite。

### 第 15 层

所在坐标 [1, 15]。本层处理前后 HP 55/102 → 90/107，金币 171 → 171。

**局外行动**

- `151` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 55/102→90/107。
- `152` 走向 (3,16) Boss。可达 (3,16) Boss；HP 90/107→107/107。

### 第 16 层

所在坐标 [3, 16]。本层处理前后 HP 107/107 → 99/107，金币 171 → 246。

**仪式兽（CEREMONIAL_BEAST_BOSS）**（Boss），入场 107 HP，结算 67 HP。累计扣血 46，治疗 6，消耗药水 0 瓶，共 10 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/16.json)

**Boss 入口构筑**

- HP 107/107，金币 171，牌组 16 张。
- 牌组：打击（StrikeIronclad） ×3、打击（StrikeIronclad）+1、防御（DefendIronclad） ×4、痛击（Bash）、进阶之灾（AscendersBane）、挑衅（Taunt） ×2、啄击（Peck）、究极打击（UltimateStrike）、怨恨（Spite）、惊逃（StampedeCard）。
- 遗物：燃烧之血（BurningBlood）、石炉加湿器（StoneHumidifier）、打击木偶（StrikeDummy）、精致折扇（OrnamentalFan）、舵盘（CaptainsWheel）、缩放仪（Pantograph）。
- 药水：空。
- 局外携带的药水：空。

**回合 1**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、惊逃（StampedeCard）（2）、痛击（Bash）（2）、啄击（Peck）（1）、进阶之灾（AscendersBane）（0）。
敌方：仪式兽（CeremonialBeast） 262/262 HP，Buff。

- `153` 惊逃（StampedeCard）。能量 3→1，Stampede 0→1。
- `154` 啄击（Peck） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −6 HP，能量 1→0。
- `155` 结束回合。CeremonialBeast −9 HP，能量 0→3，仪式兽（CeremonialBeast）[0] Plow 0→160。

**回合 2**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）、怨恨（Spite）（0）、防御（DefendIronclad）（1）。
敌方：仪式兽（CeremonialBeast） 247/262 HP，Attack 20×1。

- `156` 打击（StrikeIronclad） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −9 HP，能量 3→2。
- `157` 防御（DefendIronclad）。格挡 0→5，能量 2→1。
- `158` 怨恨（Spite） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −5 HP。
- `159` 打击（StrikeIronclad） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −9 HP，格挡 5→9，能量 1→0。
- `160` 结束回合。玩家 −11 HP，格挡 9→18，能量 0→3，仪式兽（CeremonialBeast）[0] Strength 0→2。

**回合 3**　能量 3，格挡 18。手牌：打击（StrikeIronclad）+1（1）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）、防御（DefendIronclad）（1）、挑衅（Taunt）（1）。
敌方：仪式兽（CeremonialBeast） 224/262 HP，Attack 22×1。

- `161` 挑衅（Taunt） → 仪式兽（CeremonialBeast）[0]。格挡 18→24，能量 3→2，仪式兽（CeremonialBeast）[0] Vulnerable 0→1。
- `162` 究极打击（UltimateStrike） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −25 HP，能量 2→1。
- `163` 打击（StrikeIronclad）+1 → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −18 HP，能量 1→0。
- `164` 结束回合。格挡 24→0，能量 0→3，仪式兽（CeremonialBeast）[0] Strength 2→4，仪式兽（CeremonialBeast）[0] Vulnerable 1→0。

**回合 4**　能量 3，格挡 0。手牌：挑衅（Taunt）（1）、挑衅（Taunt）（1）、怨恨（Spite）（0）、打击（StrikeIronclad）+1（1）、啄击（Peck）（1）。
敌方：仪式兽（CeremonialBeast） 181/262 HP，Attack 24×1。

- `165` 挑衅（Taunt） → 仪式兽（CeremonialBeast）[0]。格挡 0→6，能量 3→2，仪式兽（CeremonialBeast）[0] Vulnerable 0→1。
- `166` 挑衅（Taunt） → 仪式兽（CeremonialBeast）[0]。格挡 6→12，能量 2→1，仪式兽（CeremonialBeast）[0] Vulnerable 1→2。
- `167` 啄击（Peck） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −9 HP，能量 1→0。
- `168` 怨恨（Spite） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −7 HP。
- `169` 结束回合。CeremonialBeast −18 HP，格挡 12→0，能量 0→3，仪式兽（CeremonialBeast）[0] Plow 160→0，仪式兽（CeremonialBeast）[0] Strength 4→0，仪式兽（CeremonialBeast）[0] Vulnerable 2→1。

**回合 5**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）。
敌方：仪式兽（CeremonialBeast） 147/262 HP，Debuff。

- `170` 究极打击（UltimateStrike） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −25 HP，能量 3→2。
- `171` 打击（StrikeIronclad） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −13 HP，能量 2→1。
- `172` 打击（StrikeIronclad） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −13 HP，格挡 0→4，能量 1→0。
- `173` 结束回合。格挡 4→0，能量 0→3，Ringing 0→1，仪式兽（CeremonialBeast）[0] Vulnerable 1→0。

**回合 6**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、痛击（Bash）（2）、防御（DefendIronclad）（1）、挑衅（Taunt）（1）。
敌方：仪式兽（CeremonialBeast） 96/262 HP，Attack 17×1。

- `174` 挑衅（Taunt） → 仪式兽（CeremonialBeast）[0]。格挡 0→6，能量 3→2，仪式兽（CeremonialBeast）[0] Vulnerable 0→1。
- `175` 结束回合。玩家 −11 HP，格挡 6→0，能量 2→3，Ringing 1→0，仪式兽（CeremonialBeast）[0] Vulnerable 1→0。

**回合 7**　能量 3，格挡 0。手牌：打击（StrikeIronclad）+1（1）、挑衅（Taunt）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、究极打击（UltimateStrike）（1）。
敌方：仪式兽（CeremonialBeast） 96/262 HP，Attack 19×1。

- `176` 挑衅（Taunt） → 仪式兽（CeremonialBeast）[0]。格挡 0→6，能量 3→2，仪式兽（CeremonialBeast）[0] Vulnerable 0→1。
- `177` 究极打击（UltimateStrike） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −25 HP，能量 2→1。
- `178` 打击（StrikeIronclad）+1 → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −18 HP，能量 1→0。
- `179` 结束回合。CeremonialBeast −13 HP，玩家 −9 HP，格挡 6→0，能量 0→3，仪式兽（CeremonialBeast）[0] Vulnerable 1→0，仪式兽（CeremonialBeast）[0] Strength 0→4。

**回合 8**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、啄击（Peck）（1）、打击（StrikeIronclad）（1）、怨恨（Spite）（0）、防御（DefendIronclad）（1）。
敌方：仪式兽（CeremonialBeast） 40/262 HP，Debuff。

- `180` 啄击（Peck） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −6 HP，能量 3→2。
- `181` 防御（DefendIronclad）。格挡 0→5，能量 2→1。
- `182` 打击（StrikeIronclad） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −9 HP，能量 1→0。
- `183` 怨恨（Spite） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −5 HP，格挡 5→9。
- `184` 结束回合。格挡 9→0，能量 0→3，Ringing 0→1。

**回合 9**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、打击（StrikeIronclad）+1（1）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）、挑衅（Taunt）（1）。
敌方：仪式兽（CeremonialBeast） 20/262 HP，Attack 21×1。

- `185` 挑衅（Taunt） → 仪式兽（CeremonialBeast）[0]。格挡 0→6，能量 3→2，仪式兽（CeremonialBeast）[0] Vulnerable 0→1。
- `186` 结束回合。玩家 −15 HP，格挡 6→0，能量 2→3，Ringing 1→0，仪式兽（CeremonialBeast）[0] Vulnerable 1→0。

**回合 10**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、痛击（Bash）（2）、挑衅（Taunt）（1）、打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）。
敌方：仪式兽（CeremonialBeast） 20/262 HP，Attack 23×1。

- `187` 挑衅（Taunt） → 仪式兽（CeremonialBeast）[0]。格挡 0→6，能量 3→2，仪式兽（CeremonialBeast）[0] Vulnerable 0→1。
- `188` 痛击（Bash） → 仪式兽（CeremonialBeast）[0]。CeremonialBeast −12 HP，能量 2→0，仪式兽（CeremonialBeast）[0] Vulnerable 1→3。
- `189` 结束回合。CeremonialBeast −8 HP，治疗 +6，转入 Rewards，HP 67。

**局外行动**

- `190` 领取 CardPick。
- `191` 选择 凌虐（Mangle）。候选 恶魔之焰（FiendFire）、凌虐（Mangle）、扯碎（TearAsunder） / 跳过；牌组+凌虐（Mangle）。
- `192` 领取 Gold/75。HP 67/107→99/107；金币 171→246。
- `193` 选择 古老牙齿（ArchaicTooth）。候选 放电异虾（ElectricShrymp）、炼金箱（AlchemicalCoffer）、古老牙齿（ArchaicTooth）；牌组+破击（Break）；牌组−痛击（Bash）；遗物+古老牙齿（ArchaicTooth）。

**第 1 幕结束时的构筑**

- HP 99/107，金币 246，牌组 17 张。
- 牌组：打击（StrikeIronclad） ×3、打击（StrikeIronclad）+1、防御（DefendIronclad） ×4、进阶之灾（AscendersBane）、挑衅（Taunt） ×2、啄击（Peck）、究极打击（UltimateStrike）、怨恨（Spite）、惊逃（StampedeCard）、凌虐（Mangle）、破击（Break）。
- 遗物：燃烧之血（BurningBlood）、石炉加湿器（StoneHumidifier）、打击木偶（StrikeDummy）、精致折扇（OrnamentalFan）、舵盘（CaptainsWheel）、缩放仪（Pantograph）、古老牙齿（ArchaicTooth）。
- 药水：空。

## 第 2 幕

### 第 16 层 · 幕入口

所在坐标 起点。本层处理前后 HP 99/107 → 99/107，金币 246 → 246。

**局外行动**

- `194` 走向 (3,1) Monster。可达 (0,1) Monster / (3,1) Monster / (4,1) Monster / (6,1) Monster。

### 第 17 层

所在坐标 [3, 1]。本层处理前后 HP 99/107 → 91/107，金币 246 → 260。

**外骨骼虫（EXOSKELETONS_WEAK）**（Weak），入场 99 HP，结算 91 HP。累计扣血 14，治疗 6，消耗药水 0 瓶，共 5 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/17.json)

**回合 1**　能量 3，格挡 0。手牌：挑衅（Taunt）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）+1（1）、破击（Break）（1）。
敌方：外骨骼虫（Exoskeleton） 27/27 HP，MultiAttack 1×4；外骨骼虫（Exoskeleton） 26/26 HP，Attack 9×1；外骨骼虫（Exoskeleton） 28/28 HP，Buff。

- `195` 破击（Break） → 外骨骼虫（Exoskeleton）[0]。Exoskeleton −9 HP，能量 3→2，外骨骼虫（Exoskeleton）[0] Vulnerable 0→5。
- `196` 挑衅（Taunt） → 外骨骼虫（Exoskeleton）[2]。格挡 0→6，能量 2→1，外骨骼虫（Exoskeleton）[2] Vulnerable 0→1。
- `197` 打击（StrikeIronclad）+1 → 外骨骼虫（Exoskeleton）[0]。Exoskeleton −9 HP，能量 1→0。
- `198` 结束回合。玩家 −7 HP，格挡 6→0，能量 0→3，外骨骼虫（Exoskeleton）[0] Vulnerable 5→4，外骨骼虫（Exoskeleton）[2] Vulnerable 1→0，外骨骼虫（Exoskeleton）[2] Strength 0→2。

**回合 2**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、进阶之灾（AscendersBane）（0）、惊逃（StampedeCard）（2）、打击（StrikeIronclad）（1）、啄击（Peck）（1）。
敌方：外骨骼虫（Exoskeleton） 9/27 HP，Attack 9×1；外骨骼虫（Exoskeleton） 26/26 HP，Buff；外骨骼虫（Exoskeleton） 28/28 HP，MultiAttack 3×4。

- `199` 打击（StrikeIronclad） → 外骨骼虫（Exoskeleton）[0]。Exoskeleton −9 HP，能量 3→2。
- `200` 啄击（Peck） → 外骨骼虫（Exoskeleton）[2]。Exoskeleton −6 HP，能量 2→1。
- `201` 防御（DefendIronclad）。格挡 0→5，能量 1→0。
- `202` 结束回合。玩家 −7 HP，格挡 5→18，能量 0→3，外骨骼虫（Exoskeleton）[0] Vulnerable 4→3，外骨骼虫（Exoskeleton）[1] Strength 0→2。

**回合 3**　能量 3，格挡 18。手牌：凌虐（Mangle）（3）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）。
敌方：外骨骼虫（Exoskeleton） 26/26 HP，Attack 11×1；外骨骼虫（Exoskeleton） 22/28 HP，Attack 11×1。

- `203` 凌虐（Mangle） → 外骨骼虫（Exoskeleton）[2]。Exoskeleton −9 HP，能量 3→0，外骨骼虫（Exoskeleton）[2] Strength 2→-8，外骨骼虫（Exoskeleton）[2] ManglePower 0→10。
- `204` 结束回合。格挡 18→0，能量 0→3，外骨骼虫（Exoskeleton）[0] Vulnerable 3→2，外骨骼虫（Exoskeleton）[2] Strength -8→2，外骨骼虫（Exoskeleton）[2] ManglePower 10→0。

**回合 4**　能量 3，格挡 0。手牌：挑衅（Taunt）（1）、怨恨（Spite）（0）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）。
敌方：外骨骼虫（Exoskeleton） 26/26 HP，Buff；外骨骼虫（Exoskeleton） 13/28 HP，Buff。

- `205` 打击（StrikeIronclad） → 外骨骼虫（Exoskeleton）[2]。Exoskeleton −9 HP，能量 3→2。
- `206` 究极打击（UltimateStrike） → 外骨骼虫（Exoskeleton）[1]。Exoskeleton −9 HP，能量 2→1。
- `207` 怨恨（Spite） → 外骨骼虫（Exoskeleton）[1]。Exoskeleton −5 HP，格挡 0→4。
- `208` 挑衅（Taunt） → 外骨骼虫（Exoskeleton）[2]。格挡 4→10，能量 1→0，外骨骼虫（Exoskeleton）[2] Vulnerable 0→1。
- `209` 结束回合。格挡 10→0，能量 0→3，外骨骼虫（Exoskeleton）[0] Vulnerable 2→1，外骨骼虫（Exoskeleton）[1] Strength 2→4，外骨骼虫（Exoskeleton）[2] Strength 2→4，外骨骼虫（Exoskeleton）[2] Vulnerable 1→0。

**回合 5**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、打击（StrikeIronclad）+1（1）、破击（Break）（1）、防御（DefendIronclad）（1）、凌虐（Mangle）（3）。
敌方：外骨骼虫（Exoskeleton） 12/26 HP，MultiAttack 5×4；外骨骼虫（Exoskeleton） 4/28 HP，MultiAttack 5×4。

- `210` 打击（StrikeIronclad）+1 → 外骨骼虫（Exoskeleton）[1]。Exoskeleton −9 HP，能量 3→2。
- `211` 打击（StrikeIronclad） → 外骨骼虫（Exoskeleton）[1]。Exoskeleton −3 HP，能量 2→1。
- `212` 破击（Break） → 外骨骼虫（Exoskeleton）[2]。Exoskeleton −4 HP，治疗 +6，转入 Rewards，HP 91。

**局外行动**

- `213` 领取 CardPick。
- `214` 选择 跳过。候选 战斗专注（BattleTrance）、全身撞击（BodySlam）、劫掠（Pillage） / 跳过。
- `215` 领取 Potion/VulnerablePotion。药水+易伤药水（VulnerablePotion）。
- `216` 领取 Gold/14。金币 246→260。
- `217` 走向 (3,2) Unknown。可达 (3,2) Unknown。

### 第 18 层

所在坐标 [3, 2]。本层处理前后 HP 91/107 → 91/107，金币 260 → 160。

**局外行动**

- `218` RanwidTheElder → gold / Lose 100g, gain a relic.。选项 potion / gold / relic；金币 260→160；遗物+闪亮口红（SparklingRouge）。
- `219` 走向 (2,3) Unknown。可达 (2,3) Unknown / (3,3) Monster。

### 第 19 层

所在坐标 [2, 3]。本层处理前后 HP 91/107 → 91/107，金币 160 → 160。

**局外行动**

- `220` SlipperyBridge → overcome / Lose a random card.。选项 overcome / hold_on；牌组−怨恨（Spite）。
- `221` 走向 (1,4) Unknown。可达 (1,4) Unknown / (3,4) Monster。

### 第 20 层

所在坐标 [1, 4]。本层处理前后 HP 91/107 → 91/107，金币 160 → 0。

**局外行动**

- `222` 购买 与我一战！（FightMe）（36 金）。金币 160→124；牌组+与我一战！（FightMe）。
- `223` 购买 暴走（Rampage）（75 金）。金币 124→49；牌组+暴走（Rampage）。
- `224` 购买 格挡药水（BlockPotion）（49 金）。金币 49→0；药水+格挡药水（BlockPotion）。
- `225` 离开商店。
- `226` 走向 (2,5) Monster。可达 (0,5) RestSite / (2,5) Monster。

### 第 21 层

所在坐标 [2, 5]。本层处理前后 HP 91/107 → 95/107，金币 0 → 13。

**偷窃草蜢（THIEVING_HOPPER_WEAK）**（Weak），入场 91 HP，结算 95 HP。累计扣血 2，治疗 6，消耗药水 2 瓶，共 3 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/21.json)

**回合 1**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、究极打击（UltimateStrike）（1）、破击（Break）（1）。
敌方：偷窃草蜢（ThievingHopper） 84/84 HP，Attack 19×1。

- `227` 破击（Break） → 偷窃草蜢（ThievingHopper）[0]。ThievingHopper −20 HP，能量 3→2，偷窃草蜢（ThievingHopper）[0] Vulnerable 0→5。
- `228` 使用 易伤药水（VulnerablePotion） → 目标 0。偷窃草蜢（ThievingHopper）[0] Vulnerable 5→8。
- `229` 究极打击（UltimateStrike） → 偷窃草蜢（ThievingHopper）[0]。ThievingHopper −25 HP，能量 2→1。
- `230` 防御（DefendIronclad）。格挡 0→5，能量 1→0。
- `231` 使用 格挡药水（BlockPotion）。格挡 5→17。
- `232` 结束回合。玩家 −2 HP，格挡 17→0，能量 0→3，偷窃草蜢（ThievingHopper）[0] EscapeArtist 5→4，偷窃草蜢（ThievingHopper）[0] Vulnerable 8→7，偷窃草蜢（ThievingHopper）[0] Swipe 0→1。

**回合 2**　能量 3，格挡 0。手牌：进阶之灾（AscendersBane）（0）、凌虐（Mangle）（3）、啄击（Peck）（1）、挑衅（Taunt）（1）、打击（StrikeIronclad）（1）。
敌方：偷窃草蜢（ThievingHopper） 39/84 HP，Buff。

- `233` 凌虐（Mangle） → 偷窃草蜢（ThievingHopper）[0]。ThievingHopper −30 HP，能量 3→0，偷窃草蜢（ThievingHopper）[0] Strength 0→-10，偷窃草蜢（ThievingHopper）[0] ManglePower 0→10。
- `234` 结束回合。格挡 0→18，能量 0→3，Strength 0→1，Dexterity 0→1，偷窃草蜢（ThievingHopper）[0] EscapeArtist 4→3，偷窃草蜢（ThievingHopper）[0] Vulnerable 7→6，偷窃草蜢（ThievingHopper）[0] Strength -10→0，偷窃草蜢（ThievingHopper）[0] ManglePower 10→0，偷窃草蜢（ThievingHopper）[0] Flutter 0→5。

**回合 3**　能量 3，格挡 18。手牌：挑衅（Taunt）（1）、防御（DefendIronclad）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）+1（1）、防御（DefendIronclad）（1）。
敌方：偷窃草蜢（ThievingHopper） 9/84 HP，Attack 23×1。

- `235` 打击（StrikeIronclad）+1 → 偷窃草蜢（ThievingHopper）[0]。ThievingHopper −9 HP，治疗 +6，转入 Rewards，HP 95。

**局外行动**

- `236` 跳过 Card/Rampage/false。
- `237` 领取 Potion/MazalethsGift。药水+马萨雷斯的赠礼（MazalethsGift）。
- `238` 领取 CardPick。
- `239` 选择 狱火（InfernoCard）+1。候选 狱火（InfernoCard）+1、耸肩无视（ShrugItOff）、闪电霹雳（Thunderclap） / 跳过；牌组+狱火（InfernoCard）+1。
- `240` 领取 Gold/13。金币 0→13。
- `241` 走向 (2,6) RestSite。可达 (2,6) RestSite。

### 第 22 层

所在坐标 [2, 6]。本层处理前后 HP 95/107 → 112/112，金币 13 → 13。

**局外行动**

- `242` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 95/107→112/112。
- `243` 走向 (3,7) Monster。可达 (3,7) Monster。

### 第 23 层

所在坐标 [3, 7]。本层处理前后 HP 112/112 → 112/112，金币 13 → 27。

**棘刺蟾蜍（SPINY_TOAD_NORMAL）**（Normal），入场 112 HP，结算 93 HP。累计扣血 25，治疗 6，消耗药水 1 瓶，共 4 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/23.json)

**回合 1**　能量 3，格挡 0。手牌：狱火（InfernoCard）+1（1）、打击（StrikeIronclad）（1）、挑衅（Taunt）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）+1（1）。
敌方：棘刺蟾蜍（SpinyToad） 123/123 HP，Buff。

- `244` 狱火（InfernoCard）+1。能量 3→2，Inferno 0→9。
- `245` 挑衅（Taunt） → 棘刺蟾蜍（SpinyToad）[0]。格挡 0→6，能量 2→1，棘刺蟾蜍（SpinyToad）[0] Vulnerable 0→1。
- `246` 打击（StrikeIronclad）+1 → 棘刺蟾蜍（SpinyToad）[0]。SpinyToad −18 HP，能量 1→0。
- `247` 使用 马萨雷斯的赠礼（MazalethsGift）。Ritual 0→1。
- `248` 结束回合。SpinyToad −9 HP，玩家 −1 HP，格挡 6→0，能量 0→3，Strength 0→1，棘刺蟾蜍（SpinyToad）[0] Vulnerable 1→0，棘刺蟾蜍（SpinyToad）[0] Thorns 0→5。

**回合 2**　能量 3，格挡 0。手牌：凌虐（Mangle）（3）、防御（DefendIronclad）（1）、破击（Break）（1）、防御（DefendIronclad）（1）、挑衅（Taunt）（1）。
敌方：棘刺蟾蜍（SpinyToad） 96/123 HP，Attack 25×1。

- `249` 破击（Break） → 棘刺蟾蜍（SpinyToad）[0]。SpinyToad −30 HP，玩家 −5 HP，能量 3→2，棘刺蟾蜍（SpinyToad）[0] Vulnerable 0→5。
- `250` 防御（DefendIronclad）。格挡 0→5，能量 2→1。
- `251` 防御（DefendIronclad）。格挡 5→10，能量 1→0。
- `252` 结束回合。SpinyToad −9 HP，玩家 −16 HP，格挡 10→18，能量 0→3，Strength 1→3，Dexterity 0→1，棘刺蟾蜍（SpinyToad）[0] Thorns 5→0，棘刺蟾蜍（SpinyToad）[0] Vulnerable 5→4。

**回合 3**　能量 3，格挡 18。手牌：啄击（Peck）（1）、与我一战！（FightMe）（2）、防御（DefendIronclad）（1）、惊逃（StampedeCard）（2）、打击（StrikeIronclad）（1）。
敌方：棘刺蟾蜍（SpinyToad） 57/123 HP，Attack 19×1。

- `253` 与我一战！（FightMe） → 棘刺蟾蜍（SpinyToad）[0]。SpinyToad −24 HP，能量 3→1，Strength 3→6，棘刺蟾蜍（SpinyToad）[0] Strength 0→1。
- `254` 打击（StrikeIronclad） → 棘刺蟾蜍（SpinyToad）[0]。SpinyToad −22 HP，能量 1→0。
- `255` 结束回合。SpinyToad −9 HP，玩家 −3 HP，格挡 18→0，能量 0→3，Strength 6→7，棘刺蟾蜍（SpinyToad）[0] Vulnerable 4→3。

**回合 4**　能量 3，格挡 0。手牌：进阶之灾（AscendersBane）（0）、打击（StrikeIronclad）（1）、究极打击（UltimateStrike）（1）、挑衅（Taunt）（1）、防御（DefendIronclad）（1）。
敌方：棘刺蟾蜍（SpinyToad） 2/123 HP，Buff。

- `256` 防御（DefendIronclad）。格挡 0→6，能量 3→2。
- `257` 打击（StrikeIronclad） → 棘刺蟾蜍（SpinyToad）[0]。SpinyToad −2 HP，治疗 +6，转入 Rewards，HP 93。

**局外行动**

- `258` 领取 CardPick。
- `259` 选择 跳过。候选 余烬（Cinder）、铁斩波（IronWave）、重锤（Bludgeon） / 跳过。
- `260` 领取 Potion/BloodPotion。药水+鲜血药水（BloodPotion）。
- `261` 使用 鲜血药水（BloodPotion）。HP 93/112→112/112；药水−鲜血药水（BloodPotion）。
- `262` 领取 Gold/14。金币 13→27。
- `263` 走向 (2,8) Treasure。可达 (2,8) Treasure / (3,8) Treasure；金币 27→59。

### 第 24 层

所在坐标 [2, 8]。本层处理前后 HP 112/112 → 112/112，金币 59 → 59。

**局外行动**

- `264` 领取 Chest/PetrifiedToad。遗物+石化蟾蜍（PetrifiedToad）。
- `265` 走向 (3,9) Elite。可达 (1,9) Unknown / (3,9) Elite；药水+药水形状的石头（PotionShapedRock）。

### 第 25 层

所在坐标 [3, 9]。本层处理前后 HP 112/112 → 67/112，金币 59 → 92。

**残杀千足虫（DECIMILLIPEDE_ELITE）**（Elite），入场 112 HP，结算 67 HP。累计扣血 51，治疗 6，消耗药水 1 瓶，共 5 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/25.json)

**回合 1**　能量 3，格挡 0。手牌：究极打击（UltimateStrike）（1）、挑衅（Taunt）（1）、打击（StrikeIronclad）（1）、啄击（Peck）（1）、与我一战！（FightMe）（2）。
敌方：DecimillipedeSegmentFront 46/46 HP，Attack 7×1；DecimillipedeSegmentMiddle 52/52 HP，Attack 9×1；DecimillipedeSegmentBack 50/50 HP，MultiAttack 6×2。

- `266` 与我一战！（FightMe） → DecimillipedeSegmentMiddle[1]。DecimillipedeSegmentMiddle −10 HP，能量 3→1，Strength 0→3，DecimillipedeSegmentMiddle[1] Strength 0→1。
- `267` 使用 药水形状的石头（PotionShapedRock） → 目标 2。DecimillipedeSegmentBack −15 HP。
- `268` 究极打击（UltimateStrike） → DecimillipedeSegmentFront[0]。DecimillipedeSegmentFront −20 HP，能量 1→0。
- `269` 结束回合。玩家 −29 HP，能量 0→3，Weak 0→1，DecimillipedeSegmentFront[0] Strength 0→2。

**回合 2**　能量 3，格挡 0。手牌：打击（StrikeIronclad）+1（1）、防御（DefendIronclad）（1）、狱火（InfernoCard）+1（1）、挑衅（Taunt）（1）、破击（Break）（1）。
敌方：DecimillipedeSegmentFront 26/46 HP，MultiAttack 8×2；DecimillipedeSegmentMiddle 42/52 HP，Attack 8×1；DecimillipedeSegmentBack 35/50 HP，Attack 9×1。

- `270` 破击（Break） → DecimillipedeSegmentFront[0]。DecimillipedeSegmentFront −17 HP，能量 3→2，DecimillipedeSegmentFront[0] Vulnerable 0→5。
- `271` 挑衅（Taunt） → DecimillipedeSegmentBack[2]。格挡 0→6，能量 2→1，DecimillipedeSegmentBack[2] Vulnerable 0→1。
- `272` 打击（StrikeIronclad）+1 → DecimillipedeSegmentFront[0]。DecimillipedeSegmentFront −9 HP，能量 1→0，DecimillipedeSegmentFront[0] Strength 2→0，DecimillipedeSegmentFront[0] Vulnerable 5→0。
- `273` 结束回合。玩家 −11 HP，格挡 6→18，能量 0→3，Strength 3→4，Dexterity 0→1，DecimillipedeSegmentMiddle[1] Strength 1→3，DecimillipedeSegmentBack[2] Vulnerable 1→0。

**回合 3**　能量 3，格挡 18。手牌：惊逃（StampedeCard）（2）、进阶之灾（AscendersBane）（0）、凌虐（Mangle）（3）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）。
敌方：DecimillipedeSegmentMiddle 42/52 HP，MultiAttack 9×2；DecimillipedeSegmentBack 35/50 HP，Attack 7×1。

- `274` 惊逃（StampedeCard）。能量 3→1，Stampede 0→1。
- `275` 打击（StrikeIronclad） → DecimillipedeSegmentMiddle[1]。DecimillipedeSegmentMiddle −9 HP，能量 1→0。
- `276` 结束回合。DecimillipedeSegmentBack −18 HP，格挡 18→0，能量 0→3，Weak 1→0，DecimillipedeSegmentFront[0] HP 0→25，DecimillipedeSegmentBack[2] Strength 0→2。

**回合 4**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、啄击（Peck）（1）。
敌方：DecimillipedeSegmentFront 25/46 HP，Attack 9×1；DecimillipedeSegmentMiddle 33/52 HP，Attack 12×1；DecimillipedeSegmentBack 17/50 HP，MultiAttack 8×2。

- `277` 啄击（Peck） → DecimillipedeSegmentBack[2]。DecimillipedeSegmentBack −17 HP，能量 3→2，DecimillipedeSegmentBack[2] Strength 2→0。
- `278` 打击（StrikeIronclad） → DecimillipedeSegmentMiddle[1]。DecimillipedeSegmentMiddle −13 HP，能量 2→1。
- `279` 防御（DefendIronclad）。格挡 0→6，能量 1→0。
- `280` 结束回合。DecimillipedeSegmentMiddle −13 HP，玩家 −11 HP，格挡 6→0，能量 0→3，Weak 0→2。

**回合 5**　能量 3，格挡 0。手牌：究极打击（UltimateStrike）（1）、挑衅（Taunt）（1）、破击（Break）（1）、打击（StrikeIronclad）（1）、狱火（InfernoCard）+1（1）。
敌方：DecimillipedeSegmentFront 25/46 HP，Attack 7×1；DecimillipedeSegmentMiddle 7/52 HP，Attack 10×1。

- `281` 挑衅（Taunt） → DecimillipedeSegmentFront[0]。格挡 0→7，能量 3→2，DecimillipedeSegmentFront[0] Vulnerable 0→1。
- `282` 破击（Break） → DecimillipedeSegmentFront[0]。DecimillipedeSegmentFront −25 HP，能量 2→1，DecimillipedeSegmentFront[0] Vulnerable 1→0。
- `283` 究极打击（UltimateStrike） → DecimillipedeSegmentMiddle[1]。DecimillipedeSegmentMiddle −7 HP，治疗 +6，转入 Rewards，HP 67。

**局外行动**

- `284` 领取 Potion/ExplosiveAmpoule。药水+爆炸安瓿（ExplosiveAmpoule）。
- `285` 领取 CardPick。
- `286` 选择 跳过。候选 战栗（Tremble）、飞剑回旋镖（SwordBoomerang）、岩石铠甲（StoneArmor） / 跳过。
- `287` 领取 Relic/Chandelier。遗物+吊灯（Chandelier）。
- `288` 领取 Gold/33。金币 59→92。
- `289` 走向 (3,10) RestSite。可达 (3,10) RestSite。

### 第 26 层

所在坐标 [3, 10]。本层处理前后 HP 67/112 → 105/117，金币 92 → 92。

**局外行动**

- `290` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 67/112→105/117。
- `291` 走向 (3,11) Monster。可达 (3,11) Monster；药水+药水形状的石头（PotionShapedRock）。

### 第 27 层

所在坐标 [3, 11]。本层处理前后 HP 105/117 → 98/117，金币 92 → 105。

**熟睡派对（SLUMBERING_BEETLE_NORMAL）**（Normal），入场 105 HP，结算 98 HP。累计扣血 13，治疗 6，消耗药水 2 瓶，共 5 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/27.json)

**回合 1**　能量 3，格挡 0。手牌：啄击（Peck）（1）、进阶之灾（AscendersBane）（0）、打击（StrikeIronclad）+1（1）、究极打击（UltimateStrike）（1）、挑衅（Taunt）（1）。
敌方：盛碗虫（石）（BowlbugRock） 46/46 HP，Attack 16×1；盛碗虫（丝）（BowlbugSilk） 43/43 HP，Debuff；熟睡甲虫（SlumberingBeetle） 89/89 HP，Sleep。

- `292` 挑衅（Taunt） → 盛碗虫（石）（BowlbugRock）[0]。格挡 0→6，能量 3→2，盛碗虫（石）（BowlbugRock）[0] Vulnerable 0→1。
- `293` 啄击（Peck） → 盛碗虫（石）（BowlbugRock）[0]。BowlbugRock −9 HP，能量 2→1。
- `294` 究极打击（UltimateStrike） → 盛碗虫（石）（BowlbugRock）[0]。BowlbugRock −25 HP，能量 1→0。
- `295` 使用 药水形状的石头（PotionShapedRock） → 目标 0。BowlbugRock −12 HP。
- `296` 使用 爆炸安瓿（ExplosiveAmpoule）。BowlbugSilk −10 HP，熟睡甲虫（SlumberingBeetle）[2] 格挡 18→8。
- `297` 结束回合。格挡 6→0，能量 0→3，Weak 0→1，盛碗虫（石）（BowlbugRock）[0] Vulnerable 1→0，熟睡甲虫（SlumberingBeetle）[2] 格挡 8→18，熟睡甲虫（SlumberingBeetle）[2] Slumber 3→2。

**回合 2**　能量 3，格挡 0。手牌：挑衅（Taunt）（1）、防御（DefendIronclad）（1）、与我一战！（FightMe）（2）、破击（Break）（1）、狱火（InfernoCard）+1（1）。
敌方：盛碗虫（丝）（BowlbugSilk） 33/43 HP，MultiAttack 5×2；熟睡甲虫（SlumberingBeetle） 89/89 HP，Sleep。

- `298` 狱火（InfernoCard）+1。能量 3→2，Inferno 0→9。
- `299` 破击（Break） → 盛碗虫（丝）（BowlbugSilk）[1]。BowlbugSilk −15 HP，能量 2→1，盛碗虫（丝）（BowlbugSilk）[1] Vulnerable 0→5。
- `300` 挑衅（Taunt） → 熟睡甲虫（SlumberingBeetle）[2]。格挡 0→6，能量 1→0，熟睡甲虫（SlumberingBeetle）[2] Vulnerable 0→1。
- `301` 结束回合。BowlbugSilk −9 HP，玩家 −5 HP，格挡 6→18，能量 0→6，Weak 1→0，Strength 0→1，Dexterity 0→1，盛碗虫（丝）（BowlbugSilk）[1] Vulnerable 5→4，熟睡甲虫（SlumberingBeetle）[2] 格挡 18→8，熟睡甲虫（SlumberingBeetle）[2] Plating 18→17，熟睡甲虫（SlumberingBeetle）[2] Slumber 2→1，熟睡甲虫（SlumberingBeetle）[2] Vulnerable 1→0。

**回合 3**　能量 6，格挡 18。手牌：防御（DefendIronclad）（1）、打击（StrikeIronclad）（1）、凌虐（Mangle）（3）、打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）。
敌方：盛碗虫（丝）（BowlbugSilk） 9/43 HP，Debuff；熟睡甲虫（SlumberingBeetle） 89/89 HP，Sleep。

- `302` 打击（StrikeIronclad） → 熟睡甲虫（SlumberingBeetle）[2]。SlumberingBeetle −2 HP，能量 6→5，熟睡甲虫（SlumberingBeetle）[2] 格挡 8→0，熟睡甲虫（SlumberingBeetle）[2] Slumber 1→0。
- `303` 打击（StrikeIronclad） → 熟睡甲虫（SlumberingBeetle）[2]。SlumberingBeetle −10 HP，能量 5→4。
- `304` 凌虐（Mangle） → 熟睡甲虫（SlumberingBeetle）[2]。SlumberingBeetle −21 HP，格挡 18→22，能量 4→1，熟睡甲虫（SlumberingBeetle）[2] Strength 0→-10，熟睡甲虫（SlumberingBeetle）[2] ManglePower 0→10。
- `305` 打击（StrikeIronclad） → 盛碗虫（丝）（BowlbugSilk）[1]。BowlbugSilk −9 HP，能量 1→0。
- `306` 结束回合。SlumberingBeetle −9 HP，玩家 −1 HP，格挡 22→0，能量 0→3，盛碗虫（丝）（BowlbugSilk）[1] Vulnerable 4→3，熟睡甲虫（SlumberingBeetle）[2] Plating 17→0，熟睡甲虫（SlumberingBeetle）[2] Strength -10→0，熟睡甲虫（SlumberingBeetle）[2] ManglePower 10→0。

**回合 4**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、防御（DefendIronclad）（1）、惊逃（StampedeCard）（2）、打击（StrikeIronclad）（1）、打击（StrikeIronclad）+1（1）。
敌方：熟睡甲虫（SlumberingBeetle） 47/89 HP，Attack 18×1。

- `307` 防御（DefendIronclad）。格挡 0→6，能量 3→2。
- `308` 打击（StrikeIronclad）+1 → 熟睡甲虫（SlumberingBeetle）[2]。SlumberingBeetle −13 HP，能量 2→1。
- `309` 防御（DefendIronclad）。格挡 6→12，能量 1→0。
- `310` 结束回合。SlumberingBeetle −9 HP，玩家 −7 HP，格挡 12→0，能量 0→3，盛碗虫（丝）（BowlbugSilk）[1] Vulnerable 3→2，熟睡甲虫（SlumberingBeetle）[2] Strength 0→2。

**回合 5**　能量 3，格挡 0。手牌：与我一战！（FightMe）（2）、究极打击（UltimateStrike）（1）、凌虐（Mangle）（3）、打击（StrikeIronclad）（1）、挑衅（Taunt）（1）。
敌方：熟睡甲虫（SlumberingBeetle） 25/89 HP，Attack 20×1。

- `311` 究极打击（UltimateStrike） → 熟睡甲虫（SlumberingBeetle）[2]。SlumberingBeetle −18 HP，能量 3→2。
- `312` 打击（StrikeIronclad） → 熟睡甲虫（SlumberingBeetle）[2]。SlumberingBeetle −7 HP，治疗 +6，转入 Rewards，HP 98。

**局外行动**

- `313` 领取 CardPick。
- `314` 选择 预备打击（SetupStrikeCard）。候选 战栗（Tremble）、血墙（BloodWall）、预备打击（SetupStrikeCard） / 跳过；牌组+预备打击（SetupStrikeCard）。
- `315` 领取 Gold/13。金币 92→105。
- `316` 走向 (3,12) Elite。可达 (3,12) Elite；药水+药水形状的石头（PotionShapedRock）。

### 第 28 层

所在坐标 [3, 12]。本层处理前后 HP 98/117 → 31/117，金币 105 → 137。

**蜂群术士（ENTOMANCER_ELITE）**（Elite），入场 98 HP，结算 31 HP。累计扣血 73，治疗 6，消耗药水 1 瓶，共 6 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/28.json)

**回合 1**　能量 3，格挡 0。手牌：进阶之灾（AscendersBane）（0）、防御（DefendIronclad）（1）、挑衅（Taunt）（1）、啄击（Peck）（1）、打击（StrikeIronclad）+1（1）。
敌方：蜂群术士（Entomancer） 165/165 HP，MultiAttack 3×8。

- `317` 挑衅（Taunt） → 蜂群术士（Entomancer）[0]。格挡 0→6，能量 3→2，蜂群术士（Entomancer）[0] Vulnerable 0→1。
- `318` 打击（StrikeIronclad）+1 → 蜂群术士（Entomancer）[0]。Entomancer −18 HP，能量 2→1。
- `319` 啄击（Peck） → 蜂群术士（Entomancer）[0]。Entomancer −9 HP，能量 1→0。
- `320` 使用 药水形状的石头（PotionShapedRock） → 目标 0。Entomancer −15 HP。
- `321` 结束回合。玩家 −18 HP，格挡 6→0，能量 0→3，蜂群术士（Entomancer）[0] Vulnerable 1→0。

**回合 2**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、打击（StrikeIronclad）（1）、晕眩（Dazed）（0）、防御（DefendIronclad）（1）、挑衅（Taunt）（1）。
敌方：蜂群术士（Entomancer） 123/165 HP，Attack 20×1。

- `322` 挑衅（Taunt） → 蜂群术士（Entomancer）[0]。格挡 0→6，能量 3→2，蜂群术士（Entomancer）[0] Vulnerable 0→1。
- `323` 打击（StrikeIronclad） → 蜂群术士（Entomancer）[0]。Entomancer −13 HP，能量 2→1。
- `324` 打击（StrikeIronclad） → 蜂群术士（Entomancer）[0]。Entomancer −13 HP，能量 1→0。
- `325` 结束回合。玩家 −14 HP，格挡 6→18，能量 0→6，Strength 0→1，Dexterity 0→1，蜂群术士（Entomancer）[0] Vulnerable 1→0。

**回合 3**　能量 6，格挡 18。手牌：晕眩（Dazed）（0）、凌虐（Mangle）（3）、打击（StrikeIronclad）（1）、预备打击（SetupStrikeCard）（1）、晕眩（Dazed）（0）。
敌方：蜂群术士（Entomancer） 97/165 HP，Buff。

- `326` 预备打击（SetupStrikeCard） → 蜂群术士（Entomancer）[0]。Entomancer −11 HP，能量 6→5，Strength 1→4，SetupStrike 0→3。
- `327` 凌虐（Mangle） → 蜂群术士（Entomancer）[0]。Entomancer −24 HP，能量 5→2，蜂群术士（Entomancer）[0] Strength 0→-10，蜂群术士（Entomancer）[0] ManglePower 0→10。
- `328` 打击（StrikeIronclad） → 蜂群术士（Entomancer）[0]。Entomancer −13 HP，格挡 18→22，能量 2→1。
- `329` 结束回合。格挡 22→0，能量 1→3，Strength 4→1，SetupStrike 3→0，蜂群术士（Entomancer）[0] PersonalHive 1→2，蜂群术士（Entomancer）[0] Strength -10→1，蜂群术士（Entomancer）[0] ManglePower 10→0。

**回合 4**　能量 3，格挡 0。手牌：晕眩（Dazed）（0）、防御（DefendIronclad）（1）、惊逃（StampedeCard）（2）、晕眩（Dazed）（0）、晕眩（Dazed）（0）。
敌方：蜂群术士（Entomancer） 49/165 HP，MultiAttack 4×8。

- `330` 惊逃（StampedeCard）。能量 3→1，Stampede 0→1。
- `331` 防御（DefendIronclad）。格挡 0→6，能量 1→0。
- `332` 结束回合。玩家 −26 HP，格挡 6→0，能量 0→3。

**回合 5**　能量 3，格挡 0。手牌：究极打击（UltimateStrike）（1）、晕眩（Dazed）（0）、破击（Break）（1）、晕眩（Dazed）（0）、防御（DefendIronclad）（1）。
敌方：蜂群术士（Entomancer） 49/165 HP，Attack 21×1。

- `333` 破击（Break） → 蜂群术士（Entomancer）[0]。Entomancer −21 HP，能量 3→2，蜂群术士（Entomancer）[0] Vulnerable 0→5。
- `334` 究极打击（UltimateStrike） → 蜂群术士（Entomancer）[0]。Entomancer −27 HP，能量 2→1。
- `335` 防御（DefendIronclad）。格挡 0→6，能量 1→0。
- `336` 结束回合。玩家 −15 HP，格挡 6→0，能量 0→3，蜂群术士（Entomancer）[0] Vulnerable 5→4。

**回合 6**　能量 3，格挡 0。手牌：晕眩（Dazed）（0）、晕眩（Dazed）（0）、与我一战！（FightMe）（2）、狱火（InfernoCard）+1（1）、晕眩（Dazed）（0）。
敌方：蜂群术士（Entomancer） 1/165 HP，Buff。

- `337` 与我一战！（FightMe） → 蜂群术士（Entomancer）[0]。Entomancer −1 HP，治疗 +6，转入 Rewards，HP 31。

**局外行动**

- `338` 领取 CardPick。
- `339` 选择 预备打击（SetupStrikeCard）。候选 血墙（BloodWall）、预备打击（SetupStrikeCard）、破灭（Havoc） / 跳过；牌组+预备打击（SetupStrikeCard）。
- `340` 领取 Relic/LuckyFysh。遗物+招财异鱼（LuckyFysh）。
- `341` 领取 Potion/SwiftPotion。药水+迅捷药水（SwiftPotion）。
- `342` 领取 Gold/32。金币 105→137。
- `343` 走向 (4,13) Shop。可达 (4,13) Shop。

### 第 29 层

所在坐标 [4, 13]。本层处理前后 HP 31/117 → 31/117，金币 137 → 27。

**局外行动**

- `344` 商店删除 防御（DefendIronclad）。金币 137→37；牌组−防御（DefendIronclad）。
- `345` 购买 熔融之拳（MoltenFist）（25 金）。金币 37→27；牌组+熔融之拳（MoltenFist）。
- `346` 离开商店。
- `347` 走向 (4,14) RestSite。可达 (4,14) RestSite。

### 第 30 层

所在坐标 [4, 14]。本层处理前后 HP 31/117 → 71/122，金币 27 → 27。

**局外行动**

- `348` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 31/117→71/122。
- `349` 走向 (3,15) Boss。可达 (3,15) Boss；HP 71/122→96/122；药水+药水形状的石头（PotionShapedRock）。

### 第 31 层

所在坐标 [3, 15]。本层处理前后 HP 96/122 → 110/122，金币 27 → 117。

**无厌沙虫（THE_INSATIABLE_BOSS）**（Boss），入场 96 HP，结算 64 HP。累计扣血 38，治疗 6，消耗药水 2 瓶，共 6 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/31.json)

**Boss 入口构筑**

- HP 96/122，金币 27，牌组 20 张。
- 牌组：打击（StrikeIronclad） ×3、打击（StrikeIronclad）+1、防御（DefendIronclad） ×3、进阶之灾（AscendersBane）、挑衅（Taunt） ×2、啄击（Peck）、究极打击（UltimateStrike）、惊逃（StampedeCard）、凌虐（Mangle）、破击（Break）、与我一战！（FightMe）、狱火（InfernoCard）+1、预备打击（SetupStrikeCard） ×2、熔融之拳（MoltenFist）。
- 遗物：燃烧之血（BurningBlood）、石炉加湿器（StoneHumidifier）、打击木偶（StrikeDummy）、精致折扇（OrnamentalFan）、舵盘（CaptainsWheel）、缩放仪（Pantograph）、古老牙齿（ArchaicTooth）、闪亮口红（SparklingRouge）、石化蟾蜍（PetrifiedToad）、吊灯（Chandelier）、招财异鱼（LuckyFysh）。
- 药水：槽 0 迅捷药水（SwiftPotion）、槽 1 药水形状的石头（PotionShapedRock）。
- 局外携带的药水：槽 0 迅捷药水（SwiftPotion）。

**回合 1**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、防御（DefendIronclad）（1）、预备打击（SetupStrikeCard）（1）、熔融之拳（MoltenFist）（1）、防御（DefendIronclad）（1）。
敌方：无厌沙虫（TheInsatiable） 341/341 HP，Buff。

- `350` 使用 迅捷药水（SwiftPotion）。入手 打击（StrikeIronclad），入手 防御（DefendIronclad），入手 预备打击（SetupStrikeCard）。
- `351` 预备打击（SetupStrikeCard） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −10 HP，能量 3→2，SetupStrike 0→3，Strength 0→3。
- `352` 预备打击（SetupStrikeCard） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −13 HP，能量 2→1，SetupStrike 3→6，Strength 3→6。
- `353` 熔融之拳（MoltenFist） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −16 HP，格挡 0→4，能量 1→0。
- `354` 使用 药水形状的石头（PotionShapedRock） → 目标 0。TheInsatiable −15 HP。
- `355` 结束回合。格挡 4→0，能量 0→3，SetupStrike 6→0，Strength 6→0，无厌沙虫（TheInsatiable）[0] Sandpit 0→4。

**回合 2**　能量 3，格挡 0。手牌：狂乱逃离（FranticEscape）（1）、挑衅（Taunt）（1）、狱火（InfernoCard）+1（1）、进阶之灾（AscendersBane）（0）、破击（Break）（1）。
敌方：无厌沙虫（TheInsatiable） 287/341 HP，MultiAttack 9×2。

- `356` 破击（Break） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −20 HP，能量 3→2，无厌沙虫（TheInsatiable）[0] Vulnerable 0→5。
- `357` 狱火（InfernoCard）+1。能量 2→1，Inferno 0→9。
- `358` 挑衅（Taunt） → 无厌沙虫（TheInsatiable）[0]。格挡 0→6，能量 1→0，无厌沙虫（TheInsatiable）[0] Vulnerable 5→6。
- `359` 结束回合。TheInsatiable −9 HP，玩家 −13 HP，格挡 6→18，能量 0→6，Strength 0→1，Dexterity 0→1，无厌沙虫（TheInsatiable）[0] Sandpit 4→3，无厌沙虫（TheInsatiable）[0] Vulnerable 6→5。

**回合 3**　能量 6，格挡 18。手牌：打击（StrikeIronclad）（1）、与我一战！（FightMe）（2）、狂乱逃离（FranticEscape）（1）、啄击（Peck）（1）、挑衅（Taunt）（1）。
敌方：无厌沙虫（TheInsatiable） 258/341 HP，Attack 31×1。

- `360` 与我一战！（FightMe） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −18 HP，能量 6→4，Strength 1→4，无厌沙虫（TheInsatiable）[0] Strength 0→1。
- `361` 狂乱逃离（FranticEscape）。能量 4→3，无厌沙虫（TheInsatiable）[0] Sandpit 3→4。
- `362` 挑衅（Taunt） → 无厌沙虫（TheInsatiable）[0]。格挡 18→25，能量 3→2，无厌沙虫（TheInsatiable）[0] Vulnerable 5→6。
- `363` 啄击（Peck） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −27 HP，能量 2→1。
- `364` 打击（StrikeIronclad） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −19 HP，格挡 25→29，能量 1→0。
- `365` 结束回合。TheInsatiable −9 HP，玩家 −4 HP，格挡 29→0，能量 0→3，无厌沙虫（TheInsatiable）[0] Sandpit 4→3，无厌沙虫（TheInsatiable）[0] Vulnerable 6→5。

**回合 4**　能量 3，格挡 0。手牌：打击（StrikeIronclad）+1（1）、究极打击（UltimateStrike）（1）、狂乱逃离（FranticEscape）（1）、惊逃（StampedeCard）（2）、凌虐（Mangle）（3）。
敌方：无厌沙虫（TheInsatiable） 185/341 HP，Buff。

- `366` 惊逃（StampedeCard）。能量 3→1，Stampede 0→1。
- `367` 究极打击（UltimateStrike） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −31 HP，能量 1→0。
- `368` 结束回合。TheInsatiable −45 HP，玩家 −1 HP，能量 0→3，无厌沙虫（TheInsatiable）[0] Sandpit 3→2，无厌沙虫（TheInsatiable）[0] Vulnerable 5→4，无厌沙虫（TheInsatiable）[0] Strength 1→4。

**回合 5**　能量 3，格挡 0。手牌：狂乱逃离（FranticEscape）（1）、防御（DefendIronclad）（1）、破击（Break）（1）、挑衅（Taunt）（1）、打击（StrikeIronclad）+1（1）。
敌方：无厌沙虫（TheInsatiable） 109/341 HP，MultiAttack 13×2。

- `369` 破击（Break） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −36 HP，能量 3→2，无厌沙虫（TheInsatiable）[0] Vulnerable 4→9。
- `370` 挑衅（Taunt） → 无厌沙虫（TheInsatiable）[0]。格挡 0→7，能量 2→1，无厌沙虫（TheInsatiable）[0] Vulnerable 9→10。
- `371` 打击（StrikeIronclad）+1 → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −24 HP，能量 1→0。
- `372` 结束回合。TheInsatiable −9 HP，玩家 −20 HP，格挡 7→0，能量 0→3，无厌沙虫（TheInsatiable）[0] Sandpit 2→1，无厌沙虫（TheInsatiable）[0] Vulnerable 10→9。

**回合 6**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（1）、狂乱逃离（FranticEscape）（1）、打击（StrikeIronclad）（1）、狂乱逃离（FranticEscape）（1）、啄击（Peck）（1）。
敌方：无厌沙虫（TheInsatiable） 40/341 HP，MultiAttack 13×2。

- `373` 啄击（Peck） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −27 HP，能量 3→2。
- `374` 打击（StrikeIronclad） → 无厌沙虫（TheInsatiable）[0]。TheInsatiable −13 HP，治疗 +6，转入 Rewards，HP 64。

**局外行动**

- `375` 领取 CardPick。
- `376` 选择 绯红披风（CrimsonMantle）。候选 黑暗之拥（DarkEmbraceCard）、绯红披风（CrimsonMantle）、烙印（Brand） / 跳过；金币 27→42；牌组+绯红披风（CrimsonMantle）。
- `377` 领取 Potion/SwiftPotion。药水+迅捷药水（SwiftPotion）。
- `378` 领取 Gold/75。HP 64/122→110/122；金币 42→117。
- `379` 选择 十字弓（Crossbow）。候选 十字弓（Crossbow）、战锤（WarHammer）、利爪（Claws）；遗物+十字弓（Crossbow）。

**第 2 幕结束时的构筑**

- HP 110/122，金币 117，牌组 21 张。
- 牌组：打击（StrikeIronclad） ×3、打击（StrikeIronclad）+1、防御（DefendIronclad） ×3、进阶之灾（AscendersBane）、挑衅（Taunt） ×2、啄击（Peck）、究极打击（UltimateStrike）、惊逃（StampedeCard）、凌虐（Mangle）、破击（Break）、与我一战！（FightMe）、狱火（InfernoCard）+1、预备打击（SetupStrikeCard） ×2、熔融之拳（MoltenFist）、绯红披风（CrimsonMantle）。
- 遗物：燃烧之血（BurningBlood）、石炉加湿器（StoneHumidifier）、打击木偶（StrikeDummy）、精致折扇（OrnamentalFan）、舵盘（CaptainsWheel）、缩放仪（Pantograph）、古老牙齿（ArchaicTooth）、闪亮口红（SparklingRouge）、石化蟾蜍（PetrifiedToad）、吊灯（Chandelier）、招财异鱼（LuckyFysh）、十字弓（Crossbow）。
- 药水：槽 0 迅捷药水（SwiftPotion）。

## 第 3 幕

### 第 31 层 · 幕入口

所在坐标 起点。本层处理前后 HP 110/122 → 110/122，金币 117 → 117。

**局外行动**

- `380` 走向 (6,1) Monster。可达 (1,1) Monster / (6,1) Monster；药水+药水形状的石头（PotionShapedRock）。

### 第 32 层

所在坐标 [6, 1]。本层处理前后 HP 110/122 → 109/118，金币 117 → 142。

**咬人卷轴（SCROLLS_OF_BITING_WEAK）**（Weak），入场 110 HP，结算 109 HP。累计扣血 7，治疗 6，消耗药水 2 瓶，共 3 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/32.json)

**回合 1**　能量 3，格挡 0。手牌：啄击（Peck）（1）、挑衅（Taunt）（1）、预备打击（SetupStrikeCard）（1）、打击（StrikeIronclad）（1）、熔融之拳（MoltenFist）（1）、重锤（Bludgeon）（0）。
敌方：咬人卷轴（ScrollOfBiting） 38/38 HP，Buff；咬人卷轴（ScrollOfBiting） 35/35 HP，Attack 16×1；咬人卷轴（ScrollOfBiting） 34/34 HP，MultiAttack 6×2。

- `381` 挑衅（Taunt） → 咬人卷轴（ScrollOfBiting）[1]。格挡 0→6，能量 3→2，咬人卷轴（ScrollOfBiting）[1] Vulnerable 0→1。
- `382` 重锤（Bludgeon） → 咬人卷轴（ScrollOfBiting）[1]。ScrollOfBiting −35 HP。
- `383` 预备打击（SetupStrikeCard） → 咬人卷轴（ScrollOfBiting）[2]。ScrollOfBiting −10 HP，能量 2→1，SetupStrike 0→3，Strength 0→3。
- `384` 啄击（Peck） → 咬人卷轴（ScrollOfBiting）[0]。ScrollOfBiting −15 HP，格挡 6→10，能量 1→0。
- `385` 使用 药水形状的石头（PotionShapedRock） → 目标 2。ScrollOfBiting −15 HP。
- `386` 使用 迅捷药水（SwiftPotion）。入手 打击（StrikeIronclad） ×2，入手 狱火（InfernoCard）+1。
- `387` 结束回合。玩家 −2 HP，格挡 10→0，能量 0→3，SetupStrike 3→0，Strength 3→0，咬人卷轴（ScrollOfBiting）[0] Strength 0→2，咬人卷轴（ScrollOfBiting）[1] Vulnerable 1→0。

**回合 2**　能量 3，格挡 0。手牌：预备打击（SetupStrikeCard）（1）、挑衅（Taunt）（1）、与我一战！（FightMe）（2）、防御（DefendIronclad）（1）、进阶之灾（AscendersBane）（0）、拆卸（Dismantle）（0）。
敌方：咬人卷轴（ScrollOfBiting） 23/38 HP，MultiAttack 8×2；咬人卷轴（ScrollOfBiting） 9/34 HP，Attack 16×1。

- `388` 拆卸（Dismantle） → 咬人卷轴（ScrollOfBiting）[2]。ScrollOfBiting −8 HP。
- `389` 预备打击（SetupStrikeCard） → 咬人卷轴（ScrollOfBiting）[2]。ScrollOfBiting −1 HP，能量 3→2，SetupStrike 0→3，Strength 0→3。
- `390` 挑衅（Taunt） → 咬人卷轴（ScrollOfBiting）[0]。格挡 0→6，能量 2→1，咬人卷轴（ScrollOfBiting）[0] Vulnerable 0→1。
- `391` 防御（DefendIronclad）。格挡 6→11，能量 1→0。
- `392` 结束回合。玩家 −5 HP，格挡 11→18，能量 0→6，SetupStrike 3→0，Strength 3→1，Dexterity 0→1，咬人卷轴（ScrollOfBiting）[0] Vulnerable 1→0。

**回合 3**　能量 6，格挡 18。手牌：惊逃（StampedeCard）（2）、绯红披风（CrimsonMantle）（1）、防御（DefendIronclad）（1）、打击（StrikeIronclad）+1（1）、破击（Break）（1）、全身撞击（BodySlam）（0）。
敌方：咬人卷轴（ScrollOfBiting） 23/38 HP，Attack 18×1。

- `393` 惊逃（StampedeCard）。能量 6→4，Stampede 0→1。
- `394` 全身撞击（BodySlam） → 咬人卷轴（ScrollOfBiting）[0]。ScrollOfBiting −19 HP。
- `395` 防御（DefendIronclad）。格挡 18→24，能量 4→3。
- `396` 破击（Break） → 咬人卷轴（ScrollOfBiting）[0]。ScrollOfBiting −4 HP，治疗 +6，转入 Rewards，HP 109。

**局外行动**

- `397` 领取 Potion/EnergyPotion。药水+能量药水（EnergyPotion）。
- `398` 领取 CardPick。
- `399` 选择 彼岸咆哮（HowlFromBeyond）。候选 全身撞击（BodySlam）+1、彼岸咆哮（HowlFromBeyond）、完美打击（PerfectedStrike）+1 / 跳过；金币 117→132；牌组+彼岸咆哮（HowlFromBeyond）。
- `400` 领取 Gold/10。金币 132→142。
- `401` 走向 (6,2) Unknown。可达 (6,2) Unknown。

### 第 33 层

所在坐标 [6, 2]。本层处理前后 HP 109/118 → 109/118，金币 142 → 1。

**局外行动**

- `402` 购买 锚？？？（FakeAnchor）（50 金）。金币 142→92；遗物+锚？？？（FakeAnchor）。
- `403` 购买 异蛇之眼？？？（FakeSneckoEye）（48 金）。金币 92→44；遗物+异蛇之眼？？？（FakeSneckoEye）。
- `404` 购买 打击木偶？？？（FakeStrikeDummy）（43 金）。金币 44→1；遗物+打击木偶？？？（FakeStrikeDummy）。
- `405` 离开商店。
- `406` 走向 (6,3) Unknown。可达 (6,3) Unknown；药水+药水形状的石头（PotionShapedRock）。

### 第 34 层

所在坐标 [6, 3]。本层处理前后 HP 109/118 → 111/118，金币 1 → 29。

**高塔炮手（TURRET_OPERATOR_WEAK）**（Weak），入场 109 HP，结算 111 HP。累计扣血 4，治疗 6，消耗药水 2 瓶，共 2 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/34.json)

**回合 1**　能量 3，格挡 4。手牌：挑衅（Taunt）（1）、进阶之灾（AscendersBane）（0）、防御（DefendIronclad）（0）、打击（StrikeIronclad）（3）、防御（DefendIronclad）（1）、上勾拳（Uppercut）（0）。
敌方：活体盾（LivingShield） 65/65 HP，Attack 6×1；高塔炮手（TurretOperator） 51/51 HP，MultiAttack 4×5。

- `407` 挑衅（Taunt） → 活体盾（LivingShield）[0]。格挡 4→10，能量 3→2，活体盾（LivingShield）[0] Vulnerable 0→1。
- `408` 上勾拳（Uppercut） → 活体盾（LivingShield）[0]。LivingShield −19 HP，活体盾（LivingShield）[0] Vulnerable 1→2，活体盾（LivingShield）[0] Weak 0→1。
- `409` 使用 药水形状的石头（PotionShapedRock） → 目标 0。LivingShield −15 HP。
- `410` 使用 能量药水（EnergyPotion）。能量 2→4。
- `411` 防御（DefendIronclad）。格挡 10→15。
- `412` 防御（DefendIronclad）。格挡 15→20，能量 4→3。
- `413` 打击（StrikeIronclad） → 活体盾（LivingShield）[0]。LivingShield −15 HP，能量 3→0。
- `414` 结束回合。玩家 −4 HP，格挡 20→0，能量 0→3，活体盾（LivingShield）[0] Vulnerable 2→1，活体盾（LivingShield）[0] Weak 1→0。

**回合 2**　能量 3，格挡 0。手牌：打击（StrikeIronclad）（0）、打击（StrikeIronclad）（0）、啄击（Peck）（0）、究极打击（UltimateStrike）（2）、预备打击（SetupStrikeCard）（0）、剑柄打击（PommelStrike）（0）。
敌方：活体盾（LivingShield） 16/65 HP，Attack 6×1；高塔炮手（TurretOperator） 51/51 HP，MultiAttack 4×5。

- `415` 预备打击（SetupStrikeCard） → 活体盾（LivingShield）[0]。LivingShield −16 HP，SetupStrike 0→3，Strength 0→3。
- `416` 啄击（Peck） → 高塔炮手（TurretOperator）[1]。高塔炮手（TurretOperator）[1] 格挡 25→10。
- `417` 究极打击（UltimateStrike） → 高塔炮手（TurretOperator）[1]。TurretOperator −11 HP，格挡 0→4，能量 3→1，高塔炮手（TurretOperator）[1] 格挡 10→0。
- `418` 剑柄打击（PommelStrike） → 高塔炮手（TurretOperator）[1]。TurretOperator −16 HP，入手 彼岸咆哮（HowlFromBeyond）。
- `419` 打击（StrikeIronclad） → 高塔炮手（TurretOperator）[1]。TurretOperator −13 HP。
- `420` 打击（StrikeIronclad） → 高塔炮手（TurretOperator）[1]。TurretOperator −11 HP，治疗 +6，转入 Rewards，HP 111。

**局外行动**

- `421` 领取 CardPick。
- `422` 选择 挑衅（Taunt）。候选 挑衅（Taunt）、愤怒（Anger）、破灭（Havoc） / 跳过；金币 1→16；牌组+挑衅（Taunt）。
- `423` 领取 Gold/13。金币 16→29。
- `424` 走向 (6,4) Monster。可达 (6,4) Monster；药水+药水形状的石头（PotionShapedRock）。

### 第 35 层

所在坐标 [6, 4]。本层处理前后 HP 111/118 → 98/118，金币 29 → 57。

**失落与遗忘之物（THE_LOST_AND_FORGOTTEN_NORMAL）**（Normal），入场 111 HP，结算 98 HP。累计扣血 19，治疗 6，消耗药水 1 瓶，共 4 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/35.json)

**回合 1**　能量 3，格挡 4。手牌：打击（StrikeIronclad）（1）、预备打击（SetupStrikeCard）（1）、防御（DefendIronclad）（2）、打击（StrikeIronclad）+1（1）、究极打击（UltimateStrike）（0）、彼岸咆哮（HowlFromBeyond）（0）。
敌方：失落之物（TheLost） 99/99 HP，Debuff；遗忘之物（TheForgotten） 111/111 HP，Debuff。

- `425` 彼岸咆哮（HowlFromBeyond）。TheLost −18 HP，TheForgotten −18 HP。
- `426` 预备打击（SetupStrikeCard） → 失落之物（TheLost）[0]。TheLost −11 HP，能量 3→2，SetupStrike 0→3，Strength 0→3。
- `427` 究极打击（UltimateStrike） → 遗忘之物（TheForgotten）[1]。TheForgotten −21 HP，格挡 4→8。
- `428` 使用 药水形状的石头（PotionShapedRock） → 目标 0。TheLost −15 HP。
- `429` 打击（StrikeIronclad）+1 → 遗忘之物（TheForgotten）[1]。TheForgotten −16 HP，能量 2→1。
- `430` 打击（StrikeIronclad） → 失落之物（TheLost）[0]。TheLost −13 HP，能量 1→0。
- `431` 结束回合。格挡 8→0，能量 0→3，SetupStrike 3→0，Strength 3→-2，Dexterity 0→-2，失落之物（TheLost）[0] Strength 0→2，遗忘之物（TheForgotten）[1] 格挡 0→8，遗忘之物（TheForgotten）[1] Dexterity 0→2。

**回合 2**　能量 3，格挡 0。手牌：彼岸咆哮（HowlFromBeyond）（3）、熔融之拳（MoltenFist）（1）、惊逃（StampedeCard）（0）、啄击（Peck）（3）、打击（StrikeIronclad）（0）、剑柄打击（PommelStrike）（0）。
敌方：失落之物（TheLost） 42/99 HP，MultiAttack 7×2；遗忘之物（TheForgotten） 56/111 HP，Attack 17×1。

- `432` 惊逃（StampedeCard）。Stampede 0→1。
- `433` 剑柄打击（PommelStrike） → 失落之物（TheLost）[0]。TheLost −11 HP，入手 凌虐（Mangle）。
- `434` 熔融之拳（MoltenFist） → 失落之物（TheLost）[0]。TheLost −8 HP，能量 3→2。
- `435` 打击（StrikeIronclad） → 失落之物（TheLost）[0]。TheLost −8 HP，格挡 0→4。
- `436` 结束回合。TheForgotten −10 HP，玩家 −17 HP，格挡 4→18，能量 2→6，Strength -2→-1，Dexterity -2→-1，遗忘之物（TheForgotten）[1] 格挡 8→0。

**回合 3**　能量 6，格挡 18。手牌：绯红披风（CrimsonMantle）（1）、破击（Break）（2）、进阶之灾（AscendersBane）（0）、防御（DefendIronclad）（0）、狱火（InfernoCard）+1（1）、剑柄打击（PommelStrike）（0）。
敌方：失落之物（TheLost） 15/99 HP，Debuff；遗忘之物（TheForgotten） 46/111 HP，Debuff。

- `437` 绯红披风（CrimsonMantle）。能量 6→5，CrimsonMantle 0→7。
- `438` 狱火（InfernoCard）+1。能量 5→4，Inferno 0→9。
- `439` 剑柄打击（PommelStrike） → 失落之物（TheLost）[0]。TheLost −12 HP，入手 挑衅（Taunt）。
- `440` 破击（Break） → 遗忘之物（TheForgotten）[1]。TheForgotten −19 HP，能量 4→2，遗忘之物（TheForgotten）[1] Vulnerable 0→5。
- `441` 挑衅（Taunt） → 失落之物（TheLost）[0]。格挡 18→23，能量 2→0，失落之物（TheLost）[0] Vulnerable 0→1。
- `442` 防御（DefendIronclad）。格挡 23→27。
- `443` 结束回合。TheLost −3 HP，TheForgotten −8 HP，玩家 −2 HP，格挡 27→7，能量 0→3，Strength -1→1，Dexterity -1→-3，失落之物（TheLost）[0] PossessStrength 1→0，失落之物（TheLost）[0] Strength 2→4，失落之物（TheLost）[0] Vulnerable 1→0，遗忘之物（TheForgotten）[1] Dexterity 2→4，遗忘之物（TheForgotten）[1] Vulnerable 5→4。

**回合 4**　能量 3，格挡 7。手牌：打击（StrikeIronclad）（0）、防御（DefendIronclad）（1）、挑衅（Taunt）（2）、挑衅（Taunt）（2）、预备打击（SetupStrikeCard）（1）、预备打击（SetupStrikeCard）（0）。
敌方：遗忘之物（TheForgotten） 19/111 HP，Attack 19×1。

- `444` 预备打击（SetupStrikeCard） → 遗忘之物（TheForgotten）[1]。TheForgotten −18 HP，Strength 1→4，SetupStrike 0→3。
- `445` 打击（StrikeIronclad） → 遗忘之物（TheForgotten）[1]。TheForgotten −1 HP，治疗 +6，转入 Rewards，HP 98。

**局外行动**

- `446` 领取 CardPick。
- `447` 选择 挑衅（Taunt）+1。候选 铁斩波（IronWave）、挑衅（Taunt）+1、双重打击（TwinStrike）+1 / 跳过；金币 29→44；牌组+挑衅（Taunt）+1。
- `448` 领取 Gold/13。金币 44→57。
- `449` 走向 (6,5) Monster。可达 (6,5) Monster；药水+药水形状的石头（PotionShapedRock）。

### 第 36 层

所在坐标 [6, 5]。本层处理前后 HP 98/118 → 86/118，金币 57 → 68。

**组装师（FABRICATOR_NORMAL）**（Normal），入场 98 HP，结算 86 HP。累计扣血 18，治疗 6，消耗药水 1 瓶，共 5 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/36.json)

**回合 1**　能量 3，格挡 4。手牌：预备打击（SetupStrikeCard）（1）、挑衅（Taunt）（3）、挑衅（Taunt）（2）、绯红披风（CrimsonMantle）（3）、彼岸咆哮（HowlFromBeyond）（3）、双重打击（TwinStrike）（0）。
敌方：组装师（Fabricator） 155/155 HP，Summon。

- `450` 绯红披风（CrimsonMantle）。能量 3→0，CrimsonMantle 0→7。
- `451` 双重打击（TwinStrike） → 组装师（Fabricator）[0]。Fabricator −18 HP。
- `452` 使用 药水形状的石头（PotionShapedRock） → 目标 0。Fabricator −15 HP。
- `453` 结束回合。玩家 −1 HP，格挡 4→7，能量 0→3，敌方槽 0 出现 噪音机器人（Noisebot）[0]（21 HP），敌方槽 1 出现 戳刺机器人（Stabbot）[1]（19 HP），敌方槽 2 出现 组装师（Fabricator）[2]（122 HP）。

**回合 2**　能量 3，格挡 7。手牌：挑衅（Taunt）（2）、究极打击（UltimateStrike）（1）、与我一战！（FightMe）（3）、预备打击（SetupStrikeCard）（0）、防御（DefendIronclad）（3）、怨恨（Spite）（0）。
敌方：噪音机器人（Noisebot） 21/21 HP，StatusCard；戳刺机器人（Stabbot） 19/19 HP，Attack 12×1；组装师（Fabricator） 122/155 HP，Summon。

- `454` 与我一战！（FightMe） → 组装师（Fabricator）[2]。Fabricator −10 HP，能量 3→0，Strength 0→3，组装师（Fabricator）[2] Strength 0→1。
- `455` 预备打击（SetupStrikeCard） → 噪音机器人（Noisebot）[0]。Noisebot −14 HP，Strength 3→6，SetupStrike 0→3。
- `456` 怨恨（Spite） → 噪音机器人（Noisebot）[0]。Noisebot −7 HP，格挡 7→11。
- `457` 结束回合。玩家 −2 HP，格挡 11→25，能量 0→6，Strength 6→4，SetupStrike 3→0，Frail 0→1，Dexterity 0→1，敌方槽 1 出现 噪音机器人（Noisebot）[1]（22 HP），敌方槽 2 出现 戳刺机器人（Stabbot）[2]（19 HP），敌方槽 3 出现 组装师（Fabricator）[3]（112 HP），敌方槽 4 出现 戳刺机器人（Stabbot）[4]（20 HP）。

**回合 3**　能量 6，格挡 25。手牌：打击（StrikeIronclad）+1（3）、狱火（InfernoCard）+1（0）、进阶之灾（AscendersBane）（0）、打击（StrikeIronclad）（1）、熔融之拳（MoltenFist）（3）、灰烬打击（AshenStrike）（0）。
敌方：噪音机器人（Noisebot） 22/22 HP，StatusCard；戳刺机器人（Stabbot） 19/19 HP，Attack 12×1；组装师（Fabricator） 112/155 HP，Attack 14×1；戳刺机器人（Stabbot） 20/20 HP，Attack 12×1。

- `458` 狱火（InfernoCard）+1。Inferno 0→9。
- `459` 打击（StrikeIronclad） → 组装师（Fabricator）[3]。Fabricator −14 HP，能量 6→5。
- `460` 灰烬打击（AshenStrike） → 组装师（Fabricator）[3]。Fabricator −14 HP。
- `461` 熔融之拳（MoltenFist） → 组装师（Fabricator）[3]。Fabricator −14 HP，格挡 25→29，能量 5→2。
- `462` 结束回合。Noisebot −18 HP，Stabbot −36 HP，Fabricator −18 HP，玩家 −11 HP，格挡 29→7，能量 2→3，Frail 1→2。

**回合 4**　能量 3，格挡 7。手牌：防御（DefendIronclad）（2）、惊逃（StampedeCard）（1）、打击（StrikeIronclad）（3）、凌虐（Mangle）（3）、晕眩（Dazed）（0）、御血术（Hemokinesis）（0）。
敌方：噪音机器人（Noisebot） 4/22 HP，StatusCard；戳刺机器人（Stabbot） 1/19 HP，Attack 12×1；组装师（Fabricator） 52/155 HP，Attack 14×1；戳刺机器人（Stabbot） 2/20 HP，Attack 12×1。

- `463` 凌虐（Mangle） → 组装师（Fabricator）[3]。Fabricator −24 HP，能量 3→0，组装师（Fabricator）[3] Strength 1→-9，组装师（Fabricator）[3] ManglePower 0→10。
- `464` 御血术（Hemokinesis） → 戳刺机器人（Stabbot）[4]。Noisebot −4 HP，Stabbot −3 HP，Fabricator −9 HP，玩家 −2 HP。
- `465` 结束回合。Fabricator −18 HP，玩家 −2 HP，能量 0→3，Frail 2→1，组装师（Fabricator）[3] Strength -9→1，组装师（Fabricator）[3] ManglePower 10→0。

**回合 5**　能量 3，格挡 7。手牌：打击（StrikeIronclad）（1）、防御（DefendIronclad）（3）、啄击（Peck）（1）、挑衅（Taunt）+1（0）、破击（Break）（3）、凌虐（Mangle）（0）。
敌方：组装师（Fabricator） 1/155 HP，Summon。

- `466` 挑衅（Taunt）+1 → 组装师（Fabricator）[3]。格挡 7→13，组装师（Fabricator）[3] Vulnerable 0→2。
- `467` 打击（StrikeIronclad） → 组装师（Fabricator）[3]。Fabricator −1 HP，治疗 +6，转入 Rewards，HP 86。

**局外行动**

- `468` 跳过 CardPick。原局未打开；另行从同一物理历史领取后显示 全身撞击（BodySlam）+1、铁斩波（IronWave）、武装（Armaments）+1。
- `469` 领取 Potion/FirePotion。药水+火焰药水（FirePotion）。
- `470` 丢弃 火焰药水（FirePotion）。药水−火焰药水（FirePotion）。
- `471` 领取 Gold/11。金币 57→68。
- `472` 走向 (6,6) Elite。可达 (6,6) Elite；药水+药水形状的石头（PotionShapedRock）。

### 第 37 层

所在坐标 [6, 6]。本层处理前后 HP 86/118 → 72/118，金币 68 → 110。

**灵魂枢纽（SOUL_NEXUS_ELITE）**（Elite），入场 86 HP，结算 72 HP。累计扣血 20，治疗 6，消耗药水 1 瓶，共 4 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/37.json)

**回合 1**　能量 3，格挡 4。手牌：破击（Break）（2）、彼岸咆哮（HowlFromBeyond）（0）、挑衅（Taunt）（1）、啄击（Peck）（0）、绯红披风（CrimsonMantle）（1）、凌虐（Mangle）（0）。
敌方：灵魂枢纽（SoulNexus） 254/254 HP，Attack 31×1。

- `473` 使用 药水形状的石头（PotionShapedRock） → 目标 0。SoulNexus −15 HP。
- `474` 挑衅（Taunt） → 灵魂枢纽（SoulNexus）[0]。格挡 4→10，能量 3→2，灵魂枢纽（SoulNexus）[0] Vulnerable 0→1。
- `475` 凌虐（Mangle） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −30 HP，灵魂枢纽（SoulNexus）[0] Strength 0→-10，灵魂枢纽（SoulNexus）[0] ManglePower 0→10。
- `476` 破击（Break） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −30 HP，能量 2→0，灵魂枢纽（SoulNexus）[0] Vulnerable 1→6。
- `477` 啄击（Peck） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −9 HP，格挡 10→14。
- `478` 彼岸咆哮（HowlFromBeyond）。SoulNexus −27 HP。
- `479` 结束回合。玩家 −7 HP，格挡 14→0，能量 0→3，灵魂枢纽（SoulNexus）[0] Vulnerable 6→5，灵魂枢纽（SoulNexus）[0] Strength -10→0，灵魂枢纽（SoulNexus）[0] ManglePower 10→0。

**回合 2**　能量 3，格挡 0。手牌：究极打击（UltimateStrike）（3）、挑衅（Taunt）+1（1）、防御（DefendIronclad）（2）、熔融之拳（MoltenFist）（1）、与我一战！（FightMe）（3）、重锤（Bludgeon）（0）。
敌方：灵魂枢纽（SoulNexus） 143/254 HP，Attack 19×1。

- `480` 重锤（Bludgeon） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −48 HP。
- `481` 挑衅（Taunt）+1 → 灵魂枢纽（SoulNexus）[0]。格挡 0→7，能量 3→2，灵魂枢纽（SoulNexus）[0] Vulnerable 5→7。
- `482` 熔融之拳（MoltenFist） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −15 HP，能量 2→1，灵魂枢纽（SoulNexus）[0] Vulnerable 7→14。
- `483` 结束回合。玩家 −12 HP，格挡 7→18，能量 1→6，Vulnerable 0→2，Weak 0→2，Strength 0→1，Dexterity 0→1，灵魂枢纽（SoulNexus）[0] Vulnerable 14→13。

**回合 3**　能量 6，格挡 18。手牌：打击（StrikeIronclad）（2）、打击（StrikeIronclad）（2）、预备打击（SetupStrikeCard）（2）、凌虐（Mangle）（3）、狱火（InfernoCard）+1（1）、暴走（Rampage）（0）。
敌方：灵魂枢纽（SoulNexus） 80/254 HP，MultiAttack 10×4。

- `484` 预备打击（SetupStrikeCard） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −13 HP，能量 6→4，Strength 1→4，SetupStrike 0→3。
- `485` 凌虐（Mangle） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −27 HP，能量 4→1，灵魂枢纽（SoulNexus）[0] Strength 0→-10，灵魂枢纽（SoulNexus）[0] ManglePower 0→10。
- `486` 暴走（Rampage） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −15 HP，格挡 18→22。
- `487` 狱火（InfernoCard）+1。能量 1→0，Inferno 0→9。
- `488` 结束回合。SoulNexus −9 HP，玩家 −1 HP，格挡 22→0，能量 0→3，Vulnerable 2→1，Weak 2→1，Strength 4→1，SetupStrike 3→0，灵魂枢纽（SoulNexus）[0] Vulnerable 13→12，灵魂枢纽（SoulNexus）[0] Strength -10→0，灵魂枢纽（SoulNexus）[0] ManglePower 10→0。

**回合 4**　能量 3，格挡 0。手牌：进阶之灾（AscendersBane）（0）、挑衅（Taunt）（3）、防御（DefendIronclad）（0）、挑衅（Taunt）（0）、打击（StrikeIronclad）+1（3）、头槌（Headbutt）（0）。
敌方：灵魂枢纽（SoulNexus） 16/254 HP，Attack 46×1。

- `489` 打击（StrikeIronclad）+1 → 灵魂枢纽（SoulNexus）[0]。SoulNexus −15 HP，能量 3→0。
- `490` 头槌（Headbutt） → 灵魂枢纽（SoulNexus）[0]。SoulNexus −1 HP，治疗 +6，转入 Rewards，HP 72。

**局外行动**

- `491` 领取 CardPick。
- `492` 选择 与我一战！（FightMe）+1。候选 挑衅（Taunt）+1、头槌（Headbutt）、与我一战！（FightMe）+1 / 跳过；金币 68→83；牌组+与我一战！（FightMe）+1。
- `493` 跳过 Relic/ParryingShield。
- `494` 领取 Potion/Fortifier。药水+固化药水（Fortifier）。
- `495` 领取 Gold/27。金币 83→110。
- `496` 走向 (6,7) Treasure。可达 (6,7) Treasure；金币 110→145。

### 第 38 层

所在坐标 [6, 7]。本层处理前后 HP 72/118 → 72/118，金币 145 → 145。

**局外行动**

- `497` 领取 Chest/EternalFeather。遗物+永恒羽毛（EternalFeather）。
- `498` 走向 (6,8) Elite。可达 (6,8) Elite；药水+药水形状的石头（PotionShapedRock）。

### 第 39 层

所在坐标 [6, 8]。本层处理前后 HP 72/118 → 69/118，金币 145 → 171。

**机甲骑士（MECHA_KNIGHT_ELITE）**（Elite），入场 72 HP，结算 69 HP。累计扣血 9，治疗 6，消耗药水 2 瓶，共 4 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/39.json)

**回合 1**　能量 3，格挡 4。手牌：惊逃（StampedeCard）（1）、挑衅（Taunt）（1）、熔融之拳（MoltenFist）（3）、凌虐（Mangle）（0）、狱火（InfernoCard）+1（3）、熔融之拳（MoltenFist）（0）。
敌方：机甲骑士（MechaKnight） 320/320 HP，Attack 30×1。

- `499` 惊逃（StampedeCard）。能量 3→2，Stampede 0→1。
- `500` 挑衅（Taunt） → 机甲骑士（MechaKnight）[0]。格挡 4→10，能量 2→1，机甲骑士（MechaKnight）[0] Artifact 3→2。
- `501` 凌虐（Mangle） → 机甲骑士（MechaKnight）[0]。MechaKnight −20 HP，机甲骑士（MechaKnight）[0] Artifact 2→1。
- `502` 使用 药水形状的石头（PotionShapedRock） → 目标 0。MechaKnight −15 HP。
- `503` 使用 固化药水（Fortifier）。格挡 10→30。
- `504` 熔融之拳（MoltenFist） → 机甲骑士（MechaKnight）[0]。MechaKnight −10 HP。
- `505` 结束回合。MechaKnight −10 HP，格挡 30→0，能量 1→3。

**回合 2**　能量 3，格挡 0。手牌：破击（Break）（2）、挑衅（Taunt）（3）、打击（StrikeIronclad）（2）、与我一战！（FightMe）+1（1）、预备打击（SetupStrikeCard）（3）、劫掠（Pillage）（0）。
敌方：机甲骑士（MechaKnight） 265/320 HP，Attack 12×1。

- `506` 与我一战！（FightMe）+1 → 机甲骑士（MechaKnight）[0]。MechaKnight −12 HP，能量 3→2，Strength 0→4，机甲骑士（MechaKnight）[0] Strength 0→1。
- `507` 破击（Break） → 机甲骑士（MechaKnight）[0]。MechaKnight −24 HP，能量 2→0，机甲骑士（MechaKnight）[0] Artifact 1→0。
- `508` 劫掠（Pillage） → 机甲骑士（MechaKnight）[0]。MechaKnight −10 HP，格挡 0→4，入手 打击（StrikeIronclad），入手 挑衅（Taunt）+1。
- `509` 打击（StrikeIronclad） → 机甲骑士（MechaKnight）[0]。MechaKnight −14 HP。
- `510` 结束回合。MechaKnight −14 HP，玩家 −9 HP，格挡 4→18，能量 0→6，Strength 4→5，Dexterity 0→1。

**回合 3**　能量 6，格挡 18。手牌：灼伤（Burn）（0）、灼伤（Burn）（0）、灼伤（Burn）（0）、灼伤（Burn）（0）、究极打击（UltimateStrike）（3）、防御（DefendIronclad）（2）、防御（DefendIronclad）（1）、挑衅（Taunt）（2）、打击（StrikeIronclad）（2）、闪电霹雳（Thunderclap）（0）。
敌方：机甲骑士（MechaKnight） 191/320 HP，Defend。

- `511` 挑衅（Taunt） → 机甲骑士（MechaKnight）[0]。格挡 18→25，能量 6→4，机甲骑士（MechaKnight）[0] Vulnerable 0→1。
- `512` 闪电霹雳（Thunderclap）。MechaKnight −13 HP，机甲骑士（MechaKnight）[0] Vulnerable 1→2。
- `513` 究极打击（UltimateStrike） → 机甲骑士（MechaKnight）[0]。MechaKnight −34 HP，能量 4→1。
- `514` 防御（DefendIronclad）。格挡 25→31，能量 1→0。
- `515` 结束回合。MechaKnight −22 HP，格挡 31→0，能量 0→3，机甲骑士（MechaKnight）[0] 格挡 0→15，机甲骑士（MechaKnight）[0] Strength 1→6，机甲骑士（MechaKnight）[0] Vulnerable 2→1。

**回合 4**　能量 3，格挡 0。手牌：预备打击（SetupStrikeCard）（0）、进阶之灾（AscendersBane）（0）、与我一战！（FightMe）（1）、防御（DefendIronclad）（3）、彼岸咆哮（HowlFromBeyond）（0）、预备打击（SetupStrikeCard）（0）。
敌方：机甲骑士（MechaKnight） 122/320 HP，Attack 46×1。

- `516` 预备打击（SetupStrikeCard） → 机甲骑士（MechaKnight）[0]。MechaKnight −9 HP，Strength 5→8，SetupStrike 0→3，机甲骑士（MechaKnight）[0] 格挡 15→0。
- `517` 预备打击（SetupStrikeCard） → 机甲骑士（MechaKnight）[0]。MechaKnight −28 HP，Strength 8→11，SetupStrike 3→6。
- `518` 与我一战！（FightMe） → 机甲骑士（MechaKnight）[0]。MechaKnight −48 HP，格挡 0→4，能量 3→2，Strength 11→14，机甲骑士（MechaKnight）[0] Strength 6→7。
- `519` 彼岸咆哮（HowlFromBeyond）。MechaKnight −37 HP，治疗 +6，转入 Rewards，HP 69。

**局外行动**

- `520` 跳过 CardPick。原局未打开；另行从同一物理历史领取后显示 扯碎（TearAsunder）、完美打击（PerfectedStrike）+1、愤怒（Anger）+1。
- `521` 领取 Relic/Shuriken。遗物+手里剑（Shuriken）。
- `522` 领取 Gold/26。金币 145→171。
- `523` 走向 (6,9) RestSite。可达 (6,9) RestSite；HP 69/118→84/118。

### 第 40 层

所在坐标 [6, 9]。本层处理前后 HP 84/118 → 123/123，金币 171 → 171。

**局外行动**

- `524` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 84/118→123/123。
- `525` 走向 (5,10) Shop。可达 (5,10) Shop。

### 第 41 层

所在坐标 [5, 10]。本层处理前后 HP 123/123 → 123/123，金币 171 → 47。

**局外行动**

- `526` 购买 狱火（InfernoCard）（76 金）。金币 171→110；牌组+狱火（InfernoCard）。
- `527` 购买 灰烬打击（AshenStrike）（78 金）。金币 110→47；牌组+灰烬打击（AshenStrike）。
- `528` 离开商店。
- `529` 走向 (4,11) Monster。可达 (4,11) Monster；药水+药水形状的石头（PotionShapedRock）。

### 第 42 层

所在坐标 [4, 11]。本层处理前后 HP 123/123 → 98/115，金币 47 → 59。

**许多咬人卷轴（SCROLLS_OF_BITING_NORMAL）**（Normal），入场 123 HP，结算 98 HP。累计扣血 31，治疗 6，消耗药水 1 瓶，共 3 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/42.json)

**回合 1**　能量 3，格挡 4。手牌：啄击（Peck）（2）、打击（StrikeIronclad）（2）、绯红披风（CrimsonMantle）（0）、惊逃（StampedeCard）（1）、彼岸咆哮（HowlFromBeyond）（3）、上勾拳（Uppercut）（0）。
敌方：咬人卷轴（ScrollOfBiting） 37/37 HP，MultiAttack 6×2；咬人卷轴（ScrollOfBiting） 35/35 HP，Buff；咬人卷轴（ScrollOfBiting） 36/36 HP，Attack 16×1；咬人卷轴（ScrollOfBiting） 34/34 HP，Buff。

- `530` 惊逃（StampedeCard）。能量 3→2，Stampede 0→1。
- `531` 绯红披风（CrimsonMantle）。CrimsonMantle 0→7。
- `532` 上勾拳（Uppercut） → 咬人卷轴（ScrollOfBiting）[3]。ScrollOfBiting −13 HP，咬人卷轴（ScrollOfBiting）[3] Weak 0→1，咬人卷轴（ScrollOfBiting）[3] Vulnerable 0→1。
- `533` 打击（StrikeIronclad） → 咬人卷轴（ScrollOfBiting）[0]。ScrollOfBiting −10 HP，能量 2→0。
- `534` 使用 药水形状的石头（PotionShapedRock） → 目标 0。ScrollOfBiting −15 HP。
- `535` 结束回合。ScrollOfBiting −6 HP，玩家 −21 HP，格挡 4→7，能量 0→3，Strength 0→1，咬人卷轴（ScrollOfBiting）[1] Strength 0→2，咬人卷轴（ScrollOfBiting）[3] Weak 1→0，咬人卷轴（ScrollOfBiting）[3] Vulnerable 1→0，咬人卷轴（ScrollOfBiting）[3] Strength 0→2。

**回合 2**　能量 3，格挡 7。手牌：挑衅（Taunt）（3）、打击（StrikeIronclad）（2）、挑衅（Taunt）+1（2）、打击（StrikeIronclad）+1（3）、防御（DefendIronclad）（1）、扯碎（TearAsunder）（0）。
敌方：咬人卷轴（ScrollOfBiting） 6/37 HP，MultiAttack 6×2；咬人卷轴（ScrollOfBiting） 35/35 HP，MultiAttack 8×2；咬人卷轴（ScrollOfBiting） 36/36 HP，Buff；咬人卷轴（ScrollOfBiting） 21/34 HP，MultiAttack 8×2。

- `536` 扯碎（TearAsunder） → 咬人卷轴（ScrollOfBiting）[3]。ScrollOfBiting −21 HP。
- `537` 挑衅（Taunt）+1 → 咬人卷轴（ScrollOfBiting）[1]。格挡 7→14，能量 3→1，咬人卷轴（ScrollOfBiting）[1] Vulnerable 0→2。
- `538` 防御（DefendIronclad）。格挡 14→19，能量 1→0。
- `539` 结束回合。ScrollOfBiting −16 HP，玩家 −10 HP，格挡 19→25，能量 0→6，Strength 1→2，Dexterity 0→1，咬人卷轴（ScrollOfBiting）[1] Vulnerable 2→1，咬人卷轴（ScrollOfBiting）[2] Strength 0→2。

**回合 3**　能量 6，格挡 25。手牌：与我一战！（FightMe）+1（2）、究极打击（UltimateStrike）（2）、挑衅（Taunt）（0）、狱火（InfernoCard）+1（2）、灰烬打击（AshenStrike）（0）、熔融之拳（MoltenFist）（0）。
敌方：咬人卷轴（ScrollOfBiting） 6/37 HP，Attack 16×1；咬人卷轴（ScrollOfBiting） 19/35 HP，Attack 18×1；咬人卷轴（ScrollOfBiting） 36/36 HP，MultiAttack 8×2。

- `540` 与我一战！（FightMe）+1 → 咬人卷轴（ScrollOfBiting）[2]。ScrollOfBiting −16 HP，能量 6→4，Strength 2→6，咬人卷轴（ScrollOfBiting）[2] Strength 2→3。
- `541` 灰烬打击（AshenStrike） → 咬人卷轴（ScrollOfBiting）[1]。ScrollOfBiting −19 HP。
- `542` 究极打击（UltimateStrike） → 咬人卷轴（ScrollOfBiting）[2]。ScrollOfBiting −20 HP，格挡 25→29，能量 4→2，Strength 6→7。
- `543` 挑衅（Taunt） → 咬人卷轴（ScrollOfBiting）[0]。格挡 29→36，咬人卷轴（ScrollOfBiting）[0] Vulnerable 0→1。
- `544` 熔融之拳（MoltenFist） → 咬人卷轴（ScrollOfBiting）[0]。ScrollOfBiting −6 HP，治疗 +6，转入 Rewards，HP 98。

**局外行动**

- `545` 跳过 CardPick。原局未打开；另行从同一物理历史领取后显示 岩石铠甲（StoneArmor）、铁斩波（IronWave）、坚毅（TrueGrit）+1。
- `546` 领取 Potion/PotionOfBinding。药水+缚魂药水（PotionOfBinding）。
- `547` 领取 Gold/12。金币 47→59。
- `548` 走向 (3,12) Unknown。可达 (3,12) Unknown。

### 第 43 层

所在坐标 [3, 12]。本层处理前后 HP 98/115 → 98/115，金币 59 → 22。

**局外行动**

- `549` 购买 完美打击（PerfectedStrike）（52 金）。金币 59→22；牌组+完美打击（PerfectedStrike）。
- `550` 离开商店。
- `551` 走向 (3,13) RestSite。可达 (3,13) RestSite；HP 98/115→113/115。

### 第 44 层

所在坐标 [3, 13]。本层处理前后 HP 113/115 → 120/120，金币 22 → 22。

**局外行动**

- `552` 篝火 Rest。选项 Rest / Smith { enabled: true }；HP 113/115→120/120。
- `553` 走向 (3,14) Boss。可达 (3,14) Boss；药水+药水形状的石头（PotionShapedRock）。

### 第 45 层

所在坐标 [3, 14]。本层处理前后 HP 120/120 → 58/120，金币 22 → 22。

**实验体（TEST_SUBJECT_BOSS）**（Boss），入场 120 HP，结算 58 HP。累计扣血 68，治疗 6，消耗药水 1 瓶，共 8 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/45.json)

**Boss 入口构筑**

- HP 120/120，金币 22，牌组 28 张。
- 牌组：打击（StrikeIronclad） ×3、打击（StrikeIronclad）+1、防御（DefendIronclad） ×3、进阶之灾（AscendersBane）、挑衅（Taunt） ×3、啄击（Peck）、究极打击（UltimateStrike）、惊逃（StampedeCard）、凌虐（Mangle）、破击（Break）、与我一战！（FightMe）、狱火（InfernoCard）+1、预备打击（SetupStrikeCard） ×2、熔融之拳（MoltenFist）、绯红披风（CrimsonMantle）、彼岸咆哮（HowlFromBeyond）、挑衅（Taunt）+1、与我一战！（FightMe）+1、狱火（InfernoCard）、灰烬打击（AshenStrike）、完美打击（PerfectedStrike）。
- 遗物：燃烧之血（BurningBlood）、石炉加湿器（StoneHumidifier）、打击木偶（StrikeDummy）、精致折扇（OrnamentalFan）、舵盘（CaptainsWheel）、缩放仪（Pantograph）、古老牙齿（ArchaicTooth）、闪亮口红（SparklingRouge）、石化蟾蜍（PetrifiedToad）、吊灯（Chandelier）、招财异鱼（LuckyFysh）、十字弓（Crossbow）、锚？？？（FakeAnchor）、异蛇之眼？？？（FakeSneckoEye）、打击木偶？？？（FakeStrikeDummy）、永恒羽毛（EternalFeather）、手里剑（Shuriken）。
- 药水：槽 0 缚魂药水（PotionOfBinding）、槽 1 药水形状的石头（PotionShapedRock）。
- 局外携带的药水：槽 0 缚魂药水（PotionOfBinding）。

**回合 1**　能量 3，格挡 4。手牌：防御（DefendIronclad）（0）、预备打击（SetupStrikeCard）（1）、与我一战！（FightMe）+1（1）、究极打击（UltimateStrike）（3）、破击（Break）（1）、拆卸（Dismantle）（0）。
敌方：实验体 #C{Count}（TestSubject） 111/111 HP，Attack 22×1。

- `554` 与我一战！（FightMe）+1 → 实验体 #C{Count}（TestSubject）[0]。TestSubject −12 HP，能量 3→2，Strength 0→4，实验体 #C{Count}（TestSubject）[0] Strength 0→1。
- `555` 使用 缚魂药水（PotionOfBinding）。实验体 #C{Count}（TestSubject）[0] Weak 0→1，实验体 #C{Count}（TestSubject）[0] Vulnerable 0→1。
- `556` 破击（Break） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −36 HP，能量 2→1，实验体 #C{Count}（TestSubject）[0] Vulnerable 1→6。
- `557` 预备打击（SetupStrikeCard） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −22 HP，格挡 4→8，能量 1→0，Strength 4→8，SetupStrike 0→3。
- `558` 拆卸（Dismantle） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −41 HP，实验体 #C{Count}（TestSubject）[0] Enrage 3→0，实验体 #C{Count}（TestSubject）[0] Strength 1→0，实验体 #C{Count}（TestSubject）[0] Weak 1→0，实验体 #C{Count}（TestSubject）[0] Vulnerable 6→0。
- `559` 防御（DefendIronclad）。格挡 8→13。
- `560` 丢弃 药水形状的石头（PotionShapedRock）。公开 HP、格挡及能量无变化。
- `561` 结束回合。格挡 13→0，能量 0→3，Strength 8→5，SetupStrike 3→0，实验体 #C{Count}（TestSubject）[0] HP 0→212，实验体 #C{Count}（TestSubject）[0] PainfulStabs 0→1。

**回合 2**　能量 3，格挡 0。手牌：防御（DefendIronclad）（1）、彼岸咆哮（HowlFromBeyond）（0）、凌虐（Mangle）（0）、完美打击（PerfectedStrike）（3）、打击（StrikeIronclad）（3）、怨恨（Spite）（0）。
敌方：实验体 #C{Count}（TestSubject） 212/212 HP，MultiAttack 11×3。

- `562` 凌虐（Mangle） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −25 HP，实验体 #C{Count}（TestSubject）[0] Strength 0→-10，实验体 #C{Count}（TestSubject）[0] ManglePower 0→10。
- `563` 彼岸咆哮（HowlFromBeyond）。TestSubject −23 HP。
- `564` 怨恨（Spite） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −10 HP，格挡 0→4，Strength 5→6。
- `565` 完美打击（PerfectedStrike） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −34 HP，能量 3→0。
- `566` 结束回合。格挡 4→18，能量 0→6，Strength 6→7，Dexterity 0→1，实验体 #C{Count}（TestSubject）[0] Strength -10→0，实验体 #C{Count}（TestSubject）[0] ManglePower 10→0。

**回合 3**　能量 6，格挡 18。手牌：熔融之拳（MoltenFist）（0）、打击（StrikeIronclad）（2）、防御（DefendIronclad）（2）、灰烬打击（AshenStrike）（3）、惊逃（StampedeCard）（3）、上勾拳（Uppercut）（0）。
敌方：实验体 #C{Count}（TestSubject） 120/212 HP，MultiAttack 11×4。

- `567` 惊逃（StampedeCard）。能量 6→3，Stampede 0→1。
- `568` 上勾拳（Uppercut） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −20 HP，实验体 #C{Count}（TestSubject）[0] Weak 0→1，实验体 #C{Count}（TestSubject）[0] Vulnerable 0→1。
- `569` 熔融之拳（MoltenFist） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −25 HP，实验体 #C{Count}（TestSubject）[0] Vulnerable 1→2。
- `570` 灰烬打击（AshenStrike） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −30 HP，格挡 18→22，能量 3→0，Strength 7→8。
- `571` 结束回合。TestSubject −27 HP，玩家 −10 HP，格挡 22→0，能量 0→3，实验体 #C{Count}（TestSubject）[0] Weak 1→0，实验体 #C{Count}（TestSubject）[0] Vulnerable 2→1。

**回合 4**　能量 3，格挡 0。手牌：与我一战！（FightMe）（1）、狱火（InfernoCard）+1（1）、挑衅（Taunt）（1）、挑衅（Taunt）（1）、预备打击（SetupStrikeCard）（3）、踩踏（Stomp）（0）。
敌方：实验体 #C{Count}（TestSubject） 18/212 HP，MultiAttack 11×5。

- `572` 与我一战！（FightMe） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −18 HP，能量 3→2，Strength 8→11，实验体 #C{Count}（TestSubject）[0] Vulnerable 1→0。
- `573` 狱火（InfernoCard）+1。能量 2→1，Inferno 0→9。
- `574` 踩踏（Stomp）。公开 HP、格挡及能量无变化。
- `575` 结束回合。TestSubject −1 HP，玩家 −1 HP，能量 1→3，实验体 #C{Count}（TestSubject）[0] HP 0→312，实验体 #C{Count}（TestSubject）[0] Adaptable 1→0，实验体 #C{Count}（TestSubject）[0] PainfulStabs 1→0，实验体 #C{Count}（TestSubject）[0] Nemesis 0→1，实验体 #C{Count}（TestSubject）[0] Intangible 0→1。

**回合 5**　能量 3，格挡 0。手牌：进阶之灾（AscendersBane）（0）、挑衅（Taunt）+1（3）、狱火（InfernoCard）（3）、打击（StrikeIronclad）+1（2）、绯红披风（CrimsonMantle）（1）、旋风斩（Whirlwind）（0）。
敌方：实验体 #C{Count}（TestSubject） 312/313 HP，MultiAttack 11×3。

- `576` 绯红披风（CrimsonMantle）。能量 3→2，CrimsonMantle 0→7。
- `577` 旋风斩（Whirlwind）。TestSubject −2 HP，能量 2→0。
- `578` 结束回合。TestSubject −19 HP，玩家 −35 HP，格挡 0→7，能量 0→3，实验体 #C{Count}（TestSubject）[0] Intangible 1→0。

**回合 6**　能量 3，格挡 7。手牌：打击（StrikeIronclad）（1）、啄击（Peck）（0）、挑衅（Taunt）（2）、凌虐（Mangle）（3）、怨恨（Spite）（0）、欺凌（Bully）（0）。
敌方：实验体 #C{Count}（TestSubject） 291/313 HP，Attack 45×1。

- `579` 怨恨（Spite） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −32 HP。
- `580` 啄击（Peck） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −39 HP。
- `581` 挑衅（Taunt） → 实验体 #C{Count}（TestSubject）[0]。格挡 7→14，能量 3→1，实验体 #C{Count}（TestSubject）[0] Vulnerable 0→1。
- `582` 打击（StrikeIronclad） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −31 HP，格挡 14→18，能量 1→0，Strength 11→12。
- `583` 欺凌（Bully） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −27 HP。
- `584` 结束回合。TestSubject −50 HP，玩家 −19 HP，格挡 18→7，能量 0→3，实验体 #C{Count}（TestSubject）[0] Vulnerable 1→0，实验体 #C{Count}（TestSubject）[0] Intangible 0→1。

**回合 7**　能量 3，格挡 7。手牌：完美打击（PerfectedStrike）（3）、上勾拳（Uppercut）（3）、挑衅（Taunt）（1）、狱火（InfernoCard）（2）、打击（StrikeIronclad）（1）、愤怒（Anger）（0）。
敌方：实验体 #C{Count}（TestSubject） 112/313 HP，StatusCard。

- `585` 挑衅（Taunt） → 实验体 #C{Count}（TestSubject）[0]。格挡 7→14，能量 3→2，实验体 #C{Count}（TestSubject）[0] Vulnerable 0→1。
- `586` 愤怒（Anger） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −1 HP。
- `587` 狱火（InfernoCard）。能量 2→0，Inferno 9→15。
- `588` 结束回合。TestSubject −31 HP，玩家 −3 HP，格挡 14→7，能量 0→3，实验体 #C{Count}（TestSubject）[0] Intangible 1→0，实验体 #C{Count}（TestSubject）[0] Vulnerable 1→0，实验体 #C{Count}（TestSubject）[0] Strength 0→3。

**回合 8**　能量 3，格挡 7。手牌：伤口（Wound）（0）、拆卸（Dismantle）（0）、旋风斩（Whirlwind）（0）、破击（Break）（1）、灰烬打击（AshenStrike）（3）、旋风斩（Whirlwind）（0）。
敌方：实验体 #C{Count}（TestSubject） 80/313 HP，MultiAttack 14×3。

- `589` 破击（Break） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −32 HP，能量 3→2，实验体 #C{Count}（TestSubject）[0] Vulnerable 0→5。
- `590` 拆卸（Dismantle） → 实验体 #C{Count}（TestSubject）[0]。TestSubject −48 HP，治疗 +6，转入 MapChoice，HP 58。

**局外行动**

- `591` 走向 (3,15) Boss。可达 (3,15) Boss；HP 58/120→83/120；药水+药水形状的石头（PotionShapedRock）。

### 第 46 层

所在坐标 [3, 15]。本层处理前后 HP 83/120 → 22/120，金币 22 → 22。

**永世沙漏（AEONGLASS_BOSS）**（Boss），入场 83 HP，结算 22 HP。累计扣血 67，治疗 6，消耗药水 1 瓶，共 6 回合。[逐动作战斗记录](../experiments/m1-rep-10a1/fights/46.json)

**Boss 入口构筑**

- HP 83/120，金币 22，牌组 28 张。
- 牌组：打击（StrikeIronclad） ×3、打击（StrikeIronclad）+1、防御（DefendIronclad） ×3、进阶之灾（AscendersBane）、挑衅（Taunt） ×3、啄击（Peck）、究极打击（UltimateStrike）、惊逃（StampedeCard）、凌虐（Mangle）、破击（Break）、与我一战！（FightMe）、狱火（InfernoCard）+1、预备打击（SetupStrikeCard） ×2、熔融之拳（MoltenFist）、绯红披风（CrimsonMantle）、彼岸咆哮（HowlFromBeyond）、挑衅（Taunt）+1、与我一战！（FightMe）+1、狱火（InfernoCard）、灰烬打击（AshenStrike）、完美打击（PerfectedStrike）。
- 遗物：燃烧之血（BurningBlood）、石炉加湿器（StoneHumidifier）、打击木偶（StrikeDummy）、精致折扇（OrnamentalFan）、舵盘（CaptainsWheel）、缩放仪（Pantograph）、古老牙齿（ArchaicTooth）、闪亮口红（SparklingRouge）、石化蟾蜍（PetrifiedToad）、吊灯（Chandelier）、招财异鱼（LuckyFysh）、十字弓（Crossbow）、锚？？？（FakeAnchor）、异蛇之眼？？？（FakeSneckoEye）、打击木偶？？？（FakeStrikeDummy）、永恒羽毛（EternalFeather）、手里剑（Shuriken）。
- 药水：槽 0 药水形状的石头（PotionShapedRock）。
- 局外携带的药水：空。

**回合 1**　能量 3，格挡 4。手牌：灰烬打击（AshenStrike）（1）、预备打击（SetupStrikeCard）（0）、打击（StrikeIronclad）（3）、惊逃（StampedeCard）（1）、啄击（Peck）（0）、痛殴（Thrash）（0）。
敌方：永世沙漏（Aeonglass） 535/535 HP，Attack 26×1。

- `592` 惊逃（StampedeCard）。能量 3→2，Stampede 0→1。
- `593` 使用 药水形状的石头（PotionShapedRock） → 目标 0。Aeonglass −15 HP。
- `594` 预备打击（SetupStrikeCard） → 永世沙漏（Aeonglass）[0]。Aeonglass −11 HP，SetupStrike 0→3，Strength 0→3。
- `595` 啄击（Peck） → 永世沙漏（Aeonglass）[0]。Aeonglass −15 HP。
- `596` 灰烬打击（AshenStrike） → 永世沙漏（Aeonglass）[0]。Aeonglass −13 HP，格挡 4→8，能量 2→1，Strength 3→4。
- `597` 痛殴（Thrash） → 永世沙漏（Aeonglass）[0]。Aeonglass −16 HP。
- `598` 结束回合。玩家 −18 HP，格挡 8→0，能量 1→3，SetupStrike 3→0，Strength 4→1，永世沙漏（Aeonglass）[0] 格挡 0→33。

**回合 2**　能量 3，格挡 0。手牌：绯红披风（CrimsonMantle）（0）、熔融之拳（MoltenFist）（1）、挑衅（Taunt）+1（1）、彼岸咆哮（HowlFromBeyond）（0）、挑衅（Taunt）（1）、彼岸咆哮（HowlFromBeyond）（0）。
敌方：永世沙漏（Aeonglass） 465/535 HP，MultiAttack 12×2。

- `599` 绯红披风（CrimsonMantle）。CrimsonMantle 0→7，入手 凋萎（Wither）。
- `600` 挑衅（Taunt）+1 → 永世沙漏（Aeonglass）[0]。格挡 0→7，能量 3→2，永世沙漏（Aeonglass）[0] Artifact 3→2。
- `601` 挑衅（Taunt） → 永世沙漏（Aeonglass）[0]。格挡 7→13，能量 2→1，永世沙漏（Aeonglass）[0] Artifact 2→1。
- `602` 彼岸咆哮（HowlFromBeyond）。永世沙漏（Aeonglass）[0] 格挡 33→14。
- `603` 彼岸咆哮（HowlFromBeyond）。Aeonglass −5 HP，永世沙漏（Aeonglass）[0] 格挡 14→0。
- `604` 熔融之拳（MoltenFist） → 永世沙漏（Aeonglass）[0]。Aeonglass −11 HP，格挡 13→17，能量 1→0，Strength 1→2。
- `605` 结束回合。玩家 −11 HP，格挡 17→25，能量 0→6，Strength 2→3，Dexterity 0→1。

**回合 3**　能量 6，格挡 25。手牌：挑衅（Taunt）（3）、狱火（InfernoCard）（2）、打击（StrikeIronclad）（3）、完美打击（PerfectedStrike）（1）、打击（StrikeIronclad）（2）、头槌（Headbutt）（0）。
敌方：永世沙漏（Aeonglass） 449/535 HP，StatusCard。

- `606` 挑衅（Taunt） → 永世沙漏（Aeonglass）[0]。格挡 25→32，能量 6→3，入手 凋萎（Wither），永世沙漏（Aeonglass）[0] Artifact 1→0。
- `607` 完美打击（PerfectedStrike） → 永世沙漏（Aeonglass）[0]。Aeonglass −31 HP，能量 3→2。
- `608` 狱火（InfernoCard）。能量 2→0，Inferno 0→6。
- `609` 头槌（Headbutt） → 永世沙漏（Aeonglass）[0]。Aeonglass −12 HP。
- `610` 选择 AshenStrike。公开 HP、格挡及能量无变化。
- `611` 结束回合。Aeonglass −25 HP，玩家 −2 HP，格挡 32→7，能量 0→3，Strength 3→4，永世沙漏（Aeonglass）[0] Strength 0→4。

**回合 4**　能量 3，格挡 7。手牌：灰烬打击（AshenStrike）（0）、挑衅（Taunt）（1）、与我一战！（FightMe）+1（2）、狱火（InfernoCard）+1（2）、破击（Break）（0）、怨恨（Spite）（0）。
敌方：永世沙漏（Aeonglass） 381/535 HP，Attack 30×1。

- `612` 破击（Break） → 永世沙漏（Aeonglass）[0]。Aeonglass −24 HP，永世沙漏（Aeonglass）[0] Vulnerable 0→5。
- `613` 挑衅（Taunt） → 永世沙漏（Aeonglass）[0]。格挡 7→14，能量 3→2，入手 凋萎（Wither），永世沙漏（Aeonglass）[0] Vulnerable 5→6。
- `614` 与我一战！（FightMe）+1 → 永世沙漏（Aeonglass）[0]。Aeonglass −30 HP，能量 2→0，Strength 4→8，永世沙漏（Aeonglass）[0] Strength 4→5。
- `615` 灰烬打击（AshenStrike） → 永世沙漏（Aeonglass）[0]。Aeonglass −36 HP，格挡 14→18，Strength 8→9。
- `616` 怨恨（Spite） → 永世沙漏（Aeonglass）[0]。Aeonglass −42 HP。
- `617` 结束回合。玩家 −21 HP，格挡 18→7，能量 0→3，永世沙漏（Aeonglass）[0] 格挡 0→21，永世沙漏（Aeonglass）[0] Vulnerable 6→5。

**回合 5**　能量 3，格挡 7。手牌：预备打击（SetupStrikeCard）（1）、打击（StrikeIronclad）+1（0）、凌虐（Mangle）（2）、与我一战！（FightMe）（2）、防御（DefendIronclad）（2）、与我一战！（FightMe）（0）。
敌方：永世沙漏（Aeonglass） 249/535 HP，MultiAttack 17×2。

- `618` 与我一战！（FightMe） → 永世沙漏（Aeonglass）[0]。Aeonglass −21 HP，Strength 9→12，永世沙漏（Aeonglass）[0] 格挡 21→0，永世沙漏（Aeonglass）[0] Strength 5→6。
- `619` 凌虐（Mangle） → 永世沙漏（Aeonglass）[0]。Aeonglass −48 HP，能量 3→1，永世沙漏（Aeonglass）[0] Strength 6→-4，永世沙漏（Aeonglass）[0] ManglePower 0→10。
- `620` 打击（StrikeIronclad）+1 → 永世沙漏（Aeonglass）[0]。Aeonglass −37 HP，格挡 7→11，Strength 12→13，入手 凋萎（Wither）。
- `621` 预备打击（SetupStrikeCard） → 永世沙漏（Aeonglass）[0]。Aeonglass −36 HP，能量 1→0，Strength 13→16，SetupStrike 0→3。
- `622` 结束回合。Aeonglass −74 HP，玩家 −15 HP，格挡 11→7，能量 0→3，SetupStrike 3→0，永世沙漏（Aeonglass）[0] Strength -4→7，永世沙漏（Aeonglass）[0] Vulnerable 5→4，永世沙漏（Aeonglass）[0] ManglePower 10→0。

**回合 6**　能量 3，格挡 7。手牌：究极打击（UltimateStrike）（1）、进阶之灾（AscendersBane）（0）、防御（DefendIronclad）（1）、防御（DefendIronclad）（1）、挑衅（Taunt）（2）、愤怒（Anger）（0）。
敌方：永世沙漏（Aeonglass） 33/535 HP，StatusCard。

- `623` 究极打击（UltimateStrike） → 永世沙漏（Aeonglass）[0]。Aeonglass −33 HP，治疗 +6，转入 RunOver，HP 22。

**第 3 幕结束时的构筑**

- HP 22/120，金币 22，牌组 28 张。
- 牌组：打击（StrikeIronclad） ×3、打击（StrikeIronclad）+1、防御（DefendIronclad） ×3、进阶之灾（AscendersBane）、挑衅（Taunt） ×3、啄击（Peck）、究极打击（UltimateStrike）、惊逃（StampedeCard）、凌虐（Mangle）、破击（Break）、与我一战！（FightMe）、狱火（InfernoCard）+1、预备打击（SetupStrikeCard） ×2、熔融之拳（MoltenFist）、绯红披风（CrimsonMantle）、彼岸咆哮（HowlFromBeyond）、挑衅（Taunt）+1、与我一战！（FightMe）+1、狱火（InfernoCard）、灰烬打击（AshenStrike）、完美打击（PerfectedStrike）。
- 遗物：燃烧之血（BurningBlood）、石炉加湿器（StoneHumidifier）、打击木偶（StrikeDummy）、精致折扇（OrnamentalFan）、舵盘（CaptainsWheel）、缩放仪（Pantograph）、古老牙齿（ArchaicTooth）、闪亮口红（SparklingRouge）、石化蟾蜍（PetrifiedToad）、吊灯（Chandelier）、招财异鱼（LuckyFysh）、十字弓（Crossbow）、锚？？？（FakeAnchor）、异蛇之眼？？？（FakeSneckoEye）、打击木偶？？？（FakeStrikeDummy）、永恒羽毛（EternalFeather）、手里剑（Shuriken）。
- 药水：空。
