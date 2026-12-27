# COMBAT-NNUE-4　轻量封存

[结果](../../docs/combat-nnue-4/REPORT.md) · [原预案](../../docs/combat-nnue-4/DESIGN.md) · [回执](../../docs/combat-nnue-4/RECEIPT.json)

依用户中途要求暂停，改为轻量收尾。保留原预案、全套标签、11 个完成模型及其复核。Samec 中途停止，无权重。series4、review4、physical4、stats4、light4、dashboard4 等完整迁移程序保留为未执行草稿。部分封存不包含跨供体整战结论。推理仅用于已准入的无限生命公开帧。

原槽验证在仓库根执行。需要保持相邻本地资产、原 SHA、Windows Rust 工具链和 Python 环境。

```powershell
$p = 'experiments/combat-nnue-4'
python -B -X utf8 "$p/close_partial.py" verify
python -B -X utf8 "$p/infer4.py" test
```

下列为重建顺序，须在原基点隔离副本、全新 NN4_RUN 外置槽进行。按 CPU 预算重新抽取的菜单数会随机器负载不同。精确复核使用封存中各批 spec.gz 的菜单清单和随机流。原训练器默认三链，精确复刻部分成果时 Same 仅运行 a、b。原预案的完整训练、验收、封存入口未用于本次交付。

```powershell
$env:NN4_RUN='rebuild01'
$p='experiments/combat-nnue-4'
python -B -X utf8 "$p/job.py" sources4
python -B -X utf8 "$p/job.py" compile4 v1
python -B -X utf8 "$p/job.py" bank4
python -B -X utf8 "$p/job.py" collect4 base A B C D E F J K L
python -B -X utf8 "$p/job.py" reference4 audit pilot4 pilot8 pilot16 pilot32 pilot64 prices x0 x1 ref1 ref2
python -B -X utf8 "$p/job.py" quality4
python -B -X utf8 "$p/job.py" allocate4 scout B8 B4 Focus Rand Only B16 B32 B64
python -B -X utf8 "$p/job.py" design4
python -B -X utf8 "$p/job.py" reader4
python -B -X utf8 "$p/job.py" check4 pilot ref aux B4 B8 Focus Rand Only B16 B32 B64
python -B -X utf8 "$p/job.py" admit4
python -B -X utf8 "$p/job.py" teacher4
python -B -X utf8 "$p/job.py" validation4 prices
& ../rep3e-build/venv/Scripts/python.exe -B -X utf8 "$p/job.py" learn4 B4 B8 Focus Same
python -B -X utf8 "$p/job.py" partial4
python -B -X utf8 "$p/job.py" handoff4
```
