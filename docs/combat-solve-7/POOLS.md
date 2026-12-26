# 18 项能力的执行证据

单人铁甲 A10，G3 V0_113_0。依据父锁源码中的 sts2-content/src/cards/ironclad/specs.rs，按 ironclad_combat_generatable_specs 遍历 78 条红色注册定义，直接读各 spec 的 CardType、CardId、cost。独立读者再从单牌定义和 Rust 表对读。下表顺序就是筛取 Power 后的先后次序。普通与升级费用、层数、原生源码文件名、两种来源前缀和实际次数在 [POOLS.csv](POOLS.csv)。原生药水派发、随机源、hooks、combat_loop、cards、card_effects 的校验和取自父证据和 lead.gz，各自核对现存文件。

|序|牌|作用与层数，普通 / 升级|数学实现与可达限制|
|---:|---|---|---|
|1|AggressionCard|回合开始从弃牌回收攻击并升级，1 / 1，升级改变固有属性|powers.retrieve，按物理实例抽样。开局手牌已由原生给出，固有不重抽。升级类计入表长|
|2|BarricadeCard|跨回合保留剩余格挡，费用 3 / 2|powers.install、effects.start_guard，护甲高字节及 999 上限|
|3|CrimsonMantle|回合自损 1 并给 7 / 10 格挡|actions、enemies 和 grant_block，非出牌自损加力相交隔离|
|4|CrueltyCard|易伤增幅加 25 / 50 个百分点|actions 在乘区合并后取整，Bash 后打击验证|
|5|DarkEmbraceCard|每次消耗补抽 1，费用 2 / 1|on_exhaust、at_cleanup、dealing。虚无与一般消耗分开，禁抽时不补|
|6|DemonFormCard|回合加力量 3 / 4|actions、enemies 的 FORM，叠入力量，持续到战斗结束|
|7|FeelNoPainCard|每张消耗获得 3 / 4 格挡|install 与公用格挡，虚无提前给挡，清理不重放|
|8|HellraiserCard|打击入手时自动打出，费用 2 / 1|powers.draw_one、play。普通、双重、完美、准备和灰烬打击的目标路径。再开选择、递归抽取和反伤有额外限制|
|9|InfernoCard|回合失血 1，适用的己方损血触发 6 / 9 群伤|actions、listeners.burn、enemies。与 Rupture 交叉已撤回|
|10|Inflame|立即加 2 / 3 力量|actions 直接加 STR，后续读攻击，单列即时效果|
|11|JuggernautCard|每次获得格挡随机对存活敌人造成 6 / 8 非强化伤害|grant_block 和随机反击续步。多敌还有挂起攻击或跨相位时隔离|
|12|JugglingCard|每回合第三次攻击完成后复制一张，费用 1 / 0|complete_event、回合计数和复制打击增量。挂起牌需保留原实例，暂不合并|
|13|Pyre|后续回合加能量 1 / 2|actions、enemies 的 BONUS_ENERGY|
|14|RuptureCard|适用的自伤增加 1 / 2 力量|actions 在来源攻击后兑现，Hemokinesis 验证。回合自损相交隔离|
|15|StampedeCard|回合末自动出一张攻击，费用 2 / 1|forced.post_play、actions 强制结束。全表检查 can_force，禁止未实现的叠加自动出牌|
|16|StoneArmor|安装 4 / 6 层护甲，回合末给挡并减一|actions、enemies 的 PLATE 和 grant_block。用下一手减层观察|
|17|Unmovable|首个符合条件的出牌格挡翻倍，费用 2 / 1|grant_block 按出牌历史及层数比较。非牌格挡不消费，判定与当前同次出牌的多段共用|
|18|ViciousCard|施加易伤时抽 1 / 2|actions 的攻击路径，Bash、Uppercut、Thunderclap 核对。非攻击施加易伤暂不开放|

## 五层核验

1. 可识别。18 项原生基础定义与 18 个升级版都能绑定。药水只给基础版。四个新码 123 至 126。100 至 102 保持内核编号，适配器用局部别名绕过旧演示构筑限制，再按规范编号发给服务。
2. 可选择。18 × 17 × 16 等于 4,896 个有序菜单，对应 816 个无序集合。每个有序结果权重 1。全枚举正反票、三位置、跳过、越界、重复和错阶段。每项出现 816 次。药水在展示前扣掉，展示本身不安装能力。跳过无实体，未打出则本回合费用到期。手满入弃牌。
3. 可打出。受控 18 × 5，分别为自带基础、升级、药水即打、延迟与跳过。四个打出组均 18/18，跳过组无安装。生成实例标记 [0,13]，对齐前保留费用、牌区和饮药史。same-paid 和 same-free 反向打出同名实体，双层 Juggernaut 后再给挡。
4. 能生效。36 条双来源原生序列都观察到指定效果，包含立即加力和被动修饰。每项另用一组对齐其他字段、补偿初始费用的状态，核对安装后完整状态及全部一步合法后继。实际整战仅统计 [BATTLES](BATTLES.csv) 中的观察。不同入口、同一动作内的多次反应和搜索分支分别计数。
5. 能恢复。原始 16 个含药水入口各测 18 个循环菜单，每个三选和跳过，共 1,152 次后继报价。最终 15 个域保留 1,080 次，其中选择 810 次、跳过 270 次。每次选择再查临时费、合法免费打出和继续菜单。同项异位置及不同跳过保持相同状态。循环菜单是固定前缀下的数学检查。真实执行的 10 个菜单全部来自原生，均在三代表之外。另有 10 个开发根固定饮药后强制给出非代表结果、反向遍历两个分支，仅作夹具。

## 新能力的接入成本

公共层先完成供多个来源调用的格挡、消耗、抽牌及有序菜单。已有 FeelNoPain 改接同一安装与消耗通道，旧三个格挡能力从演示限定转为按交互准入。DarkEmbrace 层数登记后还需要虚无时点。Aggression 需要升级表和无放回回收，Hellraiser 需要逐张续步。后接的 Juggling 复用了安装、计数复位、打牌与复制容器，仍新增第三次攻击原语、安装前计数及完美打击修正。真正新接的四张都没有实现只填一行表就完成全部语义。旧纯累加效果可以共享登记方式，遇到新的时点或实体依赖必须另外验证。
