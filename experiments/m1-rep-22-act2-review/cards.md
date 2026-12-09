# 卡牌机制索引

卡名保留原生 ID。中文名称只作为仓库现有语言表的检索别名。本资料以 v0.113.0 实际卡面和原生效果函数为准。英文机制简注摘自固定源码注释，遇到版本分支时以链接中的 v0.113.0 实现为准。每种升级及附魔实例见具体奖励行与原生板面。

<a id="card-aggressioncard"></a>
## 好勇斗狠（`AggressionCard`）

**见过的实际奖励卡面** · 好勇斗狠（`AggressionCard`）〔费 1〕。

Aggression (Rare, 1 energy, Power).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/aggression.rs#L7)

<a id="card-anger"></a>
## 愤怒（`Anger`）

**见过的实际奖励卡面** · 愤怒（`Anger`）+〔费 0，伤害字段 8〕 / 愤怒（`Anger`）〔费 0，伤害字段 6〕。

Anger (Common, 0 energy, 6 damage). Adds a copy of itself to the discard pile after damage. Python: `make_anger` in ironclad.py.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/anger.rs#L6)

<a id="card-armaments"></a>
## 武装（`Armaments`）

**见过的实际奖励卡面** · 武装（`Armaments`）〔费 1，格挡字段 5〕。

Armaments (Common, 1 energy, 5 block). Gain block; then upgrade a hand card (base: 1 un-upgraded card chosen by the player; upgraded: every un-upgraded hand card).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/armaments.rs#L30)

<a id="card-arrowstab"></a>
## `ArrowStab`

**见过的实际奖励卡面** · `ArrowStab`〔费 1，伤害字段 9〕。

攻击单个敌人。有箭且手牌有空位时，可从弃牌堆选一张 Shoot 牌入手。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/fool/arrows.rs#L292)

<a id="card-ashenstrike"></a>
## 灰烬打击（`AshenStrike`）

**见过的实际奖励卡面** · 灰烬打击（`AshenStrike`）+〔费 1，伤害字段 6〕 / 灰烬打击（`AshenStrike`）〔费 1，伤害字段 6〕。

攻击单个敌人。消耗堆每有一张牌，伤害加 3，升级后加 4。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/ashen_strike.rs#L22)

<a id="card-backflip"></a>
## 后空翻（`Backflip`）

**见过的实际奖励卡面** · 后空翻（`Backflip`）〔费 1，格挡字段 5〕。

Backflip. Cost 1. Gain 5 block + draw 2.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/silent/backflip.rs#L6)

<a id="card-balllightning"></a>
## 球状闪电（`BallLightning`）

**见过的实际奖励卡面** · 球状闪电（`BallLightning`）〔费 1，伤害字段 7〕。

Ball Lightning. Cost 1. Deal 7 damage + channel a Lightning orb. P7-7 retrofit: orb channel now wired.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/defect/ball_lightning.rs#L6)

<a id="card-battletrance"></a>
## 战斗专注（`BattleTrance`）

**见过的实际奖励卡面** · 战斗专注（`BattleTrance`）〔费 0〕。

Battle Trance (Uncommon, 0 energy, Self). Draw 3. Apply `NoDraw` (preventing further draws this turn).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/battle_trance.rs#L12)

<a id="card-bloodwall"></a>
## 血墙（`BloodWall`）

**见过的实际奖励卡面** · 血墙（`BloodWall`）〔费 2，格挡字段 16〕。

Blood Wall (Common, 2 energy, 16 block). C# `BloodWall.OnPlay` first deals `HpLoss.BaseValue` (2) self-damage as `Unblockable|Unpowered|Move`, then gains the block — faithfulness-audit fix 2026-05-28 (bead `sts2-rs-1d56i`).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/blood_wall.rs#L7)

<a id="card-bloodletting"></a>
## 放血（`Bloodletting`）

**见过的实际奖励卡面** · 放血（`Bloodletting`）〔费 0〕。

Bloodletting (Common, 0 energy). Lose 3 HP, gain 2 energy.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/bloodletting.rs#L9)

<a id="card-bludgeon"></a>
## 重锤（`Bludgeon`）

**见过的实际奖励卡面** · 重锤（`Bludgeon`）+〔费 3，伤害字段 42〕 / 重锤（`Bludgeon`）〔费 3，伤害字段 32〕。

