# 复算与恢复

## 只读入口

仓库 `docs/grm-4` 保留轻量代码、原始交接包内容、指标表和校验清单。`start.json` 包含本机绝对路径，仅收在本机封存内。仓库副本可以独立执行以下两项检查。按字节校验的目录已局部关闭换行转换。

```powershell
python -B -X utf8 verify.py
python -B -X utf8 offline.py
```

逐根复盘使用工作区根下 `GRM-4`，与 `sts2-rep`、`sts2-assets` 和旧版 GRM 目录同级。外置目录 `sts2-assets/experiment-logs/grm-4/main` 约 51 MB。保留 `GRM-4-light.zip` 和相邻的 `.sha256`。核验 zip 后可在同一工作区布局的空目录恢复本地轻包，外置文件需另外保留。缺原生库时不能重新生成真值，缺逐根外置记录时只能核对轻量账本。不要把恢复目录覆盖到现有实验上。

在本机 `GRM-4` 下使用以下已验证入口。Python 3.10.11，NumPy 2.2.6，orjson 3.11.9。训练使用项目 PyTorch CUDA 环境，冻结回放走 CPU。`offline.py` 只依赖标准库。`cross.py` 从逐根预测、第二次独立重建的逐根布尔结果与旧 E 文件重新复算，不启动训练。

```powershell
$py = (Resolve-Path ../rep3e-build/venv/Scripts/python.exe).Path
python -B -X utf8 offline.py --external ../sts2-assets/experiment-logs/grm-4/main --zip
python -B -X utf8 cross.py --check
& $py -B -X utf8 replay.py 39 17 0
& $py -B -X utf8 replay.py 103 37 0
```

复盘参数为组号、组内根号和种子下标。输出两个开关状态的公开实体、全部窗口、每个候选输出、父事件、余额与结束记录。程序核对冻结权重及对应预测和真值。组 0–31 为主域，32–35 并行，36–39 原生二级，40–103 合成。完整命名见 [labels.csv](tables/labels.csv)。每个 `formal/NNN` 目录的 `inputs.gz` 是公开输入，`raw.gz` 是原生指令和原始记录，`truth.gz` 是验证账本，`pred.gz`、`route.gz` 是以种子索引去重的路径。`train/cache.npz` 含静态表示和所有键的冻结概率，`train/pool.npz` 含匿名样本。`metrics.npz` 与 `verified.npz` 使用组、根、种子的顺序。

## 从头运行与断点

下列命令记录研究生产顺序，仅适用于独立的空白复刻工作区。`job` 在已有 SEAL 时拒绝生产。需要 Windows、交流供电、本机 CUDA 环境、旧包与旧原生库的原目录布局、原基点和相同的 BV9 停靠状态。`base4.py` 以原基点核对资产。编译沿用 GRM-2 两份 rustc 参数与同源库路径。`eligibility.json` 为工程单卡探针存档，保留原副本。复刻时带入代码、交接包原文和 starter，不带入已生成的锁、检查点、表格、运行记录及封存标记。`start` 中的原始时间戳仅供本次资源记录，复刻时以新启动时间计时。不要在历史资产目录执行生产命令。

```powershell
python -B -X utf8 base4.py
python -B -X utf8 bridge4.py
& $py -B -X utf8 learn.py pilot
& $py -B -X utf8 learn.py pilot 512
& $py -B -X utf8 pilot.py
python -B -X utf8 lock.py
& $py -B -X utf8 learn.py train
python -B -X utf8 produce.py
& $py -B -X utf8 learn.py train 11776
& $py -B -X utf8 predict.py
& $py -B -X utf8 legacy.py
& $py -B -X utf8 history.py
& $py -B -X utf8 review.py
python -B -X utf8 stats.py
& $py -B -X utf8 swap.py
python -B -X utf8 exposure.py
python -B -X utf8 cross.py
& $py -B -X utf8 replay.py docs
```

实际生产中，真值生成与训练可并行，预测程序不读取真值。原始代码版本见计划中的 inputs，复刻时间和性能字段不要求相等。正式检查点为 3072、6144、9216、11776、12288 步。`learn.py train 11776` 为已完成训练的断点复演检查，会加载优化器、课程阶段和上次开发读数，以确定性批序复演最后 512 步，然后与末步所有张量和阶段比较。`train-resume.json` 和 `pilot-resume.json` 记录本机结果。需要推演时直接用 `Frozen()` 冷载末步并调用 `prepare` 编译公开实体键，新增干扰语法也需先编译。`legacy.py` 在独立进程只读加载父模块。`review.py` 使用另一构建、反向批次、不同的原生解析及合成公式逐项比较。`close.py` 只用于本次一次性封存，依赖本轮原始计划哈希与报告。

## 数据边界

原始任务书校验见 SHA256SUMS，原生构建哈希见 engines.json，权重哈希见 train-freeze.json，旧资产见 parent.json。外置 MANIFEST 条目按相对路径、长度和 SHA-256 定位。重新编译并不承诺不同路径的二进制哈希相同。若发生不一致，保留原封存并单独核对版本、原生输出、输入签名与权重。当前版本没有自动部署、推送或恢复 BV9 的入口。
