# COMBAT-TREE-3 本机复现

研究基点为 78319a751542b967efbc4e3d2c65e50a5de553e3，工作区为 Windows 的 sts2-rep。详见[研究报告](../../docs/combat-tree-3/REPORT.md)、[实现和复核](../../docs/combat-tree-3/AUDIT.md)、[案例](../../docs/combat-tree-3/CASES.md)。原始运行目录为仓库相邻的 `sts2-assets/experiment-logs/combat-tree-3/run01`，保留原始任务包的 kit、构建、锁单及全部证据。`COMBAT-TREE-3-results.zip` 位于仓库上一级，内含相同的研究代码、文档和筛选后的证据。未打包历史权重、原生程序或规则源码。

## 本机只读入口

从仓库根运行。普通 Python 使用已有 NumPy 和 orjson，旧 C 单独使用项目 PyTorch 虚拟环境。都要启用断言。保留默认 TREE3_RUN 读取已封存 run01。

```powershell
$u = 'experiments/combat-tree-3'
$n = 'docs/combat-tree-3'
$a = '../sts2-assets/experiment-logs'
$kit = "$a/combat-tree-3/run01/kit/COMBAT-TREE-3"
$py = '../rep3e-build/venv/Scripts/python.exe'
$z = 'C:/Users/31830/Downloads/COMBAT-TREE-3.zip'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
python -B "$u/prepare3.py" "$z"
& $py -B -X utf8 "$kit/test3.py" .
& $py -B -X utf8 "$kit/pilot3.py" --repo .
& $py -B -X utf8 "$kit/bridge3.py" --repo . --smoke "$a/combat-nnue-1/run01/data"
python -B "$u/treecheck3.py"
& $py -B -X utf8 "$u/treecheck3.py" --live
python -B "$kit/paired3.py" "$n/PLAN.csv" "$n/PRIMARY.csv"
python -B "$u/seal3.py" verify
```

`prepare3.py` 不带创建参数时只核对原包、任务工具和资产摘要，原 zip 不在时可直接从 test3 开始。`treecheck3.py` 默认只读取公开树和参考回传器。`--live` 先丢弃树里所有旧 C 报价，逐叶替换为原生公开盘面，再冷载官方 J-B 逐项推理。原服务也可独立按行读取 JSON。

```powershell
& $py -B -X utf8 "$kit/bridge3.py" --repo . --serve
```

每行含 id 和 rows，或 id、mode 与 tree。接口在 kit/ADAPTER.md，所需的 4 个模型路径和 SHA-256 在 kit/bridge3.py 的 PINS。外部工具校验原始文件，之后才读入指定检查点。单步适配与搜索分别在 host3.C、planner3.Planner。整战入口为 games3.fight。所有搜索服务都在独立进程中，以免导入另一个项目的同名模块。

## 研究执行顺序

以下命令用于在同一基点和完整相邻资产库中重建，须另设不存在的外置槽。保留原 kit、NNUE-1、NNUE-2、NNUE-5、TREE-2、SOLVE-8、KERNEL-2、OPTIMAL-5、POR-2 的本机路径和离线工具链。`job3.py` 限制子进程总内存，监控磁盘和关闭标志。新槽文档表格单独写在该槽 tables。名称仅为示例。不要对封存槽运行写入命令。

```powershell
$env:TREE3_RUN = 'reproduce01'
python -B "$u/prepare3.py" "$z" --create
python "$u/job3.py" roster3 pilots
python "$u/job3.py" native3 n1
python "$u/job3.py" menu3 m1
python "$u/job3.py" host3 n1
python "$u/job3.py" planner3 n1 pilot1
python "$u/job3.py" anchor3 p1
python "$u/job3.py" condition3 cp1
python "$u/job3.py" games3 inspect1 '2,4,1,5,9,7,14,11,22,0' EMBAUr 176
python "$u/job3.py" games3 inspect2 '7,9,15,18,19,23,0,12,21,16' B 1400
python "$u/job3.py" fit3 fit2 '96,192,352' 0 24
python "$u/job3.py" fit3 read fit2
```

原先导选择 96。`surface3` 和 `run3 lock` 保留当时校时准入断言。新硬件若测出的最接近档变化，不能把新先导冒充原锁单。可直接用已封存材料复核。复跑时不需制造原 fit1 故障。以下命令按首次冻结的工程顺序列出。三路 worker 使用互斥入口集合，本轮在三个受控作业中并发运行，顺序复现也能还原动作，时钟会变化。

```powershell
python "$u/job3.py" surface3 devbook1
python "$u/job3.py" run3 lock
python "$u/job3.py" level3 depth1
python "$u/job3.py" run3 worker 0 3
python "$u/job3.py" run3 worker 1 3
python "$u/job3.py" run3 worker 2 3
python "$u/job3.py" repair3
python "$u/job3.py" resolve3 correct
python "$u/job3.py" depth3 depth depth1 '6,4' 9500
python "$u/job3.py" depth3 depthwide depth1 '6,4' 50000
python "$u/job3.py" examples3 transfer 45 3 case1 1
python "$u/job3.py" examples3 review 19 0 case1 0
python "$u/job3.py" audit3 'transfer,review,weak' replay1
python "$u/job3.py" tables3
& $py "$u/job3.py" review3 price1
python "$u/job3.py" repeat3
python "$u/job3.py" checks3
python "$u/job3.py" diagnose3
python "$u/job3.py" reference3
& $py "$u/job3.py" treecheck3 --live
```

锁单保留原 H 分发表与 P 入口校验。复现该冻结流程时 worker 会留下 H 与部分 P 异常，务必读 `repair3` 和 `resolve3 correct` 的独立补充记录。前者全组按 B、上限 1,400 执行，后者核实 BloodVial 入口前后生命。新研究单独调用 H 时可直接使用 `fight(svc, r, key, 'B', 1400)`。旧原件均保留。`repeat3` 的串行计时须在其他工作负载结束后运行。脚本中的完成数量和案例断言针对该批世界，非一般化性能阈值。

## 原件与本地封存

原槽从 `start.json`、`retro.json`、`lock.json` 到 `closed.json` 依次记录基点、旧材料回归、预登记与收据。复核脚本各自独立读取结果，`seal3.py create` 仅供本轮首次成包，要求原基点、原锁单、目标文件不存在。`verify` 复读各文件、封存清单、报告和压缩包。`index` 是提交前的额外字节核验。以上操作不需要 Git 推送。
