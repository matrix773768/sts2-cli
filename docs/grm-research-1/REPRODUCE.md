# 怎样重读、复算和恢复 GRM-RESEARCH-1

[研究首页](REPORT.md) · [方法与成本](METHOD.md) · [独立验收](ACCEPTANCE.md) · [资产账本](RESOURCES.md) · [运行状态](STATE.json)

本轮已经关闭。下列复算入口只读，既不需要恢复 BV9，也不重新出一批题。请保留 Python 断言，勿使用 `-O` 或 `-OO`。命令以 PowerShell 为例，工作目录为 Git 仓库 `sts2-rep`。脚本通过自己所在目录定位清单。也可将 `$r` 指向已展开的轻量包，并在使用外置文件的命令末尾补 `--data $data`。

## 1　只有仓库也能做的检查

```powershell
$py = (Resolve-Path '..\rep3e-build\venv\Scripts\python.exe').Path
$r = (Resolve-Path '.\docs\grm-research-1').Path
& $py -B -X utf8 "$r\handoff\verify.py"
& $py -B -X utf8 "$r\verify_release.py"
& $py -B -X utf8 "$r\verify_cards.py"
```

Python 3.10+ 标准库即可。可替换为本地等价解释器。第一条核对六个附件成员。第二条从 [封条](SEAL.json) 验轻量清单、文件长度与 SHA-256、原件、外置索引、计划、冻结代码和权重摘要。再从按格整数重算 Flat 59,713、Bind 73,920、Bind96 72,062，分母各 73,920，逐条重放 [手算题](exam-examples.json) 的 9 份程序、栈和计费。第三条使用 [两组真实牌例](card-examples.json) 核对预测程序所选手牌、出牌前缀、合法性和原生端点的两种压力收益。

牌例中 `add` 的 0 表示原手，1 或 2 是选相应额外候选。`submitted` 按手中从 1 起的位置顺序使用，空串停手。第二例标出的 `prefix=12` 已经发生。七个数依次为能量、敌 HP、敌格挡、我方格挡、力量、敏捷、自身 HP。主文中的两个案例来自事后解释，不能独立计算总体比例。

## 2　外置数据在本机时

```powershell
$data = (Resolve-Path '..\sts2-assets\experiment-logs\grm-research-1\night01').Path
& $py -B -X utf8 "$r\verify_release.py" --data $data --external --regenerate --recount
& $py -B -X utf8 "$r\verify_metrics.py" --data $data
& $py -B -X utf8 "$r\verify_cards.py" --data $data --external
& $py -B -X utf8 "$r\verify_weights.py" --data $data
```

- `--external` 校验 [EXTERNAL.json.gz](EXTERNAL.json.gz) 的 14,477 个文件，1,306,432,055 字节。`--regenerate` 仅用原随机键，在内存重建同一个原始题库，要求逐字节一致、23,736 个祖先标识唯一、与公开库无重合。`--recount` 从原始答卷重演 3,023,328 次执行，核真值、全部计量、逐题位和按格计数。后者需要 NumPy。见[原始重读回执](readback.json)。
- [verify_metrics.py](verify_metrics.py) 从原始计分矩阵重新配对，核查冻结时点、组别、四答、保留和适应等各表，并复算每个主要对照的 5,000 次重抽区间。预期 `OK 3023328 105 1512`，详见[统计回执](statistics-verified.json)。使用 NumPy 2.2.6。该脚本与当时的[独立真值实现](audit_exam.py)分开。
- [verify_cards.py](verify_cards.py) 的 `--external` 从两个原生签名的压缩原始流重建三组开发案例。核对每个节点的合法后继和公开状态，核对已提交的预测和实际选牌。对应后继测量 672 根、多作用组合 1,152 根、固定前缀 576 根，每根三种手牌。复算每组核心两方法的全树和执行。首项保留 144 根未决。只读取保存记录，不调用原生进程。其余消融和支持重建记录分别见 [state_audit.py](state_audit.py)、[sense_audit.py](sense_audit.py) 和 [sense_recover.py](sense_recover.py)。
- [verify_weights.py](verify_weights.py) 默认只载入 Bind、Bind96 的 70 份 JSON 模型。严格检查输入、权重和既有动作散列，只用公开题面进行首次解码，仅为合法 `LOOK` 回传警报并续写。逐题比较 1,285,760 个常规指令序列和实际批处理调用数。此入口不接触数值真值。

**需要重放神经模型时**，保留原 PyTorch 2.12.0+cu130 和 CUDA 环境。在原机上执行以下命令会同时核对三个方法的 105 份检查点，合计 1,928,640 份常规提交，实测约 201 秒。该入口不对新词更新。原机相同批形状下要求每条动作相同，换硬件或库版本时数值差异不能静默忽略。见[冷载回执](weights-readback.json)。

