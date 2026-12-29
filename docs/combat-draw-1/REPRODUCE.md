# 本地核验与重建

在 sts2-rep 根目录使用 Windows PowerShell。原环境为 Python 3.10.11、orjson、NumPy、rustc 1.100.1 x86_64-pc-windows-gnu。实验复用当前工作区相邻 sts2-assets 的只读研究资产、原编译器、外部库与两个旧模型接口。轻包不含游戏、历史模型、工具链、受控世界及原始票据。

## 已封存结果

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
python -B -X utf8 experiments/combat-draw-1/seal.py verify
git log -1 --format="%H" -- docs/combat-draw-1 experiments/combat-draw-1
```

verify 只读取收据、清单、原始证据和轻包，独占检查作业锁。封存后不要在同一目录重新生成数据。重件位于 ../sts2-assets/experiment-logs/combat-draw-1/run01，含 start.json、sample.json、freeze.json、各次构建的 pin.json、proof.json、readback.json、review.json、inventory.gz 及 closed.json。上级目录的 jobs 保存作业状态，COMBAT-DRAW-1-HANDOFF.zip 含轻文件和 SHA256SUMS。

## 从源输入重新生成的顺序

在独立复现实验副本中进行，使用冻结 HEAD 89c09cf9bb3216763722c09c0c80d0ce49fa4013 和同名研究分支，放入本轮实验源码，docs/combat-draw-1 只预置 .gitattributes。本轮资产输出地址应为空，其他只读依赖与原收据记录的本机绝对路径一致。下载目录需要原始 COMBAT-DRAW-1.zip。不要在已封存的主工作区运行以下生成命令。

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
function Invoke-DrawStage {
    python -B -X utf8 experiments/combat-draw-1/job.py @args
    if ($LASTEXITCODE -ne 0) { throw "DRAW stage failed $args" }
}
Invoke-DrawStage lab launch
Invoke-DrawStage lab toy
Invoke-DrawStage panel plan
Invoke-DrawStage panel pilot
Invoke-DrawStage compileD
Invoke-DrawStage survey
Invoke-DrawStage link first
Invoke-DrawStage probe test first
Invoke-DrawStage probe speed first 2
Invoke-DrawStage small
Invoke-DrawStage truth
Invoke-DrawStage second next
Invoke-DrawStage calibrate test next
Invoke-DrawStage calibrate curve next 2
Invoke-DrawStage match
Invoke-DrawStage prices build price
Invoke-DrawStage prices check price
Invoke-DrawStage lock
Invoke-DrawStage panel confirm
Invoke-DrawStage confirm
Invoke-DrawStage full test
Invoke-DrawStage full run
Invoke-DrawStage full cold
Invoke-DrawStage quotes run
Invoke-DrawStage quotes read
Invoke-DrawStage strong
Invoke-DrawStage witness build obs
Invoke-DrawStage witness replay obs
Invoke-DrawStage depth
Invoke-DrawStage readback
Invoke-DrawStage fuzzy
Invoke-DrawStage influence
Invoke-DrawStage aggregate
Invoke-DrawStage overlapcheck build overlap
Invoke-DrawStage overlapcheck run overlap
Invoke-DrawStage actual
```

本轮在此之后按本次产生的摘要执行以下收尾命令。review.py 内的冻结、独立读者及树证据摘要和 seal.py 内的两项摘要专属本次收据。重建时钟、路径、源文件集合或二进制会产生新摘要。复现实验应在其独立副本中以新收据记录这些标识，再执行同样的数值断言和封存，勿将新测量冒充原收据。提交前已核验全部输出。

```powershell
Invoke-DrawStage review
python -B -X utf8 experiments/combat-draw-1/seal.py seal
if ($LASTEXITCODE -ne 0) { throw "DRAW seal failed" }
python -B -X utf8 experiments/combat-draw-1/seal.py verify
```

## 资料索引与口径

- MICRO、SIZES、PACKED 为合成成本，TRUTH、TRUTH_FIRST、TRUTH_TIMES、SHORT、FUZZY 为精确公开规则。前者用纳秒，TRUTH 的 m1、m3、m5 为毫秒。
- PILOT_BASE、CONFIRM_BASE 记载原版入口和固定抽取点。中途根由原版执行轨迹恢复，各组在该共同根独立决策。真实整战从入口重新执行。
- SURVEY、SURVEY_TOTAL 记录先导。hp_req 和 shared_context 是在同一省略字段的投影已出现不同值后继续计数的请求数，含触发该条件的请求。不能当作安全共享率。FIRST、NEXT 为两版校准，NEXT_MATCH 的 fast 是等时精简直算。
- HELD_CLOCK、CLOCK、FRESH、FULL_SAME 分别为逐次时钟、摘要、进程冷启、固定树整战。ns 与 outer 分开，后者含前缀恢复。HELD_CLOCK 的 chosen、first 分别为候选索引和原生首动作索引。
- DEPTH、MASS、WITNESS 的概率为 0 至 1。new_open 固定旧选择，net_after_reselect 放开已有下游选择，root_switch 是更换根行动的净差。SUFFIX 因菜单变化不填这三项。SHARING 为试探请求，REPEATS 为完整输入的机会调查。
- PRICES、CHOICE、INFLUENCE、SUFFIX 记录续战与改价。CHOICE 的 first 是是否更换首动作，saved 正值为相对原版减损。各路径括号内为当次动态手牌位置。FULL 中 ns 是独立验证之前的整战外层时钟。
- CI 的 contrast 写新组减旧组。price 行特指旧组计价减新组计价，正值有利。paid_saved、potion_saved 同样正值表示节省。paid_joint 和 hp 使用新组数值减旧组数值。计时区间以纳秒计。
