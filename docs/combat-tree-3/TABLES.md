# 表格与证据索引

每个编号都从零起。world 为原始世界，entry 为入口摘要，ticket 为该入口的评价条件。0 取原始流，另三条为配对流。表格以 UTF-8 存储。world 请按字符串读取，以免电子表格丢失长整数精度。used5 仅指该轮准入组是否曾被 NNUE-5 数学或原生对照选中。

## 臂和范围

|代码|含义|
|---|---|
|P / r|成熟原策略 / SOLVE-8 强对照|
|E / M / m|E58 / M50 a51 / M50 a173|
|B / A / N|B1 96 次试探 / 整组自然边界换价 / 不换价 M|
|U / u|B 同树有限实际生命读头 a51 / a173|
|H / V|B 上限 1,400 / 同档 a51|
|两个字母|第一个给出起始承诺，第二个接管其余战斗。CASES 中起点改为指定分歧处|

Normal 为 transfer 与 review 联合。Weak 单列。original 和 weak0 只看原条件。high 和 high-first 只看 review 原条件。first 是全部 Normal 首段干预，changed 限 B、E 首段不同，closed 限首根 B 完成，allPure 限整战每根 B 完成，后者随条件变化。各切片会重叠，不可相加。u 与 V 仅用于指定的同树或首段复查。部分控制臂只跑原条件。

## 读取顺序

|文件|用途|
|---|---|
|[PLAN](PLAN.csv) 与 [PRIMARY](PRIMARY.csv)|从锁单独立生成的 384 条主比较键，以及从行动原件读取的 E 和 B 实绩。old 为 E，new 为 B，均有同入口 P 计时。可直接输入 kit 的 paired3.py。|
|[WORLD](WORLD.csv) 与 [PAIRS](PAIRS.csv)|逐世界差与聚合重抽。hp、win、drug 为 new 减 old，paid 为共同存活的 old 减 new。saves 和 lost 为救回和丢胜场数，common 为双活条件数，worst 是最差单条件，minimum 为最差世界均值，trimmed 删去 max_abs 世界。|
|[GAMES](GAMES.csv) 与 [COST](COST.csv)|逐场自主执行与汇总，wall、cpu 为毫秒，paid 为实付，drug 为喝药量，pure 只适用于有逐根完成标志的臂。ratio 为对同票 P 的比，ratioE 为均时之比。over 是单场超过 20 倍 P 的次数。|
|[SERIAL](SERIAL.csv)|同组复跑的逐场时钟和顺序，结果没有再进入样本。|
|[SWITCH](SWITCH.csv) 与 [DIVERGENCE](DIVERGENCE.csv)|整战首次分歧、首段交叉与原生决策。div 为首次不同决策，−1 表示无分歧。at 为此前物理动作数。via 为该次 B 的报价来源。后表只列 Normal 存在分歧的条件，shared 表示 E 的首选也在 B 共同菜单。eb_paid、ee_paid 是 E 对两条路线的回传，bb_hp、be_hp 是 B 的预计结算。|
|[FROZEN](FROZEN.csv) 与 [OVERLAP](OVERLAP.csv)|每个入口初始首段。前表 A、B、H 为完成标志，C、U、u 为成功时的首选编号，path 为实际承诺路径。后表限 Normal，prior、post 是数学树原价和回传的首选编号，restricted 只在已有回传中限制首选到共同菜单，没有重建树。tie 为并列首位项数，expanded_diff 为共同项中仅一方继续扩展的个数。|
|[ALLOCATION](ALLOCATION.csv)|E、M 各自完整首根菜单。ix 为本菜单索引。prior、post、crossPrior、crossPost 为 HP 量纲的实付类代价。E 树换 a51，M 树换 a173。open 是根动作展开的提交顺序，0 表示未打开。first、cost、added 为追加扩展首次提交序、当时工作量、追加计数，沿用 NNUE-5 的 EX5 事件。D2、D3 是原树对应深度到达质量，与第几个 C 无关。|
|[ROOTS](ROOTS.csv) 与 [COVERAGE](COVERAGE.csv)|自主执行的 A、B、U、H 根级记录及汇总。played 是承诺编码，trial 计原生试探，ms 含兜底，closed 为整根完成。空计数表示没有发生，未闭合根中间遇到的 C 不能算有效报价。汇总 C、terminal、quotes 和 negative 只计成功根，attempts 含失败。|
|[MASS](MASS.json.gz)|JSON 的 columns 与 data 按位置对应。每个自主根的每个候选单列，C、terminal 按该候选后 B 列的内层最优行动加权，approximate 为 0。U 列独立选内层行动，不共用 B 的价格。失败根每项 uncommitted 为 1，代表整根不可提交，不能据此推断完全没做过试探。失败路径查对应原记录或 ROOTS。不可跨候选求和解释为概率。|
|[RECOVERY](RECOVERY.csv) 与 [CASES](CASES.csv)|两种生命指标不一致或涉及死亡的全部原始行，以及两个事后局面的额外复测。saved 在死亡行仅为扣血账本之差，排除于共同生还统计。|
|[TREE](TREE.json.gz)|可冷载的抽牌树、逐叶盘面、原生分支请求、归档结果。详见[逐叶案例](CASES.md)。|

外置结果包的 evidence 下有 `lock.json`、`fixed/组/编号.gz`、`plays/组/编号-条件.gz`、`high/`、`correct/`、`audit/`、`repeat/`、`case1/`、`depthwide/` 等。原始 plays 不覆写，读合并版本用 `repair3.merged`。每次提交可沿 decisions → path → codes → tape → moves → events 核对到最终 settled。完整逐枝树保留于开发探针、各组首批诊断和选定案例，普通执行只存聚合和动作记录。
