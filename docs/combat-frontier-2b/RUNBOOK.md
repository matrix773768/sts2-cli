# 如何检查这一版研究

## 数据边界与入口

本次续作基于 d7013349eaf5b58d655da97040f67199c3ee32d9，仓库分支 research/m1-rep-9d2a。旧报告、旧快照和原始动作带继续按[前段封存](../combat-frontier-2/CLOSED.json)校验。新目录只增加研究代码与文本证据。受控模拟、历史许可开发供体、从中单列的冻结迁移供体分别计分，正式评测与训练数据禁止混用。没有在线读取证明表的路径。

路径均以 sts2-rep 仓库根为起点。

| 资料 | 位置与用途 |
|---|---|
| 本次版本 | experiments/combat-frontier-2b 与 docs/combat-frontier-2b |
| 原数学程序与输入 | ../combat-frontier-2 以及 experiments/combat-frontier-2、experiments/combat-optimal-4 |
| 本次受控原件 | ../combat-frontier-2b，含 sea、physical、op4、centre、gate、transport2、review、paired |
| 本次原生原件 | ../sts2-assets/experiment-logs/combat-frontier-2b/run01，含 build、native、repeat、recheck、verified、partial、fail 和 faults |
| 基线原生原件 | ../sts2-assets/experiment-logs/combat-frontier-2/run01，复用冻结 TREE-10 和既有验证程序 |
| 两份本地交付 | ../CombatLab25/COMBAT-FRONTIER-2-NIGHT-EXTENSION-LIGHT.zip 和 ../CombatLab25/FRONTIER-2B-PAIRED-DEV.zip |

[总报告](REPORT.md) · [独立复核](REVIEW.md) · [本次原件清单入口](CLOSED.json) · [配对数据包校验值](PAIR-PACK.json)

## 只读核验

在仓库根打开 PowerShell，使用项目中已有的 Python 3.10、orjson 和 NumPy。配对数据复算脚本本身只需要标准库。这里不启动模拟，也不会覆盖已封存目录。

```powershell
$env:PYTHONUTF8 = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B experiments/combat-frontier-2b/read_pairs.py ../CombatLab25/FRONTIER-2B-PAIRED-DEV.zip
python -B experiments/combat-frontier-2b/audit_export.py
python -B experiments/combat-frontier-2b/archive.py check
python -B experiments/combat-frontier-2b/resume.py full
```

第一项检查包内清单，从每条候选重算方差、对应时间加总和控制倍率。第二项读取同一个配对包，独立核对逐候选均值、方差、倍率、计时和分组相关。第三项重建本次两处原件的完整 SHA-256 清单。第四项逐一核对上轮原件、仓库摘要和压缩包。轻量包路径保留仓库相对目录，SHA256SUMS 不列自身，另在包外写整包摘要。注意 .csv.gz 按 UTF-8 CSV 读，票据不能保存为浮点数。

## 复现实验时的依赖和顺序

冻结脚本保留当次时钟保护、磁盘保护和拒绝覆盖的语义。再次开展实验时使用新目录、新时窗和单独的许可清单。不要删除旧 closed.json 以复用原目录。原路径和摘要在 resume.py、INTAKE.json、各阶段 LOCK 文件及 build 的 pin.json 中。编译依赖沿用原有本地 Rust 工具链，原生侧借用 combat-resource-2 的 budgetport 和 TREE-10 辅助程序。没有从在线仓库补抓依赖。

1. 主试验由 complete.py 读取旧 LOCK-SEA 与原 D 侧动作，分 P、T、check、report 四步。P 一路，T 四路，物理回放先于逐格汇总。bench.py 从同一组可执行文件按序交错计时。verify_sea.py 从公开动作做分数正向累加，audit_opening.py 在不调用规划器的情况下读图反算各起手并调用冻结 OP4 作为独立真值。audit_study.py 从原始分片、菜单和 PERF 记录核对主结果。
2. prices.py、resume_order.py、choices.py、swap.py、payments.py 生成和重读严格条件价格。OP4 的 Q 分片第一行为状态与事件目录，后面是最终每状态菜单，retry 行只用于跟踪未闭合历史。时间线按第一次新揭晓重新决策，零代价与未决分开。
3. timing.py、return_lab.py、conversion.py、link_menu.py、transport.py 和 transport_read.py 依次对应来袭时序、余袋、转化、同菜单比较和直接反向移植。record_count.py 提供变长菜单的读取。原生域的假设与替换范围见 TRANSPORT.md。
4. centre.rs、residual.rs 与 variance_table.py 是条件方差和闭环对照，rerank.rs 与 gate_read.py 是分阶段规划。cash.py 读有限生命分布。audit_alt.py、risk_review.py、audit_controls.py 与 audit_cases.py 独立核算分数、死亡概率、时钟、触发与极端起手。完整策略原件在研究目录的子目录，表内长名 H_0_3_15_3、V_4_3_15_3、R_k_3_15_3 对应 H1、V4、普通 k 列。
5. 原生开发依次参考 FRAME、SUFFIX、POLICY、SHORT，NATIVE 为 105 场冻结合同。native.py 与 mirror.py 分开执行与验证。sentinel.py 对独立票据重算实体动作。audit_native.py 另从初次与反序原件、接受与拒绝复价记录重建分母和结果。
6. 共同世界见 BRIDGE、MATCHED、PAIR-EXTEND。bridge_checked.py、bridge_meter.py 和 matched.py 核对原版与计时版。extra_pairs.py 依次追加剩余票据，later_gap.py 保留未执行项和成功的同世界承诺。extended_read.py 仅按完整前缀 49 列计分。after_gap.py 把其余原件标为未计分。control_scale.py、pair_pack.py 和 read_pairs.py 生成并核查独立数据包。逐列定义见 DATA.md。

压缩包不包含游戏安装文件、原生可执行文件、旧模型或完整实体回放。仅凭轻量包即可阅读结果，重放计算还需要上述同版本本地资产。
