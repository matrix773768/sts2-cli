# 如何复算

## 复算代表改选

解压轻量交付包后，在同时含 `docs` 和 `experiments` 的目录运行。只依赖 Python 3.10 或更新版本的标准库。

```powershell
python -B -X utf8 experiments/combat-search-sharing-1/demo.py
python -B -X utf8 experiments/combat-search-sharing-1/demo.py docs/combat-search-sharing-1/PILOT.json
python -B -X utf8 experiments/combat-search-sharing-1/demo.py docs/combat-search-sharing-1/SPOT.json
```

第一条命令使用 EXAMPLE.json 中事后挑选的留出案例。第二条用独立于留出组的开发案例。文件列出根公开手牌、逐候选路径、真实和受托质量、已经计算过的子树值以及可核对的 R12 列。程序从孩子价格开始，分别重新计算两种整行动的报价、主树首选及 R12 最终选择，再检查与保存结果一致。复价使用的列按实际阶段读取。结算和独立续战统计单列并在最后显示，不输入搜索公式。这里无法从根的数字重建整棵树或原生战斗。

## 本机材料

- 主工作区分支 `research/m1-rep-9d2a`。基点 `6fa0e2a50ae782911455fe9bf4f51c618f5a4f7c`。旧基线 TREE-12 的 b7，DRAW-2 的 e2。正式配置、两套权重、编译工具、Rust 规则及依赖均从旧封存核对。没有新建游戏种子。
- 本轮目录 `../sts2-assets/experiment-logs/combat-search-sharing-1/run01` 相对仓库。sample.json 登记供体和入口，start.json 登记依赖，freeze.json 在首个留出决策之前写入。后者 SHA-256 为 `dd33684ca303461c6381e4798bf1863a2a0705dcaa1bd672066f7065f1270761`。冻结时刻源文件也保存在 frozen-source.gz，游戏程序有各自 bin 子目录、生成源码及 pin.json。旧 b7 与 e2 保持原位置。
- 大量逐步原件只留本地。base 为原 b7 轨迹和共同请求，native 是原生从头重搜，fixed 是固定探查点，detail 是完整逐节点证据，matrix 是分阶段复价列，price 是另一个随机域的评分列，cont 是配对强弱续战。区分 full 与 cheap、计划表中的片段索引和每块的偏移量。grid、guess、restricted 和 prediction 依次为研究参照、只看已付费浅价、只看部分浅价和研究回归头的预测。score 在预测提交后生成。barrier 是至多三张牌的脚本图，order 为实际按预算调用规则的结果。每个受控作业有同级 jobs 记录。保留未完成的开发尝试和运行时命名冲突留下的临时证据。
- 同机完整性检查不调用求解器。执行 `python -B -X utf8 experiments/combat-search-sharing-1/sealss.py verify` 核对总清单、逐件散列、轻量包 CRC 和版本。封存后不再运行任何写入该目录的研究作业。

## 运行顺序与解释

下列为复现实验的入口索引。运行本地研究需要既有授权的资产库、模型、Windows 工具链、项目 Python 环境和冻结版本。轻量包不带这些大件。作业都通过 `python -B -u -X utf8 experiments/combat-search-sharing-1/job.py` 加一行参数启动。继续实验应另设输出目录并保留原封存。逐作业参数、时间和结果见 JOBS.csv。