Bludgeon (Uncommon, 3 energy, 32 damage). Pure single-target damage.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/bludgeon.rs#L5)

<a id="card-bodyslam"></a>
## 全身撞击（`BodySlam`）

**见过的实际奖励卡面** · 全身撞击（`BodySlam`）+〔费 0〕 / 全身撞击（`BodySlam`）〔费 1〕。

以当前格挡为基础伤害攻击单个敌人。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/body_slam.rs#L15)

<a id="card-brand"></a>
## 烙印（`Brand`）

**见过的实际奖励卡面** · 烙印（`Brand`）〔费 0〕。

Brand (Rare, 0 energy, Self). C# `Brand.OnPlay`: lose 1 HP (`HpLoss.BaseValue` = 1, Unblockable|Unpowered) → `CardSelectCmd.FromHand` (player selects 1 card to Exhaust) → `Apply<StrengthPower>` (1, +1 upgraded). The HP loss happens BEFORE the selection; the Strength applies AFTER the chosen card is exhausted.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/brand.rs#L15)

<a id="card-breakthrough"></a>
## 突破（`Breakthrough`）

**见过的实际奖励卡面** · 突破（`Breakthrough`）+〔费 1，伤害字段 13〕 / 突破（`Breakthrough`）〔费 1，伤害字段 9〕。

先失去 1 HP，再伤害所有敌人。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/breakthrough.rs#L9)

<a id="card-bully"></a>
## 欺凌（`Bully`）

**见过的实际奖励卡面** · 欺凌（`Bully`）〔费 0，伤害字段 4〕。

攻击单个敌人。按目标每层易伤追加 2 点伤害，升级后追加 3 点。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/bully.rs#L23)

<a id="card-burningpact"></a>
## 燃烧契约（`BurningPact`）

**见过的实际奖励卡面** · 燃烧契约（`BurningPact`）+〔费 1〕 / 燃烧契约（`BurningPact`）〔费 1〕。

Burning Pact (Uncommon, 1 energy). C# `BurningPact.OnPlay`: `CardSelectCmd.FromHand` (player selects 1 card to Exhaust) → `Draw` `CardsVar` (2 base, 3 upgraded; `OnUpgrade UpgradeValueBy(1)`). The exhaust happens BEFORE the draw.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/burning_pact.rs#L13)

<a id="card-calcifycard"></a>
## 钙化（`CalcifyCard`）

**见过的实际奖励卡面** · 钙化（`CalcifyCard`）〔费 1〕。

自身获得 4 层 Calcify，升级后 6 层。该能力给自己的 Osty 攻击加伤。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/calcify.rs#L8)

<a id="card-cascade"></a>
## 倾泻（`Cascade`）

**见过的实际奖励卡面** · 倾泻（`Cascade`）〔原生费用 -1〕。

Cascade (Rare, X-cost, Self). Auto-play `count` cards off the top of the draw pile, where `count = energy_spent + (1 if upgraded else 0)`.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/cascade.rs#L24)

<a id="card-cinder"></a>
## 余烬（`Cinder`）

**见过的实际奖励卡面** · 余烬（`Cinder`）〔费 2，伤害字段 18〕。

攻击单个敌人，再随机消耗手中一张牌。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/cinder.rs#L10)

<a id="card-colossuscard"></a>
## 巨像（`ColossusCard`）

**见过的实际奖励卡面** · 巨像（`ColossusCard`）〔费 1，格挡字段 4〕。

获得卡面格挡。来自易伤敌人的攻击对本人伤害减半。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/colossus.rs#L9)

<a id="card-conflagration"></a>
## 焚烧（`Conflagration`）

**见过的实际奖励卡面** · 焚烧（`Conflagration`）〔费 1，伤害字段 2〕。

伤害所有敌人 4 次，升级后 5 次。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/conflagration.rs#L11)

<a id="card-cosmicindifference"></a>
## 宇宙冷漠（`CosmicIndifference`）

**见过的实际奖励卡面** · 宇宙冷漠（`CosmicIndifference`）〔费 1，格挡字段 6〕。

获得格挡，从弃牌堆选一张牌放到抽牌堆顶。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/regent/cosmic_indifference.rs#L25)

<a id="card-crueltycard"></a>
## 残酷（`CrueltyCard`）

**见过的实际奖励卡面** · 残酷（`CrueltyCard`）〔费 1〕。

