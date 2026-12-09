# REP-22-ACT2-1

第二幕精英及 Boss 的同身份 C 评价适应研究。基点 `c8b5a03f`，研究分支 `research/m1-rep-9d2a`。 [任务合同](../../docs/m1-rep-22-act2-1-contract.md) · [架构](../../docs/m1-rep-22-act2-1-architecture.md) · [结果](../../docs/m1-rep-22-act2-1-results.md)

## 复现入口

在仓库根目录运行。`act2_adapt_job.py` 的 `--` 之后传给各实验脚本。每个输出 ID 只创建一次，均放在相邻 `sts2-assets/experiment-logs/rep22-act2-1/`。默认使用 CPU Python。`adapt` 通过安装了 CUDA PyTorch 的 Python 执行。

```powershell
python experiments/m1-rep-22-act2-1/act2_adapt_job.py repro-l1-v1 act2_c_inventory --minutes 25 -- --workers 6
& ../rep3e-build/venv/Scripts/python.exe experiments/m1-rep-22-act2-1/act2_adapt_job.py repro-adapt-v1 adapt --minutes 35 -- l1-v1
python experiments/m1-rep-22-act2-1/act2_adapt_job.py repro-pilot-v1 native_eval --minutes 12 -- pilot-natural --model adapt-v3 --source source-engineering-v1 --count 2
python experiments/m1-rep-22-act2-1/act2_adapt_job.py repro-roots-v1 root_eval --minutes 43 -- source-roots-v1 adapt-v3 --repair source-roots-repair-v1 --acceptance root-pilot-v2
python experiments/m1-rep-22-act2-1/act2_adapt_job.py repro-hive-v1 hive --minutes 20
```

`native_eval.py` 的来源收据先记下完整前缀、原生数据和证明。正式自然与两幕结果随波次写入压缩分片。`root_eval.py` 在第一个条件续战开始前保存原候选名单、新旧预测与两折键。

## 外置资产

`archive.json` 记录冻结身份、Windows Job 回收和外置指纹索引。`external-index.json` 保存可复验引用。使用 `python experiments/m1-rep-22-act2-1/archive.py --verify` 核验文件和本地研究文件。未通过的工程试跑附独立 Job 和日志，不进入正式面板。
