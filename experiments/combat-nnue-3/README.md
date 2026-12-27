# COMBAT-NNUE-3

Windows 本机离线研究，铁甲 A10 第一幕。只用现有受准入的公开状态。正式入口、训练库、自然跑局均未变更。

[主报告](../../docs/combat-nnue-3/REPORT.md) · [预案](../../docs/combat-nnue-3/DESIGN.md) · [机制及核验](../../docs/combat-nnue-3/METHOD.md) · [模型](../../docs/combat-nnue-3/WEIGHTS.csv) · [封存](../../docs/combat-nnue-3/RECEIPT.json)

## 读取结果与单网接口

以下命令在 sts2-rep 仓库根执行。轻表复算仅需标准库 Python 3.10 或以上，调用随包原版 paired_nnue3.py。深验需要相邻资产库、仓库依赖和 NumPy，核对整个清单。关闭后不能在原槽重跑实验。

```powershell
$p = 'experiments/combat-nnue-3'
python -B -X utf8 "$p/light3.py"
python -B -X utf8 "$p/seal3.py" verify
python -B -X utf8 "$p/infer3.py" test
```

[推理程序](infer3.py) 默认加载预指定 G3a，可传 G1、G2a 等单一名字。每行输入 JSON，仅接受 code、state 和可选 current。前两项固定为 Game8 的开局公开规则表、无限生命初态。current 是同一场的当前公开状态。返回从零开始的 index、实际动作数组 path 和逐候选付款、余价与总价。单项和强制片段不报价。驱动应执行到揭晓边界，然后以新公开状态再次请求。验证入口只接受已通过 final_admit8 和本轮组合隔离的可信数据，接口中的形状校验不能代替准入。研究计时采用常驻主机，首段使用 act、后续使用 again，共用开局上下文。

默认资产目录为 `../sts2-assets/experiment-logs/combat-nnue-3/run01`。每份 `<模型名>/PC.bin` 是独立 51,905 字节 NN2PC 权重，内置标准化。所有新网共用 v1/full.exe。部署学生不需要父网、教师模拟、外部随机流或其他模型。G1 留在 combat-nnue-2/run01/enhancedNet。程序只读原封存。离线模型导出的中间格式 C.bin 不可替代 PC.bin。正式 C 的有符号净战损口径不兼容。

| 资产相对位置 | 用途 |
|---|---|
| kit、history.txt、sentinel.gz、pilot、scout | 原任务、旧表、哨兵、先导和独立加票 |
| pool.gz、design.json、lock.json | 原始供体筛查、预锁名单和模型摘要 |
| v1、reader | 本次生成源码、编译日志和独立执行器 |
| full/bank、full/F2、full/G2、full/F3、full/G3a 至 c | 固定特征、合法动作及每项实付票，未完票保留为 −1 |
| full/paired*.json、各模型目录 | 共同遮罩、数据顺序、归一化与批次摘要、训练记录及冷载参数 |
| L、R、H、native、warm | 各臂逐场实走、时钟和 FULL 凭据 |
| gaps2、gaps3、regression | 选择差异、每次状态的两批报价和旧例 |
| cold、jobs、closed.json | 独立复算、受管作业、依赖与全文件清单 |

## 另槽重建

沿用现有仓库及相邻资产路径，主基点 5727653160f27dbfcd963da50af149a5a65823db。使用本机 Python、NumPy、orjson 和 PyTorch，训练用 rep3e-build 虚拟环境。Rust 来自本机已有的 stable GNU 工具链。保持断言、受管作业和磁盘保护。使用未占用的 NN3_RUN，先复制原任务包的五个文件到新槽 kit，预案到新槽 tables。原始 NNUE-2 公开恢复与分割数据是必要输入。每行返回成功再执行下一行。随机设计和权重提名固定，实际时钟、浮点细节和时间戳可能不同。

```powershell
$p = 'experiments/combat-nnue-3'
$g = '../rep3e-build/venv/Scripts/python.exe'
$env:NN3_RUN = 'reproduction01'
python -B -X utf8 "$p/job.py" sources3
python -B -X utf8 "$p/job.py" compile3 v1
python -B -X utf8 "$p/job.py" pilot3
python -B -X utf8 "$p/job.py" data3 scout bank F2 G2
& $g -B -X utf8 "$p/job.py" learn3 scout 2 s
python -B -X utf8 "$p/job.py" lock3
python -B -X utf8 "$p/job.py" data3 full bank F2 G2 F3
python -B -X utf8 "$p/job.py" cold3 reader
python -B -X utf8 "$p/job.py" physical3 warm
python -B -X utf8 "$p/job.py" physical3 review warm
& $g -B -X utf8 "$p/job.py" learn3 full 2 abc
python -B -X utf8 "$p/job.py" data3 full G3a G3b G3c
python -B -X utf8 "$p/job.py" pilot_extend
& $g -B -X utf8 "$p/job.py" learn3 full 3 abc
python -B -X utf8 "$p/job.py" audit3 bank F2 G2 F3 G3a G3b G3c admit weights
python -B -X utf8 "$p/job.py" labels_audit study masks
python -B -X utf8 "$p/job.py" verify_inputs prefix parity
python -B -X utf8 "$p/job.py" series3 lock speed L R H
python -B -X utf8 "$p/job.py" physical3 native
python -B -X utf8 "$p/job.py" stats3 math physical
python -B -X utf8 "$p/job.py" disagree3 2 3
python -B -X utf8 "$p/job.py" review_series L R H
python -B -X utf8 "$p/job.py" physical3 review native
python -B -X utf8 "$p/job.py" regress3
python -B -X utf8 "$p/job.py" explain3 pilot gaps context
python -B -X utf8 "$p/job.py" evidence3 meta actions
python -B -X utf8 "$p/job.py" account3 build
python -B -X utf8 "$p/job.py" limits3
python -B -X utf8 "$p/job.py" cases3
python -B -X utf8 "$p/job.py" dashboard3
python -B -X utf8 "$p/light3.py" "../sts2-assets/experiment-logs/combat-nnue-3/$env:NN3_RUN/tables"
```

主槽封存与叙述限定 run01。复跑时把本研究代码目录放入以基点 57276531 为 HEAD 的隔离副本中，保留相同的外置依赖相对路径。锁定程序会核实精确基点。