Cruelty (Rare, 1 energy, Power).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/cruelty.rs#L7)

<a id="card-darkembracecard"></a>
## 黑暗之拥（`DarkEmbraceCard`）

**见过的实际奖励卡面** · 黑暗之拥（`DarkEmbraceCard`）〔费 2〕。

Dark Embrace (Rare, 2 energy, Power). Draw 1 on exhaust — listener path.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/dark_embrace.rs#L5)

<a id="card-demonformcard"></a>
## 恶魔形态（`DemonFormCard`）

**见过的实际奖励卡面** · 恶魔形态（`DemonFormCard`）〔费 3〕。

Demon Form (Rare, 3 energy, Power). +2 Strength each turn.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/demon_form.rs#L5)

<a id="card-dismantle"></a>
## 拆卸（`Dismantle`）

**见过的实际奖励卡面** · 拆卸（`Dismantle`）+〔费 1，伤害字段 10〕 / 拆卸（`Dismantle`）〔费 1，伤害字段 8〕。

Dismantle (Uncommon, 1 energy, 8 damage). C# `Dismantle.OnPlay` uses `hitCount = target.HasPower<VulnerablePower>() ? 2 : 1` — hits twice when the target is Vulnerable, once otherwise. Faithfulness-audit fix 2026-05-28 (bead `sts2-rs-1d56i`).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/dismantle.rs#L8)

<a id="card-dominate"></a>
## 主宰（`Dominate`）

**见过的实际奖励卡面** · 主宰（`Dominate`）〔费 1〕。

Dominate (Uncommon, 1 energy, Skill, Enemy).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/dominate.rs#L20)

<a id="card-drumofbattlecard"></a>
## 战鼓（`DrumOfBattleCard`）

**见过的实际奖励卡面** · 战鼓（`DrumOfBattleCard`）〔费 1〕。

抽 2 张牌。此牌被消耗时获得 2 能量，升级后获得 3 能量。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/drum_of_battle.rs#L28)

<a id="card-evileye"></a>
## 邪眼（`EvilEye`）

**见过的实际奖励卡面** · 邪眼（`EvilEye`）〔费 1，格挡字段 8〕。

Evil Eye (Uncommon, 1 energy, 8 block, Self).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/evil_eye.rs#L28)

<a id="card-expectafight"></a>
## 跃跃欲试（`ExpectAFight`）

**见过的实际奖励卡面** · 跃跃欲试（`ExpectAFight`）+〔费 3，格挡字段 20〕 / 跃跃欲试（`ExpectAFight`）〔费 3，格挡字段 15〕。

获得 15 格挡，升级后 20。手中非 X 费攻击费用降低 1，持续到其被打出。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/expect_a_fight.rs#L55)

<a id="card-fear"></a>
## 恐惧（`Fear`）

**见过的实际奖励卡面** · 恐惧（`Fear`）〔费 1，伤害字段 7〕。

攻击并对目标施加 1 层易伤，升级后施加 2 层。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/fear.rs#L7)

<a id="card-feed"></a>
## 狂宴（`Feed`）

**见过的实际奖励卡面** · 狂宴（`Feed`）〔费 1，伤害字段 10〕。

攻击单个敌人。触发致命时增加 3 点最大 HP，升级后增加 4 点。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/feed.rs#L22)

<a id="card-feelnopaincard"></a>
## 无惧疼痛（`FeelNoPainCard`）

**见过的实际奖励卡面** · 无惧疼痛（`FeelNoPainCard`）+〔费 1〕 / 无惧疼痛（`FeelNoPainCard`）〔费 1〕。

Feel No Pain (Uncommon, 1 energy, Power). Gain block-on-exhaust.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/feel_no_pain.rs#L5)

<a id="card-fiendfire"></a>
## 恶魔之焰（`FiendFire`）

**见过的实际奖励卡面** · 恶魔之焰（`FiendFire`）〔费 2，伤害字段 7〕。

Fiend Fire (Rare, 2 energy, AnyEnemy, Exhaust). Faithful to C# `FiendFire.OnPlay`: exhaust ALL hand cards (firing exhaust synergies), then deal 7 damage with hit-count = the number of cards exhausted.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/fiend_fire.rs#L8)

<a id="card-fightme"></a>
## 与我一战！（`FightMe`）

**见过的实际奖励卡面** · 与我一战！（`FightMe`）+〔费 2，伤害字段 6〕 / 与我一战！（`FightMe`）〔费 2，伤害字段 5〕。