```powershell
& $py -B -X utf8 "$r\verify_weights.py" --data $data --cuda
```

适应提交的验证另在正式批次完成。原始首课末、第三课末两个常规截点和抽选适应项冷载合计 84 包，801,864 份。全量逆序复核重新构造各独立适应副本，检查词典、已提交流的神经每个前缀选择、更新量和旧词，覆盖 1,617 包，见[控制器审计](control-audit.json)和[逐包记录](tables/exam-controller.csv)。这些是不同覆盖口径，含重复，不能累加成实验证据量。

图表数据为 CSV。若系统已装 Pillow 和 Windows 微软雅黑字体，可用带 Pillow 的 Python 运行 `python -B -X utf8 .\docs\grm-research-1\figures.py check` 比较本机同一渲染环境下的图。图文件不参与计分。

## 3　当时的运行目录及恢复点

研究目录 `GRM-RESEARCH-1` 与 `sts2-rep`、`sts2-assets`、`rep3e-build` 同级。它和外置 `night01` 均保留原样。`lab.py` 要求位于该研究目录并且以它作为当前目录，临时文件定向至其 `tmp`。受管入口依赖原始时间、仓库起点、AC 和磁盘水位，且由封条与终验冻结锁防止重复启动。以下仅记录当时的故障恢复流程，关闭后使用前两节的只读重放。

|阶段|当时的命令参数与恢复规则|
|---|---|
|准备|`lab.py` 核对基点，`plan.json` 和 `plan.sha256` 绑定公开协议与隔离题库。早期 `public` 仅保留作纠错证据，实际数据只读 `visible`。|
|Flat|`fit.py flat confirm 85009` 为单种子示例。其余按 [plan.json](plan.json) 顺序，省略末项读取全部登记种子。之前若中断，按相同命令从该种子最大已完成的数字回执恢复。`fit.previous` 验 SHA，读取 `learn/flat/<seed>/<step>.pt` 的 weights、adam、rng、cuda、step。用 recipe 的种子和流摘要还原同一批次顺序。跨课重新建优化器，课内带动量恢复。|
|Bind 两组|`fit_bind.py` 在候选锁下按 `bind/<cap>/<seed>/<五位步号>.json` 缺项重建，cap 取 0 或 32。每次用同一有序教学前缀，保留原训练数据及所选索引摘要。|
|冻结前验真|`training_check.py training` 检查七条抽样流、全部 105 个检查点并从示范重建 70 个归纳模型。`training_check.py restore` 从 2,048 至 2,304、6,144 至 6,528、10,240 至 12,288 重放七个种子。21 段、18,816 步，模型、优化器和 CPU/CUDA 随机状态全同。|
|终验|`freeze.py commit end-development` → `keeper.py live` → `respond.py live emit` → `respond.py live repeat` → `control_proof.py live` → `judge.py live` → `audit_exam.py live` → `statistics_exam.py live`。输出以写完且哈希一致的答卷包为恢复边界。打分前无分数反馈。|
|揭晓后|`post_exam.py live` 和 `audit_transfer.py live` 只复核既有提交。随后独立重读、资产核验与归档。原题、适应副本和参考输出不回流。|

[训练重构](training-verified.json) · [恢复结果](restoration-verified.json) · [逐段初末摘要](tables/training-restore.csv) · [预先冻结的环境](plan.json) · [候选与配方](candidate-lock.json) · [逐权重身份](freeze.json)

## 4　按资产查找

- `visible` 保存训练和开发数据。`vault` 只保存本夜独立题及原随机键。`accept/questions.gz` 是向控制器发送的公开题面和由包装器保管的警报。`accept/train*.gz` 与 `challenge*.gz` 是各词的示范与查询。`output` 与 `scored` 按方法、种子、时点、任务定位动作和逐题矩阵。`general` 包含常规与四答，`w<词号>-<剂量>` 为适应，`predictions.json`、`cold.json`、`scores.json`、`validation.json` 留存验真。
- `induction`、`inverse-fit`、`five`、`reuse` 保存开发模型或断点。`exact`、`tournament`、`compose`、`fork`、`joining`、`eight` 等存数值验证。`turn` 存两份签名的原始输入与回放，`response` 和 `multiple` 存预测、公开投影和评价。每项原始分母、协议、复算脚本见对应小结。[各区索引](tables/assets-areas.csv)
- [轻量清单](MANIFEST.json) 含外置索引和此目录除清单、封条自身外的文件。另存 `sts2-assets/experiment-logs/grm-research-1/release/GRM-RESEARCH-1-light.zip` 及同名 `.sha256` 旁证，内容同本轮 Git 子目录，不内嵌外置数据。若从 ZIP 恢复，先在新目录核旁证、再运行第 1 节。严禁拿新一轮试验覆盖原身份。旧 GRM-5 私有题不在本包中。