| 工作 | 入口 |
|---|---|
| 前置核验、登记、旧例 | `envss`、`panelss plan`、`panelss history` |
| 生成研究程序 | `buildss grid2`、`compactss make mc1`、`buildcont judge1`、`buildduel release1`、`tracecase make trace1`、`barrierss make local1`、`orderss make route1` |
| 开发及调整 | panelss base，gridss，tickets，revealss，fixedss，strongss，onliness 和 battlesss。不同阶段的旧原型以各自生成源码及可执行文件为准 |
| 留出锁及实战 | `lockss`，再 `battlesss run release1 held held locked 0 3`。另起进程做 `coldss run held held 3` 及 `coldss final held held` |
| 树的独立重放 | `fixedss run diag release1 held hf 0 58000 6407 21312 0 3`，另六种布局见 LOCK.md。tracecase 全体 519 根，backcheck 与 traceledger 分别从子节点向上恢复价格和访问概率。eventss 核对公开回合号 |
| 复价 | `matrixss run judge1 held hm 0 3` 和 `fixedss run prices held hp 0 768 2 3`。riskss 与 contest 只对规定的行列收费。独立评分列不参与提出候选或是否采用 |
| 强续战 | strongss plan 在获知分歧、尚未取得独立强续战结果时登记片段。strongss run 先开 4 列，balance 按这些列的耗时调度不相交的根编号余数类，最多并行三路。相同条件也运行廉价续策，impactss 汇总，repeatss 另取扰动重新执行 |
| 隐藏报价 | `gridss run grid2 h48 held 48 14500 0 0 3`。tickets、sparse predict 和 learnss predict 单独向子进程提供可见字段，先得到探查位置，再回给所查改价。三份提交均落盘后再评分。预测子进程不接收种子、文件名或未买入报价 |
| 有限集合 | smallH 遍历 H 已走决策，certss 验两张牌，barrierss 与 orderss 测三张牌加一次停止。mcH 经 compactss 单独采集，目标分组呈现 |
| 回顾诊断 | diagnose 的 125% 独立加深、串行慢例、额外复价强续战，见 DIAGNOSIS.md。补充比较不改冻结选择 |
| 补充解释 | spotss 选定七例后强弱续战各 160 列，casestrong、caseplay 和 examples_ss 记录。splitss 按 R12 转向分类，debitss 分开干预已定位质量和代估质量，flowss 匹配原生首次分歧，spotproof 独立复核 |
| 交付 | sumss、forecastss 和 impactss 生成表，examples_ss 保存可独立运行的切片，auditss 在另一进程交叉复算。对照 REVIEW.json 和 FREEZE.json |

## 调试记录

早期网格程序把最后一位的浮点差也当作排序错误。核对引擎后改为指定索引与保存值精确相同，且相对最小值偏差最多 1.01×10⁻¹¹ HP。保留原并列处理和旧输出。开发期间还修正了分析脚本缺失导入、一次跟踪命令参数顺序、研究模块与旧同名模块冲突。调参整战中，三个复核进程得到相同的系统时间戳，两个在创建各自目录时退出。将进程号并入本轮目录名，保留已完成的 50 个入口，随后补齐其余 98 个。没有因此更改选择、评分或登记分母。

最后的冷查曾把两种程序之间的浮点加和也要求逐位相同。fast 跳过重算，same 逆序重算一次，同一算式的末位会变。保留这次失败记录，仅把 fast 与 same 的跨版本菜单报价检查放宽到 8 个浮点间隔。实际 6 处有差，最大为 2 个间隔。候选序列、其他字段、选择、R12、节点、燃料与试探数仍逐项相同。同版本的两份隐藏顺序扰动仍要求逐位相等。额外核查的数据与失败退出都进入最终清单。

## 对照表和封存

第三条示例命令使用 SPOT.json。其 extra 字段为另开随机域的条件复查。七例是查看主结果之后选出的，适合解释单个决定，不能拿来估计总体胜率。SPOT.csv 同行的 du48 和 se48 统一引用原先 48 列强续战，method 仅区分后加的 160 列。

