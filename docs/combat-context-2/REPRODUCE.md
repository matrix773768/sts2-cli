# 本地复核与重新运行

工作分支为 `research/m1-rep-9d2a`。基线提交 `dba20db407781e1c39d37d790980d4065ed8258e`。环境为 Windows，本地离线 Rust 依赖、原生规则和获准研究资产均需保留。仅复制轻量包不能完成原生复演。

## 已有封存的只读核验

从 sts2-rep 根目录运行下列命令。核验器持有本轮目录锁，复查冻结输入、全部轻量文件、重件清单与交接包完整性。工作区如果已转到其他分支，需要在原研究分支的对应副本核对。

```powershell
python -B -X utf8 experiments/combat-context-2/sealactive.py verify
python -B -X utf8 experiments/combat-context-2/tally.py trial
python -B -X utf8 experiments/combat-context-2/transfercheck.py
```

本轮重件在仓库旁的 `sts2-assets/experiment-logs/combat-context-2/run01/`，入口有 `closed.json`、`inventory.gz`、`review.json`、`plan.json` 与 `freeze.json`。上一级有 `COMBAT-CONTEXT-2-HANDOFF.zip` 与作业回执。交接包内 SHA256SUMS 覆盖代码与文档。未包含策略权重、供体原件、可执行文件或未来牌序。

## 重建顺序

原作业只允许在空的新输出目录中重建。写入器拒绝覆盖已有证据。重建时另建研究副本，保留冻结输入和对应版本的历史目录，重新指向专用资产位置。包含时间、路径或机器状态的凭据摘要会变化。原验收版本和实际结果以封存摘要为准。不得将复测世界加入训练。

1. 以 [作业次序](JOBS.csv) 中 args 列为准。每个阶段均从仓库根调用 `python -B -u -X utf8 experiments/combat-context-2/job.py` 并在末尾附相应参数。活动作业互斥，子进程加入同一个 Windows Job Object。启动、停止重作业和硬底线取 75、72、70 GB，作业总内存上限 6 GB，保持交流电且空闲物理内存至少 4 GB。盘余按十进制。
2. activeenv 核对版本、资格、原任务书与补充说明，先跑附件的合成和历史检查。固定依赖包括 CONTEXT-1 的原权重、SEARCH-SHARING-1 的 release1 与 judge1、TREE-12 的 b7、TREE-10 的 confirm1 和 P 的原生宿主。保护集只检查别名清单，不打开其结果。原生准入、环境和控制器均不读取复测结局。
3. compileactive 生成 q1。hostactive 和 pilotproof 复原旧程序、双头数值及隐藏变换。stages 先登记题集与位置，再做开发分叉、成本反序和纯 fit 复查。payoff 先 bind 再 score 和 again。buildtransfer 生成 tr1，nativego 先导核对原生路径，bridge 和 pairs 独立复查 μ。profileq 仅做成本拆分和强制中断，不参与竞赛。
4. lockactive 写入清单和锁后，retest 分 trial、inverse、shadow 三次提取。payoff 锁首段，score 使用每四列一块的增量文件，again 更换隐藏状态并倒转绑定顺序。nativego 保留独立 M 回归和整场 main、inverse、cold。技术副本 pair 另收费，不代替实用臂。三个本地配置的任何变化均不能覆盖此次复测。
5. rootreport、battlereport、figure 生成轻量表和图。secondread 的 control 和 scores 从原始回执重算，finalreader 对原生计时、用药、结算与供体做第二次核对。作业全部退出后，不经 job 包装，调用 sealactive 的 prepare、seal、verify。提交仅含本轮实验和文档两个目录。

## 读表

- [逐根](ROOTS.csv) 以 H 决策根为一行。[分叉](BRANCHES.csv) 中 pre 为 R12 前，final 为包括 rank 最后确认在内的最终承诺。风险列保留原始入围与轨迹。首段路径是从同一公开前缀开始的本地动作索引序列，须配合供体档案与前缀验证。
- [续战列](PAYOFF.csv) 同一根的每种不同承诺一行，保留 8 列选点与 16 列计分的 U。全同的根没有重复模拟，仍在全部预选根中计零。完整菜单、动作绑定摘要和条件编号位于重件 `*-bound.json`。
- [来源分布](CENSUS.csv) 和 [查询](QUERIES.csv) 保留机会、首选和真实付费工作。深价逐行动向量、第一名、手牌公开摘要、绑定序列与动作前实付存于 `medium/` 和 `trial/` 各根的 runs、s、ss、orders。实际查询前有 snap、before 和 order，执行后才有 paid、hit 与 after。完整候选表在 restore 和 shadow 中。未查位置没有深价。重复选择同一根的记录不增加有效供体数。
- [收益与时钟](RESULTS.csv) 里 mean 是相对 same 的根等权 ΔU，two_way 是有反序配对的平均毫秒。开发期详细日志、恢复分支与单向计时不拿来证明等时。[直接比较](COMPARISONS.csv) 包含供体敏感性。[整战](FIGHTS.csv) 的 paid 是累计实付，hp 是结算生命，drinks 计用药。主轮与反序秒数逐行保存。房型表中的 joint_paid 为双方共同生还时相对 T 的实付差，数值越低越好。
- 独立读者共享底层规则和历史回放组件。离线统计、筛选、时钟汇总与归因既不输入决策进程，也不打开新环境结果供训练。

## 补充核验文件

pathcheck 逐步解码已经登记的行动绑定，bindingreport 把同名、升级、费用与目标写入 [绑定明细](BINDINGS.csv)，并另列 [有限分叉可达空间](OPPORTUNITY.csv)。RESULTS 的 offline 与 optimistic 是事后选法，不产生在线分叉、计时或探查记录，相关计数字段按空记录汇总为 0。其正式选点次数、同批最优及独立得分请读 OPPORTUNITY。single_no_stop 只含原调度和单次查询，single_stop 另允许立即停止，active 加入多次查询，all 还包含低预算、复价和消融等全部已登记臂。
