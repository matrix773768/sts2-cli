# BASELINE-AUDIT-0

[研究合同](../../docs/baseline-audit-0-contract.md) · [结果](../../docs/baseline-audit-0-results.md)

外置证据在 `sts2-assets/experiment-logs/baseline-audit-0/`，原面板和权重从冻结位置只读复用。每个工作器组用独立 Windows Job，保留真实 CPU、退出和清空收据。复跑时使用新运行名和未来截止时间。

```powershell
$audit = 'experiments/baseline-audit-0/audit_entry.py'
python $audit identity-v2 audit_identity --deadline $deadline
python $audit wire-v2 audit_build --deadline $deadline
python $audit forward-v2 audit_play --deadline $deadline -- cross outer4 --wire wire-v2 --workers 10
python $audit reverse-v3 audit_play --deadline $deadline -- historical act2 --workers 10
python $audit stock-v2 audit_play --deadline $deadline -- cross-stock outer4 --workers 2 --count 8 --stride 127
python $audit old-outer4-v2 audit_play --deadline $deadline -- latest outer4 --workers 3 --stride 8
python $audit old-act2-v2 audit_play --deadline $deadline -- latest act2 --workers 3 --stride 8
python $audit stats-v2 audit_stats --deadline $deadline -- --workers 2
python $audit compare-v2 audit_analysis --deadline $deadline -- --follow --workers 4 --compare act2:reverse-v3 --compare outer4:forward-v2 --compare outer4:stock-v2:forward-v2
python $audit compare-old-v2 audit_old --deadline $deadline -- --outer4-run old-outer4-v2 --act2-run old-act2-v2
python experiments/baseline-audit-0/audit_archive.py --verify --full-hashes
```

`audit_analysis.py`、`audit_old.py` 和 `audit_stats.py` 重算读取的原始分片 SHA-256。每个配对条目保留两边的通过状态、步骤、HP、等值状态及首差路径。归档索引列出有效运行、原始分片、比较结果和工作器收据。失败及被替代的工程尝试保留原始收据。生产中断后，可用同一运行参数和新运行名加 `--reuse <旧运行名>`，复用已停止 Job 的完整 FULL 分片。
