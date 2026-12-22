# GRM-REUSE-2 ｜ 给本地 Codex

请执行本包 GRM-REUSE-2.md。先阅读项目约定、任务书、GRM-REUSE-2-SCOPE.md 和仓库 031c6d8c 的 docs/grm-reuse-1。范围稿保留讨论经过，具体规格按正式任务书。无硬时限，先导实测后锁最高可行档，完成验收、复核、封存和本地轻量提交即停。正式策略冻结，BV9 停靠。不要推送、晋级、清理旧资产或启动下一轮。

在本包解压目录运行以下命令。需要 Python 3.10 或更高版本，只使用标准库。

```powershell
python -B -X utf8 kit/check.py
python -B -X utf8 kit/score.py --help
```

check.py 先验文件清单，再跑合成自测。kit 只做主面板计分和对账，模型、候选生成、盲测、先导及正式运行均由本地实施。主面板独立计分后再用下列命令交叉核对。路径按实际外置输出目录修改。

```powershell
python -B -X utf8 kit/score.py roster.csv scores-K32.csv --tier L+ --out paired-K32.json
```

把锁定的实际档位代入 --tier。roster.csv 是独立评分端持有的预冻结清单，禁止从预测结果倒推。文件格式和未决规则见任务书第 7 节。提交中保留原任务包摘要、讨论纪要、执行计划和差异说明。首次汇报请说明修改层、重绑定层各自表现，能否保住两端，以及净收益是否值得付出的计算成本。
