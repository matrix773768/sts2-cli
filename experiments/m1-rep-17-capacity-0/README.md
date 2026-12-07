# CAPACITY-0 复现与证据

工作目录为 `sts2-rep`，同级保留 `sts2-assets` 和已有 CUDA 环境 `rep3e-build/venv`。历史权重、TEMP-2B 缓存、FAST-1 O96、SEARCH-0 条件引擎及独立重放器均由原资产索引核对。首轮时钟和阈值见 [预算](first/budget.json) 与 [门槛](first/acceptance-contract.json)。结果口径见 [合同](../../docs/m1-rep-17-capacity-0-contract.md) 和 [研究报告](../../docs/m1-rep-17-capacity-0-results.md)。

用新的 `CAPACITY_RUN` 复现。向新运行目录复制 `acceptance-contract.json`，创建自己的带时区 `budget.json`。下列命令串行运行，以便区分 CPU/GPU 和原生整机性能。历史 PyTorch CPU 环境提供 orjson。CUDA 环境从同一 Python 3.10 的 site-packages 追加缺失的兼容依赖。

```powershell
$env:CAPACITY_RUN = 'recheck-01'
$env:TEMP2B_COMPAT_SITE = (python -c "import site; print(site.getsitepackages()[-1])")
$rep17Cuda = '../rep3e-build/venv/Scripts/python.exe'
$rep17Launch = 'engine/CapacityPilot/launch.py'
& $rep17Cuda -X utf8 $rep17Launch fixed
& $rep17Cuda -X utf8 $rep17Launch train
python -X utf8 $rep17Launch cpu
python -X utf8 $rep17Launch native
python -X utf8 $rep17Launch conditional
& $rep17Cuda -X utf8 $rep17Launch bf16
& $rep17Cuda -X utf8 $rep17Launch batch
python -X utf8 $rep17Launch development
& $rep17Cuda -X utf8 $rep17Launch replay
python -X utf8 engine/CapacityPilot/qualify.py
python -X utf8 engine/CapacityPilot/plot.py
python -X utf8 engine/CapacityPilot/archive.py
python -X utf8 engine/CapacityPilot/archive.py --verify
```

每个工作阶段在 FAST-1 Windows Job 中启动。Job 处理子进程回收、硬停止和整机资源采样。先导训练遇到训练停止线保留已经完成的结果和模型导出。运行编号封存后再次实验使用新的目录。完整模型、真实批次行号、固定菜单评分、逐场原生重放、条件标签及运行日志由 [资产总账](first/archive.json) 定位，位于同级 `sts2-assets/experiment-logs/rep17-capacity-0`。部署点只包含 FP32 权重和身份，恢复点单独包含优化器、采样器、随机状态。短程诊断产物按 CAPACITY-0 用途归档。

首轮 BF16 的恢复检查以失败收尾，训练及诊断评分仍写入账本。其后的 FP32 恢复验证和归档步骤各自运行。
