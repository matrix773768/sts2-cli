# 只读复算与断点恢复

[报告](REPORT.md) · [方法](METHOD.md) · [原任务](handoff/GRM-BIND-1.md) · [资源](RESOURCES.md)

## 轻量复算

解压 GRM-BIND-1-light.zip，进入含本文件的目录，或进入仓库 `docs/grm-bind-1`。使用 Python 3.10 以上，不加 `-O`。第一条仅需标准库，第二条执行附件的原始自测。

```powershell
python -B -X utf8 offline.py
python -B -X utf8 handoff/kit/check.py
```

轻量包包括 126 张逐侧位图、全部逻辑成绩文件索引、签名操作表的指纹和逐阶段读数。`four-sides.json.gz` 的键是 `面板_级别_剂量_K_处理@方法`，每个值为十六进制，按种子顺序拼接，每字节最低位在先，两组四答占一个字节。半字节等于 15 才计一次四答全对。用此规则能直接重算主比较、历史曲线、各预算和保留，不需要父模型。区间另用原机外置得分复算。

| 用途 | 入口 |
|---|---|
| 逐级与首条 | [开发](tables/learning.csv)、[逐项](tables/slices.csv)、[回溯](tables/retro.csv)、[实际首次](tables/first-demo.csv) |
| 主面板 | [七个身份](tables/paired-seeds.csv)、[五点](tables/curves.csv)、[预算](tables/budgets.csv)、[四格](tables/retention.csv)、[五位历史](tables/patterns.csv) |
| 操作与错误 | [互斥分类](tables/outcomes.csv)、[重叠诊断](tables/errors.csv)、[路径](tables/routes.csv)、[变化](tables/switch-detail.csv)、[符号提交](tables/provenance.csv) |
| 逐行恢复 | [成绩索引](tables/score-index.csv)、[符号](answers-symbol.json)、[DH](answers-DH.json)、[DV](answers-DV.json)、[外置清单](EXTERNAL.json.gz) |
| 训练与范围 | [训练](tables/training.csv)、[模板](tables/template-votes.csv)、[首条位置](tables/first.csv)、[原更新](tables/old-training.csv)、[世界查重](tables/exclusion.csv) |

## 原机完整核查

在 `Slay the Spire 2 AI` 工作区根执行，保留仓库和外置目录的相对位置。使用原有 venv。`--inputs` 重验父输入与冻结配置，未来 BV9 或策略如经正式授权变更，此项会提示历史指纹与现状不符。`--data` 逐文件核验本轮外置目录。`--recount` 重验主、次比较的分层抽样整数、区间、逐身份和逐结构删减，以及完整预算与历史计数。

```powershell
$py = (Resolve-Path ./rep3e-build/venv/Scripts/python.exe).Path
Set-Location -LiteralPath ./sts2-rep/docs/grm-bind-1
& $py -B -X utf8 offline.py --inputs --data --recount
& $py -B -X utf8 -c "import crossfit,check_data; crossfit.confirm(False); check_data.verify(False)"
```

最后一条耗时更长，按原训练库只读核查归纳状态与原始世界真值。不会产生新的考试或进入旧 L6。脚本中断言承担校验，必须启用。运行目录必须与脚本一致。除 `offline.py` 的标准库核算外，完整复核按当前 Windows 工程路径和依赖设计。[版本与基点](base.json)

### 定位一个题次

外置目录为工作区下 `sts2-assets/experiment-logs/grm-bind-1/run01`。种子顺序为 51023、61027、71039、81041、91043、101051、111053。命名规则 `面板_级别_更新步或示范数_预算_clean或twin`。本轮综合索引含初次示范所需的联合开发矩形，额外列仅为传输，发布分数以 [points](tables/points.csv) 和 [first-demo](tables/first-demo.csv) 为准。

- `vault/<panel>.gz` 存 [q,w,y]，`prompts` 只含 q，`call` 存 [q,w]，行序一致。prior32 取 prior 首 128 行。twin 在 call 中把世界按行号异或 1 交换，评分目标不换。第 i 个主祖先的四侧行为 4i 到 4i+3。干预槽仅在 `vault/slots.gz`。
- `learn` 与 `lessonX` 存原始示范。`fit/<seed>.gz` 中 index 由 `课程-剂量` 定位到 prefix 与各方法状态，models 按摘要去重。`extra` 只存传输补格。`draws.gz` 为原网络实际抽样来源。`prep` 含先导与抽样键，钥匙摘要见 [plan](plan.json)。
- `submit/<请求>.gz` 以签名为序保留完整符号提交、路径、签名见过、程序见过、词、模板、回退和例外。`answers-symbol.json` 的 receipts 下 map 给出每方法每种子的整表键。`pred/symbol/<请求>/<键>.npz` 是逐题执行。DH、DV 为 `pred/<方法>/<请求>.npz`，首维为种子。字段依次可读 answer、status、cost、used、ops。used 每列高位先放第一个实体。ops 的 −1 为停止后的补位。
- cost 九列为付费、计算次数、元素量、思考、步数、返回路径、原始超支、不同读数、冷缺失。status 见父 machine.py。`judge/<分支>/<请求>.npz` 每臂一张布尔阵列。`.ok` 绑定数据和输入。只比较已落盘的哈希和标志，压缩格式差异不代表数值差异。

示例在上述仓库目录按零起算索引查 0 号祖先的 B0 末点。

```python
from judge import routing, bundle, earned
spec = ("primary", 5, 16384, 64, "clean")
for arm, correct, records in bundle("symbol", spec, routing("symbol"), True):
    if arm == "B0":
        print(earned("primary")[:4])
        print(records[0]["ops"][:4], records[0]["status"][:4], correct[0, :4])
```

## 中断与封存

仅在未封存的原生产目录才允许通过 job 入口写数据。流程依次为 local、pilot_bind、register、corpus、issue、learn、crossfit、freeze。最初 propose 发现矩形问题，按 alignment 和 dispatch 继续。实验时已在 DH 及 symbol 的前两份输出后主动停靠，从同一输入恢复。恢复命令为 `runner.py DH` 和 `runner.py symbol`，DV 同理。每份输出检查输入、权重或操作表、预算和文件摘要。存在数据但无 .ok 时必须重新计算并一致，无法对齐的文件不能当成功。

冷验时 dispatch.py cold 重建全部提交，runner.py 的 cold 模式倒序读取全体，随后 judge.py 独立计分。check_data、verify_packets、history 复算，再由 metrics、audit_stats、details、trace_twin、interpret、report_tables 形成报告。保留 trace_check 作为故障记录。发布后仅运行只读复核，不得对本封存重新发题或重写进度。当前已完成，无任务排队。若介质损坏，按轻量包旁的整包 SHA-256 先恢复轻量文件到新目录，再由外置清单逐文件查证。轻量包不含重资产或原网络权重。
