# REP-21-PERF-0 基准入口

从 `sts2-rep` 仓库根目录执行。原生面板用安装 `orjson` 的项目 Python。模型面板用已有 CUDA 虚拟环境。每条命令取一个新的运行名，输出位于相邻 `sts2-assets/experiment-logs/rep21-perf-0/<运行名>/`。`--absolute-deadline` 接收带时区的 ISO 8601 截止时间，可在顺序执行多条面板命令时共用。

```powershell
$entry = 'experiments/m1-rep-21-perf-0/bench.py'
$cuda = '../rep3e-build/venv/Scripts/python.exe'
python $entry replay-battle battle --workers 6
python $entry replay-profile battle --workers 6 --profile
python $entry replay-stress stress --workers 2 --profile
python $entry replay-run run --workers 8 --profile
python $entry replay-build build --workers 6
python $entry replay-proof audit
& $cuda $entry replay-relabel relabel
& $cuda $entry replay-cpu relabel --device cpu
& $cuda $entry replay-menus menus
& $cuda $entry replay-learn learn
```

并发扫描对每个工作器配置用相同的 `build --limit 96`，`--limit` 选择名单前缀。`run --official-only` 单独测量 Official。`--profile` 启用额外 Python B/C 报价子阶段计时，Release 宿主的内建计时、输入及证明均沿用。`freeze` 在新目录生成候选名单，正式复用仓库中的 `panels.json`。`audit` 额外执行与旧证明器逐值匹配的独立 A/B 样本。

```powershell
python experiments/m1-rep-21-perf-0/summarize.py
```

`summarize.py --output <新文件> --index <新文件>` 生成可再分析的摘要与原始外置文件指纹。结果目录中的 `jobs/*.json` 包含有效命令参数、截止时间、进程 CPU 和采样资源数据。个别失败先导的日志保留原样。分项计时、指纹和通过数以对应的原始收据为准。

[名单](panels.json) · [汇总收据](summary.json) · [外置索引](external-index.json) · [资源回收](archive.json) · [合同](../../docs/m1-rep-21-perf-0-contract.md) · [结果](../../docs/m1-rep-21-perf-0-results.md) · [路线图](../../docs/m1-rep-21-performance-roadmap.md)