Fight Me (Uncommon, 2 energy, 5 damage ×2). C# `FightMe.OnPlay`: `Attack(5).WithHitCount(RepeatVar=2)`, then `Apply<StrengthPower>(player, 3)` and `Apply<StrengthPower>(target, EnemyStrength=1)`. OnUpgrade bumps player Strength 3→4. Faithfulness-audit fix 2026-05-28 (bead `sts2-rs-1d56i`).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/fight_me.rs#L8)

<a id="card-flamebarriercard"></a>
## 火焰屏障（`FlameBarrierCard`）

**见过的实际奖励卡面** · 火焰屏障（`FlameBarrierCard`）+〔费 2，格挡字段 16〕 / 火焰屏障（`FlameBarrierCard`）〔费 2，格挡字段 12〕。

Flame Barrier (Uncommon, 2 energy, 12 block, Self). Apply `FlameBarrier` power (which fires Thorns-like 4 damage back on incoming attacks).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/flame_barrier.rs#L6)

<a id="card-forgottenritual"></a>
## 被遗忘的仪式（`ForgottenRitual`）

**见过的实际奖励卡面** · 被遗忘的仪式（`ForgottenRitual`）〔费 1〕。

本回合已有牌被消耗时，获得 3 能量，升级后获得 4 能量。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/forgotten_ritual.rs#L17)

<a id="card-gofortheeyes"></a>
## 眼部攻击（`GoForTheEyes`）

**见过的实际奖励卡面** · 眼部攻击（`GoForTheEyes`）〔费 0，伤害字段 3〕。

Go for the Eyes. Cost 0. Deal `base_damage`; if the target currently intends to attack, apply 1 Weak (2 upgraded).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/defect/go_for_the_eyes.rs#L17)

<a id="card-havoc"></a>
## 破灭（`Havoc`）

**见过的实际奖励卡面** · 破灭（`Havoc`）+〔费 0〕 / 破灭（`Havoc`）〔费 1〕。

Havoc (Common, 1 energy, Self). Auto-play the top card of the draw pile (free, force-exhaust).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/havoc.rs#L31)

<a id="card-headbutt"></a>
## 头槌（`Headbutt`）

**见过的实际奖励卡面** · 头槌（`Headbutt`）+〔费 1，伤害字段 12〕 / 头槌（`Headbutt`）〔费 1，伤害字段 9〕。

Headbutt (Common, 1 energy, 9 damage). Place a card from discard on top of draw pile.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/headbutt.rs#L21)

<a id="card-hellraisercard"></a>
## 地狱狂徒（`HellraiserCard`）

**见过的实际奖励卡面** · 地狱狂徒（`HellraiserCard`）〔费 2〕。

Hellraiser (Rare, 2 energy, Power).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/hellraiser.rs#L13)

<a id="card-hemokinesis"></a>
## 御血术（`Hemokinesis`）

**见过的实际奖励卡面** · 御血术（`Hemokinesis`）〔费 1，伤害字段 15〕。

Hemokinesis (Uncommon, 1 energy, 15/20 damage). Lose 2 HP.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/hemokinesis.rs#L10)

<a id="card-hologram"></a>
## 全息影像（`Hologram`）

**见过的实际奖励卡面** · 全息影像（`Hologram`）〔费 1，格挡字段 3〕。