- DECISIONS 每行的 old、new 指主树首选，加 12 的两列指实际承诺。HC_DETAIL 中 hf@2@2 为标准、hf@12@2 为共享，把末位换成 1 即 R12 前。标签 hn 和 hplus 另跑调度，分别取消优先、独立增算 2%。RC_DETAIL 的 base 为标准，rank0 和 rank1 均有额外核验。所有明细表只在两段不同的地方保存续战。全样本统计补回相同决定的零差。
- 未把开发文件、二进制、原始快照或世界种子带进 Git。JOBS.csv 保存本轮受控作业的起止依据和命令参数。FREEZE.json 对应首次留出搜索前的程序。保留冻结源码的逐字存档，交付脚本 buildonline.py 与 compactss.py 各移除一个行尾空格。sealss 分别比对全部原始散列、精确文本差异与两份语法树。恢复冻结时的按字节校验需使用 frozen-source.gz 对应的原始文本，复演应使用单独副本。
- 本机先运行 sealss.py prepare 汇总复核和作业，再运行 sealss.py seal 生成轻量包和 inventory.gz，重新读回并第二次执行 verify。closed.json 给出归档件数、字节数、用时与轻量包摘要。清单计入独立研究目录下的逐件数据和外层 jobs，排除锁、清单本身、封存凭据和另列的轻量包。压缩包内 SHA256SUMS 覆盖所有轻量文件。

## 后加的局部搜索复算

在轻量包根目录运行以下命令。只用标准库。两个示例使用真实原生规则转移的记录，从空提示开始，按概率从大到小逐手执行。输出中的 path 是当时合法菜单的下标，空数组表示在指定预算内没有找到可核验的零实付解。脚本不能推断尚未生成的规则分支。对每个分布的总试探数和找到的概率质量也可复算。

```powershell
python -B -X utf8 experiments/combat-search-sharing-1/route_demo.py
```

独立复演程序 guardcheck 使用 654 组合法分支记录重建直接搜索、脚本优先和先筛必要牌三种策略。主表 ROUTES 的编号 2 表示保留停手优先。后加实验 SUFFIX 的 requires 则表示整条路线的牌面筛选，使用另一份研究程序 route2。两边的直接和脚本优先作同条件交叉核对。其余诊断由 deststrong 在共同条件上补算，结果在 DEST_STRONG 及 DEST_CHANGED。域 71 只给之前未生成条件的根使用。原始主表仍保持 48 列。

flipss plan 从 FIRST_COMMIT 选出所有五个胜负翻转，在原生与 b7 公共前缀、实际候选和承诺串一致时注册。flipss play 使用独立条件执行，flipss verify 对齐共同列。REVERSALS 的 winner 和 actual 为原生胜负差与原生结算差，mean、se、hp 为新条件下平均 ΔU、配对标准误和 ΔHP。仅用于解释已发生的翻转。

## 表的辅助口径

- SPARSE 中 n 为不同根数，四个旋转均保留。abs 是候选价差绝对误差，regret 是在同种成本参照下选错的损失。带 48 后缀的列回到全表积分。TRANSFER 中 deep 与 v 都在另开的 768 列比较，前者为全表深价首选相对浅价的效用变化，后者为本方法相对浅价的变化。
- FORECAST 的 hidden、physical、sent、better、worse 按两侧分别加权再平均。完整分布用真实质量，未闭合使用积分权重，不能直接解释成遇到某张牌的实际概率。DECISIONS 的 unresolved 是传播主树首选最终落入空白的质量。REACH 的 propPhysical 是取到具体手牌、接受估值的质量，propProxy 是这些手牌代估的空白。EVENTS 的 preHitPositive 按实际代码指进入更晚回合且生命低于根。
- SPLIT 的 preserved、removed、created、revised 是相对原主树分歧的去留。各分组的 contribution 指组内效用总差除以 519。同组内可加，不同分组维度不可相加。DEST 的 physical 与 proxy 只改变接收者。两个版本继续使用原有来源对其自有空白的限幅。DEST_STRONG 的动作由固定树反事实重算，不用于推断实时成本。
- ROUTES 与 SUFFIX 的 found、helped、hurt 是跨多个质量为 1 的分布求和的结果。rate 或 share 是可解质量中的发现率。SUFFIX 的 gain 是与原脚本提示相对的每分布平均发现质量增量。局部计时使用新旧各自完整的一批，比较同一张表的相对值。
