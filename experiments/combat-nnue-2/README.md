# COMBAT-NNUE-2

铁甲战士 A10 第一幕，离线研究。代码依赖本仓库冻结组件与相邻资产库，无网络依赖。见[主报告](../../docs/combat-nnue-2/REPORT.md)、[方法与异常记录](../../docs/combat-nnue-2/METHOD.md)、[预案](../../docs/combat-nnue-2/DESIGN.md)、[逐场页面](../../docs/combat-nnue-2/INDEX.html)。

## 只读入口

从仓库根用 Windows Python 3.10，断言开启。仅需 NumPy 即可重算公开轻表。深验还需要完整本机资产，读取数 GB，无需启动旧实验。

```powershell
$p = 'experiments/combat-nnue-2'
python -B -X utf8 "$p/light2.py"
python -B -X utf8 "$p/seal2.py" verify
python -B -X utf8 "$p/infer2.py" test
```

主模型相邻路径为 `../sts2-assets/experiment-logs/combat-nnue-2/run01/enhancedNet/PC.bin`，长度 51,905 字节，SHA-256 为 `26789c8c33c773bc6efec44121276874e3de6fe8dcb3dc970ca0428e8f5a22bc`。同目录有模型元数据、按步评估、遮罩、PyTorch 冷载参数。部署格式为 NN2PC，最后两位表示剩余累计实付和 C 架构。旧表征为 NN1PC。C.bin 是训练中间格式。不要把这些文件装入旧的有符号净战损头。

[推理接口](infer2.py)在无参数时读取每行一份 JSON，输入为经过相同准入的公开字段 `code`、`state` 和可选的 `current`。前两者为 Game8.code 与 Game8.init，current 需要与初态共享同一游戏表。输出 path、零基候选序号和原始菜单，包括已付、剩余报价、总价及待揭晓标记。强制或唯一提案不作多余报价。只接受 387 个整数构成的无限生命状态，调用方须先通过 SOLVE-8 最终准入及本轮组合排除；接口只做格式检查。不得对不可信原始输入、旧 C、生命依赖构筑或保护池调用。首次调用使用冻结 r2 程序和新模型冷载，按行重建当前战斗上下文。研究计时的原生接口则在每场第一次调用缓存开局上下文。历史记录的 dev.gz 中 hp 为敌人生命列表，不能用于推断玩家生命。

## 数据及证据

本机默认槽为 `../sts2-assets/experiment-logs/combat-nnue-2/run01`。Git 只含代码、文档、轻表、清单摘要。

| 相对位置 | 内容 |
|---|---|
| kit、replay.txt | 原始任务书、历史回放及检查结果 |
| schedule.json、plan.json、dev.gz | 先导后分档、锁定、DEV 身份与公开恢复 |
| sources、real/source.gz、verified-menus.gz | 原始分片哈希、世界分割、入口和独立菜单核对 |
| real/*.bin、real/*.jsonl | 每候选 475 个小端浮点数及成组票数和动作词 |
| real、enhanced、quarter | 同批旧输入、新输入及整簇子集 |
| simple、enhancedNet、small | 冷载权重与选择记录 |
| r2、reader、count、width | 执行程序，独立计价、菜单和截断复核程序 |
| M、L、R、noise、screen | 逐入口原始轨迹，首行预热另行处理 |
| nativeL、cold/nativeL | 原生 FULL 原始核验与冷载回放 |
| gaps、menu、internal | 两批独立票，首菜单及后续菜单 |
| jobs、closed.json | 本轮受管进程回执及全文件封存清单 |

## 另槽重建

保留主工作区当前分支和祖先源码，原槽只读。CPU 解释器需 NumPy、orjson、PyTorch；训练使用原有 `rep3e-build` GPU 环境。Rust 取本机已有的 stable GNU 离线工具链，启用溢出检查。设置未使用的 NN2_RUN 后，轻表写入那个新槽的 tables。重建前将当前槽的 kit 复制到新槽同名位置，另复制预案至新槽 tables/DESIGN.md。每条命令成功后再运行下一条。不得在已封存槽复跑实验。本次的 r0、r1、r2 生成源码都保存在对应槽，当前代码可按完成版的一致计数协议重建。先导的早期试读与已知失败无需重演。GPU、编译器和机器负载会影响计时及浮点细节。

```powershell
$p = 'experiments/combat-nnue-2'
$g = '../rep3e-build/venv/Scripts/python.exe'
$env:NN2_RUN = 'reproduction01'
python -B -X utf8 "$p/job.py" build r2
python -B -X utf8 "$p/job.py" origin scout 0 26
python -B -X utf8 "$p/job.py" panel2
python -B -X utf8 "$p/job.py" bridge2 r2
python -B -X utf8 "$p/job.py" data2 sample r2 12 3 5 2 scout
& $g -B -X utf8 "$p/job.py" learn sample S 500
python -B -X utf8 "$p/job.py" series2 pilot smoke r2
python -B -X utf8 "$p/job.py" native2 nativeS2
python -B -X utf8 "$p/job.py" prepare
foreach ($i in 0..5) {
    python -B -X utf8 "$p/job.py" origin "t$i" (26+81*$i) 81
    if ($LASTEXITCODE -ne 0) { throw 'origin' }
}
python -B -X utf8 "$p/job.py" data2 real r2 12 4 6 4 scout t0 t1 t2 t3 t4 t5
python -B -X utf8 "$p/job.py" data2 pack real enhanced 100 extra
& $g -B -X utf8 "$p/job.py" learn real simple 3000
& $g -B -X utf8 "$p/job.py" learn enhanced enhancedNet 3000
python -B -X utf8 "$p/job.py" plan2 nested
& $g -B -X utf8 "$p/job.py" learn quarter small 3000
python -B -X utf8 "$p/job.py" plan2 commit
python -B -X utf8 "$p/job.py" series2 M noise L R screen
python -B -X utf8 "$p/job.py" native2 nativeL
python -B -X utf8 "$p/job.py" review_math speed
python -B -X utf8 "$p/job.py" coldbuild
python -B -X utf8 "$p/job.py" review_math all
python -B -X utf8 "$p/job.py" review_data
python -B -X utf8 "$p/job.py" review_native nativeL
python -B -X utf8 "$p/job.py" catalog
python -B -X utf8 "$p/job.py" controls2
python -B -X utf8 "$p/job.py" width2
python -B -X utf8 "$p/job.py" reprice gaps
python -B -X utf8 "$p/job.py" reprice screen
python -B -X utf8 "$p/job.py" internal2
python -B -X utf8 "$p/job.py" stats2
python -B -X utf8 "$p/job.py" native_stats
python -B -X utf8 "$p/job.py" diagnose gaps
python -B -X utf8 "$p/job.py" diagnose menus
```

用已有 `light2.check(新槽的 tables 路径)` 重算重建结果。封存程序、逐场展示页的叙述与报告数值固定于本次 run01。不要把新计时或新开发成绩合回本轮。[实际完成回执](../../docs/combat-nnue-2/RECEIPT.json)列出封存摘要。
