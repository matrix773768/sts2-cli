# TREE-10 本机复核与重建

在 sts2-rep 根目录用 PowerShell、系统 Python 3.10.11、orjson、numpy、既有 CPU 模型运行时及 rustc 1.100.1 GNU 离线缓存。始终启用断言。私有回执、物理前缀、权重、原生读者、构建和完整日志只存于同级 sts2-assets。轻量包用于读表和核对源码。无权重和输入时不能离线重打战斗。

## 对现有封存只读核对

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$T = 'experiments/combat-tree-10'
python -B -X utf8 "$T/seal10.py" verify
```

核对封存、轻量包、交付散列、审核清单和逐场汇总。附加 deep 参数可重算所有私有文件的 SHA-256。已封存的目录不再启动研究作业。

## 在后续授权的研究进程调用

将 experiments/combat-tree-10 置于专用 Python 进程的导入路径首位。使用 controller10.controller(work) 上下文管理器取得 play(entry)，work 为新研究作业在本地实验资产区的独立空白路径，entry 是经过原生恢复校验的受信任入口。应只传入公开开局和恢复所需的前缀。play 返回整战实际行动、结算、分支记录及原生复核证据。遇到 Unsupported 应保留现场和分母。接口不依赖历史已评分动作。参见 smoke10.py 的两个开发入口示例。

## 重建依赖

使用冻结基点上的独立本地副本，保留必要相对目录及受信任历史依赖。以下命令描述本轮生产链，仅用于已授权的重建。新建目录与本轮封存分开。新的世界要和本轮已登记身份互斥。复用当前物理入口只属于复测。提交的冻结指纹、分配指纹和读取修复回执是对原件的校验，重建作业须重新固定外部摘要，不得用被测对象自报的值替换原件。

```powershell
$T = 'experiments/combat-tree-10'
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B -X utf8 "$T/job10.py" local10
python -B -X utf8 "$T/job10.py" take10 fresh 576 3
python -B -X utf8 "$T/job10.py" build10 base
python -B -X utf8 "$T/job10.py" build10 e1
python -B -X utf8 "$T/job10.py" build10 confirm1
python -B -X utf8 "$T/job10.py" scout10 24
python -B -X utf8 "$T/job10.py" compat10 e1
python -B -X utf8 "$T/job10.py" host10 e1 pilot 24
python -B -X utf8 "$T/job10.py" reference10 192 3
python -B -X utf8 "$T/job10.py" edge10
python -B -X utf8 "$T/job10.py" dose10 e1 domain 0 192 3 2Boss 1Boss 2Elite 1Elite
python -B -X utf8 "$T/job10.py" dose10 confirm1 confirm 0 192 3 2Boss 1Boss 2Elite 1Elite
python -B -X utf8 "$T/job10.py" dose10 confirm1 confirm 0 24 2 1Weak 1Normal 2Weak 2Normal
python -B -X utf8 "$T/job10.py" dose10 confirm1 deep 0 192 3 2Boss 1Boss 2Elite 1Elite
python -B -X utf8 "$T/job10.py" panels10 freeze confirm1 confirm
python -B -X utf8 "$T/job10.py" panels10 allocate
python -B -X utf8 "$T/job10.py" resume10 5 3
python -B -X utf8 "$T/reviewjob10.py" audit10 both 4 full
python -B -X utf8 "$T/reviewjob10.py" parity10
python -B -X utf8 "$T/reviewjob10.py" tables10
python -B -X utf8 "$T/reviewjob10.py" cases10
python -B -X utf8 "$T/scope10.py"
python -B -X utf8 "$T/job10.py" smoke10
```

- e1 和 confirm1 都在冻结的 H2 采集器副本中插入选择逻辑。最终程序使用 look10.rs 的前半段，在 build10.py 的 looksource 中用 confirm10.inc 替换初选后的处理。每次编译的最终 Rust 源码、输入和二进制均保留。实际评测使用 confirm1。历史代码和训练库不写入。
- 初版 strong 允许尝试未验证房间，遇到三次精英状态校验失败，保留不完整开发数据供诊断。edge10 单独记录了三个复现输入对应的失败。重建主线无需重复失败作业。开发表由 development10.py 从各阶段原回执生成。
- 正式执行入口是 resume10，包含冻结后修复的入口包装。不能直接用未包装的 panels10 运行分臂。正式作业一次只发放所需的槽位。正常恢复先确认旧进程退出，再按原版本同槽续作。复核使用独立 Windows Job，正式作业执行时可用 follow 逐槽接收，full 在结果齐备后重新核对。
- Windows Job 限制每批提交内存并在退出时清理其进程。采集作业 4 GB，其他单批 6 GB。启动需大于 75 GB，守护检查大于 72 GB、可用内存至少 4 GB 且交流供电。研究目录的 hold 或 closed.json 会停止发放。保留中断回执与失败诊断。无需修改历史检查或历史文件。