Hologram. Cost 1, Exhaust (Exhaust is dropped on upgrade — see `card_upgrades_generated::upgrade_delta`, bead `sts2-rs-oq6nf`; C# `Hologram.cs` OnUpgrade bumps Block 3→5 + `RemoveKeyword(Exhaust)`). Gain block + return a card from the discard pile to hand.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/defect/hologram.rs#L17)

<a id="card-howlfrombeyond"></a>
## 彼岸咆哮（`HowlFromBeyond`）

**见过的实际奖励卡面** · 彼岸咆哮（`HowlFromBeyond`）+〔费 3，伤害字段 24〕 / 彼岸咆哮（`HowlFromBeyond`）〔费 3，伤害字段 18〕。

Howl from Beyond (Uncommon, 3 energy, `AllEnemies` 16 damage).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/howl_from_beyond.rs#L26)

<a id="card-infernalblade"></a>
## 地狱之刃（`InfernalBlade`）

**见过的实际奖励卡面** · 地狱之刃（`InfernalBlade`）+〔费 0〕 / 地狱之刃（`InfernalBlade`）〔费 1〕。

Infernal Blade (Uncommon, 1 energy, Exhaust). Add a random Ironclad Attack card to your hand, costing 0 this turn.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/infernal_blade.rs#L23)

<a id="card-infernocard"></a>
## 狱火（`InfernoCard`）

**见过的实际奖励卡面** · 狱火（`InfernoCard`）〔费 1〕。

Inferno (Uncommon, 1 energy, Power). Apply Inferno(6) to the player and bump the power's per-instance `counter` (== `self_damage` accumulator) by 1. Pin: `

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/inferno.rs#L14)

<a id="card-inflame"></a>
## 燃烧（`Inflame`）

**见过的实际奖励卡面** · 燃烧（`Inflame`）〔费 1〕。

Inflame (Uncommon, 1 energy, Power). +2 Strength.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/inflame.rs#L5)

<a id="card-invoke"></a>
## 唤起（`Invoke`）

**见过的实际奖励卡面** · 唤起（`Invoke`）〔费 1〕。

下一回合获得 2 点召唤和 2 能量，升级后两者各为 3。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/invoke.rs#L31)

<a id="card-ironwave"></a>
## 铁斩波（`IronWave`）

**见过的实际奖励卡面** · 铁斩波（`IronWave`）〔费 1，伤害字段 5，格挡字段 5〕。

Iron Wave (Common, 1 energy, 5 damage + 5 block).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/iron_wave.rs#L5)

<a id="card-juggernautcard"></a>
## 势不可当（`JuggernautCard`）

**见过的实际奖励卡面** · 势不可当（`JuggernautCard`）〔费 2〕。

Juggernaut (Rare, 2 energy, Power). Deal damage on block-gain.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/juggernaut.rs#L5)

<a id="card-jugglingcard"></a>
## 杂耍（`JugglingCard`）

**见过的实际奖励卡面** · 杂耍（`JugglingCard`）〔费 1〕。

Juggling (Uncommon, 1 energy, Power).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/juggling.rs#L8)

<a id="card-moltenfist"></a>
## 熔融之拳（`MoltenFist`）

**见过的实际奖励卡面** · 熔融之拳（`MoltenFist`）+〔费 1，伤害字段 14〕 / 熔融之拳（`MoltenFist`）〔费 1，伤害字段 10〕。

Molten Fist (Common, 1 energy, 10 damage, Exhaust). C# `MoltenFist.OnPlay` deals damage, then applies Vulnerable to the target equal to the target's own *current* Vulnerable stack (i.e. doubles it). Faithfulness-audit fix 2026-05-28 (bead `sts2-rs-1d56i`).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/molten_fist.rs#L8)

<a id="card-negativepulse"></a>
## 负能量脉冲（`NegativePulse`）

**见过的实际奖励卡面** · 负能量脉冲（`NegativePulse`）〔费 1，格挡字段 5〕。

Negative Pulse (Common, 1 energy, Skill, AllEnemies). Gain 5 Block, then apply 7 Doom to ALL enemies.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/negative_pulse.rs#L20)

<a id="card-noescape"></a>
## 无处可逃（`NoEscape`）

**见过的实际奖励卡面** · 无处可逃（`NoEscape`）〔费 1〕。

No Escape (Uncommon, 1 energy, Skill, AnyEnemy). Apply Doom to the target equal to `CalculatedDoom`: a base amount plus 5 per full 10 Doom already on the target.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/no_escape.rs#L29)

<a id="card-notyet"></a>
## 时候未到（`NotYet`）

**见过的实际奖励卡面** · 时候未到（`NotYet`）〔费 2〕。

恢复 10 HP，升级后恢复 13 HP。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/not_yet.rs#L16)

<a id="card-offering"></a>
## 祭品（`Offering`）

**见过的实际奖励卡面** · 祭品（`Offering`）〔费 0〕。

Offering (Rare, 0 energy, Exhaust). Lose 6 HP, gain 2 energy, draw 3.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/offering.rs#L14)

<a id="card-pactsend"></a>
## 契约终结（`PactsEnd`）

**见过的实际奖励卡面** · 契约终结（`PactsEnd`）〔费 0，伤害字段 18〕。

Pacts End (Rare, 0 energy, `AllEnemies` 17 damage).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/pacts_end.rs#L12)

<a id="card-perfectedstrike"></a>
## 完美打击（`PerfectedStrike`）

**见过的实际奖励卡面** · 完美打击（`PerfectedStrike`）〔费 2，伤害字段 6〕。

攻击单个敌人。战场各牌区每有一张带 Strike 标签的牌，额外伤害 2，升级后为 3。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/perfected_strike.rs#L51)

<a id="card-pillage"></a>
## 劫掠（`Pillage`）

**见过的实际奖励卡面** · 劫掠（`Pillage`）〔费 1，伤害字段 6〕。

Pillage (Uncommon, 1 energy, 6 damage). C# `Pillage.OnPlay`: deal damage, then a `do/while` loop — draw 1, continue while the drawn card is an Attack and `hand.Count < 10`. Faithfulness-audit fix 2026-05-28 (bead `sts2-rs-1d56i`). Gold steal half is out-of-combat scope (no enemy-gold surface at this pin).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/pillage.rs#L9)

<a id="card-pommelstrike"></a>
## 剑柄打击（`PommelStrike`）

**见过的实际奖励卡面** · 剑柄打击（`PommelStrike`）+〔费 1，伤害字段 10〕 / 剑柄打击（`PommelStrike`）〔费 1，伤害字段 9〕。

Pommel Strike (Common, 1 energy, 9 damage, draw 1).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/pommel_strike.rs#L5)

<a id="card-pounce"></a>
## 猛扑（`Pounce`）

**见过的实际奖励卡面** · 猛扑（`Pounce`）〔费 2，伤害字段 14〕。

Pounce. Cost 2, Attack, AnyEnemy. Deal `base_damage` and grant the player 1 stack of `FreeSkill` (next Skill is free).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/silent/pounce.rs#L9)

<a id="card-primalforce"></a>
## 原始力量（`PrimalForce`）

**见过的实际奖励卡面** · 原始力量（`PrimalForce`）〔费 0〕。

Primal Force (Rare, 0 energy, Self). Transform every Attack in the hand into a `GiantRock`.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/primal_force.rs#L20)

<a id="card-pyre"></a>
## 薪火之源（`Pyre`）

**见过的实际奖励卡面** · 薪火之源（`Pyre`）〔费 2〕。

增加 1 点最大能量，升级后增加 2 点。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/pyre.rs#L10)

<a id="card-ragecard"></a>
## 狂怒（`RageCard`）

**见过的实际奖励卡面** · 狂怒（`RageCard`）+〔费 0〕 / 狂怒（`RageCard`）〔费 0〕。

Rage (Uncommon, 0 energy, Self). Apply Rage power (gain block on attack).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/rage.rs#L5)

<a id="card-rampage"></a>
## 暴走（`Rampage`）

**见过的实际奖励卡面** · 暴走（`Rampage`）+〔费 1，伤害字段 10〕 / 暴走（`Rampage`）〔费 1，伤害字段 10〕。

Rampage (Uncommon, 1 energy, 9 damage + scaling). Each play adds +5 damage to subsequent plays of the SAME card instance. State persists in `combat_vars[RampageDamage]`. Deep pin-test target.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/rampage.rs#L7)

<a id="card-reap"></a>
## 收割（`Reap`）

**见过的实际奖励卡面** · 收割（`Reap`）〔费 3，伤害字段 27〕。

Reap (Common, 3 energy, Attack, Retain). Deal 27 damage. Upgrade: +6 (→33).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/reap.rs#L13)

<a id="card-reaperform"></a>
## 死神形态（`ReaperForm`）

**见过的实际奖励卡面** · 死神形态（`ReaperForm`）〔费 3〕。

Reaper Form (Rare, 3 energy, Power, Self).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/reaper_form.rs#L25)

<a id="card-rummage"></a>
## `Rummage`

**见过的实际奖励卡面** · `Rummage`〔费 1〕。

抽 3 张牌，升级后抽 4 张，再加入一张 Sadness 到手牌。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/fool/basic.rs#L254)

<a id="card-rupturecard"></a>
## 撕裂（`RuptureCard`）

**见过的实际奖励卡面** · 撕裂（`RuptureCard`）+〔费 1〕 / 撕裂（`RuptureCard`）〔费 1〕。

在自己回合遭受 HP 损失时获得 1 力量，升级后为 2。出牌带来的自身损失可在该牌结算后兑现力量。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/rupture.rs#L11)

<a id="card-secondwind"></a>
## 重振精神（`SecondWind`）

**见过的实际奖励卡面** · 重振精神（`SecondWind`）〔费 1〕。

Second Wind (Uncommon, 1 energy). Exhaust all non-Attacks in hand, gain 5/7 block per exhausted card.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/second_wind.rs#L31)

<a id="card-setupstrikecard"></a>
## 预备打击（`SetupStrikeCard`）

**见过的实际奖励卡面** · 预备打击（`SetupStrikeCard`）+〔费 1，伤害字段 9〕 / 预备打击（`SetupStrikeCard`）〔费 1，伤害字段 7〕。

攻击并在本回合获得 3 力量，升级后为 4。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/setup_strike.rs#L22)

<a id="card-severance"></a>
## 切断（`Severance`）

**见过的实际奖励卡面** · 切断（`Severance`）〔费 2，伤害字段 13〕。

攻击单个敌人，并向手牌、弃牌堆、抽牌堆各加入一张 Soul，抽牌堆位置随机。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/severance.rs#L25)

<a id="card-shrugitoff"></a>
## 耸肩无视（`ShrugItOff`）

**见过的实际奖励卡面** · 耸肩无视（`ShrugItOff`）+〔费 1，格挡字段 11〕 / 耸肩无视（`ShrugItOff`）〔费 1，格挡字段 8〕。

Shrug It Off (Common, 1 energy, 8 block, draw 1).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/shrug_it_off.rs#L5)

<a id="card-spiritofash"></a>
## 灰烬之灵（`SpiritOfAsh`）

**见过的实际奖励卡面** · 灰烬之灵（`SpiritOfAsh`）〔费 1〕。

Spirit of Ash (Rare, 1 energy, Power, Self).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/spirit_of_ash.rs#L27)

<a id="card-spite"></a>
## 怨恨（`Spite`）

**见过的实际奖励卡面** · 怨恨（`Spite`）〔费 0，伤害字段 5〕。

Spite (Uncommon, 0 energy, Attack, AnyEnemy).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/spite.rs#L9)

<a id="card-stampedecard"></a>
## 惊逃（`StampedeCard`）

**见过的实际奖励卡面** · 惊逃（`StampedeCard`）〔费 2〕。

Stampede (Uncommon, 2 energy, Power).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/stampede.rs#L7)

<a id="card-stoke"></a>
## 添柴（`Stoke`）

**见过的实际奖励卡面** · 添柴（`Stoke`）〔费 1〕。

消耗手牌，随后按消耗张数生成该职业的牌。升级后生成牌升级。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/stoke.rs#L24)

<a id="card-stomp"></a>
## 踩踏（`Stomp`）

**见过的实际奖励卡面** · 踩踏（`Stomp`）+〔费 3，伤害字段 15〕 / 踩踏（`Stomp`）〔费 3，伤害字段 12〕。

Stomp (Uncommon, 3 energy, `AllEnemies` 12 damage).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/stomp.rs#L5)

<a id="card-stonearmor"></a>
## 岩石铠甲（`StoneArmor`）

**见过的实际奖励卡面** · 岩石铠甲（`StoneArmor`）〔费 1〕。

Stone Armor (Uncommon, 1 energy, Power).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/stone_armor.rs#L8)

<a id="card-swordboomerang"></a>
## 飞剑回旋镖（`SwordBoomerang`）

**见过的实际奖励卡面** · 飞剑回旋镖（`SwordBoomerang`）+〔费 1，伤害字段 3〕 / 飞剑回旋镖（`SwordBoomerang`）〔费 1，伤害字段 3〕。

Sword Boomerang (Common, 1 energy, Random `base_damage` × `hits`).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/sword_boomerang.rs#L17)

<a id="card-taunt"></a>
## 挑衅（`Taunt`）

**见过的实际奖励卡面** · 挑衅（`Taunt`）+〔费 1，格挡字段 7〕 / 挑衅（`Taunt`）〔费 1，格挡字段 6〕。

获得格挡，对目标施加 1 层易伤，升级后施加 2 层。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/taunt.rs#L11)

<a id="card-thrash"></a>
## 痛殴（`Thrash`）

**见过的实际奖励卡面** · 痛殴（`Thrash`）〔费 1，伤害字段 4〕。

攻击目标两次。随机消耗手中另一张攻击，并把该攻击的折算伤害并入本张牌的后续伤害。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/thrash.rs#L12)

<a id="card-thunderclap"></a>
## 闪电霹雳（`Thunderclap`）

**见过的实际奖励卡面** · 闪电霹雳（`Thunderclap`）+〔费 1，伤害字段 7〕 / 闪电霹雳（`Thunderclap`）〔费 1，伤害字段 4〕。

Thunderclap (Common, 1 energy, `AllEnemies` 4 dmg + Vulnerable 1).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/thunderclap.rs#L15)

<a id="card-transfigure"></a>
## 重构（`Transfigure`）

**见过的实际奖励卡面** · 重构（`Transfigure`）〔费 1〕。

Transfigure (Rare, 1 energy, Skill, Self, Exhaust). Choose a card in hand; increase its cost by 1 this combat (unless X-cost / already free below 0) and make it Replay (play one extra time). Upgrade: removes Exhaust.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/transfigure.rs#L24)

<a id="card-tremble"></a>
## 战栗（`Tremble`）

**见过的实际奖励卡面** · 战栗（`Tremble`）〔费 1〕。

Tremble (Common, 1 energy, Enemy: apply 3 Vulnerable). Faithful to C# `Tremble.OnPlay` (`PowerVar<VulnerablePower>(3m)`, no Weak).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/tremble.rs#L7)

<a id="card-truegrit"></a>
## 坚毅（`TrueGrit`）

**见过的实际奖励卡面** · 坚毅（`TrueGrit`）〔费 1，格挡字段 7〕。

True Grit (Common, 1 energy, 7 block + exhaust a card). Upgrade adds +2 block AND changes the exhaust from random to a player choice.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/true_grit.rs#L33)

<a id="card-twinstrike"></a>
## 双重打击（`TwinStrike`）

**见过的实际奖励卡面** · 双重打击（`TwinStrike`）〔费 1，伤害字段 5〕。

Twin Strike (Common, 1 energy, 5 dmg × 2).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/twin_strike.rs#L5)

<a id="card-unmovable"></a>
## 坚定不移（`Unmovable`）

**见过的实际奖励卡面** · 坚定不移（`Unmovable`）〔费 2〕。

Unmovable (Rare, 2 energy, Power).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/unmovable.rs#L7)

<a id="card-unrelenting"></a>
## 无情猛攻（`Unrelenting`）

**见过的实际奖励卡面** · 无情猛攻（`Unrelenting`）〔费 2，伤害字段 14〕。

攻击单个敌人，使下一张攻击免费。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/unrelenting.rs#L8)

<a id="card-uppercut"></a>
## 上勾拳（`Uppercut`）

**见过的实际奖励卡面** · 上勾拳（`Uppercut`）+〔费 2，伤害字段 13〕 / 上勾拳（`Uppercut`）〔费 2，伤害字段 13〕。

Uppercut (Uncommon, 2 energy, 13 damage + Weak 1 + Vulnerable 1).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/uppercut.rs#L5)

<a id="card-viciouscard"></a>
## 凶恶（`ViciousCard`）

**见过的实际奖励卡面** · 凶恶（`ViciousCard`）〔费 1〕。

Vicious (Uncommon, 1 energy, Power).

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/vicious.rs#L7)

<a id="card-wahhammer"></a>
## `WahHammer`

**见过的实际奖励卡面** · `WahHammer`〔费 1，伤害字段 9〕。

单体攻击，伤害按当前卡面结算。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/fool/basic.rs#L28)

<a id="card-whirlwind"></a>
## 旋风斩（`Whirlwind`）

**见过的实际奖励卡面** · 旋风斩（`Whirlwind`）〔原生费用 -1，伤害字段 5〕。

Whirlwind (Uncommon, X energy, `AllEnemies` 5 × X damage). Energy-spending X cost — the card cost is X at play-time; engine spends all energy, and the damage scales with the energy spent. Deep pin-test target.

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/ironclad/whirlwind.rs#L7)

<a id="card-wisp"></a>
## 鬼火（`Wisp`）

**见过的实际奖励卡面** · 鬼火（`Wisp`）〔费 0〕。

获得 1 能量。

[v0.113.0 原生实现](../../../sts2-assets/engine-builds/rep12a1-v1/simulation/crates/sts2-content/src/cards/necrobinder/wisp.rs#L16)
