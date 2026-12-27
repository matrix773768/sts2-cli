# COMBAT-NNUE-1 复现

基点 `90cd075109bdf46c58313796c7d49db38fbcd02e`，目录属于离线研究。参见[报告](../../docs/combat-nnue-1/REPORT.md)、[预案](../../docs/combat-nnue-1/DESIGN.md)、[结构与证据](../../docs/combat-nnue-1/METHOD.md)。

## 本机复核

在仓库根使用工程原 Windows Python 3.10，保持断言开启。CPU 环境带 NumPy、orjson、PyTorch 2.12，GPU 环境用已有 rep3e-build venv，2.12.0+cu130。Rust 使用 infra3a-tools 的离线 stable GNU 与同工具链链接器。无新依赖。Git 外默认目录为相邻资产库 `sts2-assets/experiment-logs/combat-nnue-1/run01`。索引保留来源路径和指纹，无原始面板内容进入 Git。

```powershell
$p = 'experiments/combat-nnue-1'
python -B -X utf8 "$p/seal.py" verify
python -B -X utf8 "$p/light.py"
```

该命令只读重算封存清单。合成数据、早停点、权重、二进制、根级收费与访问日志均由本机清单定位。分支冻结在原配置，不加载任何新模型。

## 另槽重建

原槽已关。若重做，需要保留原版代码与相同相邻目录，设置新的 NNUE_RUN 目录名，并将轻量输出另存以免与正式读数冲突。脚本逐个执行，检查退出码。GPU 的浮点、优化器、平台计时和编译器不承诺跨机逐位一致。原生产实验只读，不要在本槽重启任何旧任务。

```powershell
$p = 'experiments/combat-nnue-1'
$g = '../rep3e-build/venv/Scripts/python.exe'
$env:NNUE_RUN = 'recheck01'
python -B "$p/menus.py" data
python -B "$p/prepare.py" data
python -B "$p/parents.py" data
& $g -B "$p/fit.py" data study 2400 ABC
python -B "$p/build1.py" build3 full
python -B "$p/simulate.py" combat2 build3 3600 6
& $g -B "$p/fit.py" combat2 study 3000 ABC
python -B "$p/build1.py" build4 full lazy eager snapshot
python -B "$p/study.py" verify1 lock build4
python -B "$p/study.py" verify1 pilot pilot
python -B "$p/study.py" verify1 compare panel
python -B "$p/study.py" verify1 bench timing 4
python -B "$p/boardcheck.py" verify1 boards2
python -B "$p/boardcheck.py" verify1 boards64
python -B "$p/analyze.py" verify1 results
python -B "$p/analyze.py" verify1 double
python -B "$p/analyze.py" verify1 timings
python -B "$p/audit.py" verify1 clock
python -B "$p/audit.py" verify1 run
python -B "$p/holdout.py"
python -B "$p/shift.py" verify1 constant1
python -B "$p/controls.py" verify1 measure
python -B "$p/cost.py" verify1
python -B "$p/reader.py"
python -B "$p/build1.py" review full lazy eager snapshot
python -B "$p/rebuild.py" review
```

`env1.py` 为新槽自动另存表。复现版 build3 直接使用最终适配器，原 run01 中的 build3 与 build4 之间增加了模型目标校验、复核输出与资源提案。两版合成程序的输入、规则、随机流与训练记录格式一致。新槽必须使用本次生成的同一套模型和二进制。默认不进行清理、接管、正式验收、推送操作。

## 阅读顺序

- `menus.py`、`prepare.py`、`parents.py` 投影真实 C，冻结教师。原料是 LOOP 的训练生产菜单。
- `model1.py` 和 `fit.py` 对两个目标各自训练 A/B/C，冻结开发集选择。旧 C 与实付模型使用不同文件标记。
- `src/value.rs` 是 CPU 读出与公开实体编码。`src/boards.rs` 测量有符号分支。`public_memory.py` 复核精确原始字段。
- `build1.py` 在独立槽生成 Rust 源，按唯一锚点提取已有搜索逻辑。替换点数量不符会退出。`src/memory.rs` 负责完整、延迟、实时和快照模式。`src/sim.rs` 提供独立数学课程。
- `study.py` 对同根动作进行旧网回放、多模式对照和无提前终止反事实。`controls.py` 比较两批新后缀。`shift.py` 单列未训练维度的事后诊断。
- `audit.py` 从原始公开板重新造表，重算双精度生命差、逐条配对结果、实付网络和计时一致性。失败和修订见方法说明。
- `light.py` 仅需 Python 标准库和 Git 内轻量表。`rebuild.py` 在另一输出目录冷建，复查 C 数值、四种程序的逐次报价和内部决策。
