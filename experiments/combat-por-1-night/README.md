# COMBAT-POR-1 NIGHT 复算入口

本目录用于研究和复核。禁用在线发放。正式入口、模型和数据索引不在本次变更内。

- [中文结论、效应量和成本](../../docs/combat-por-1-night/REPORT.md)
- [算法、分派和随机屏障](../../docs/combat-por-1-night/METHOD.md)
- [复核、恢复、失败处置和安全边界](../../docs/combat-por-1-night/OPS.md)
- [首轮分歧和反例](../../docs/combat-por-1-night/CASES.md)
- [原始合同](../../docs/combat-por-1-night/handoff/START-HERE.md) · [冻结方案](../../docs/combat-por-1-night/protocol.json)

仅复算主结果，在仓库根目录用带 NumPy 的 Python 3.10 或更新版本执行

```powershell
python -B -X utf8 experiments/combat-por-1-night/replicate.py
```

这条命令只读取本次提交内的压缩配对表、清单和汇总，无需游戏、外置日志或联网。它复算配对统计，不替代原生证明。完整读回命令见 OPS。`pojob.py`、`porun.py`、`poaccept.py`、`poeval.py` 和 `pobuild.py` 属于已结束的采集流程，勿在本目录启动。

主确认用 **P10**。`p10/por.rs` 是该版文件，其余源覆盖与本目录同名文件一致。顶层 `por.rs` 是 P11，只用于开发期同根诊断。`pooverlay.py` 在内存复算两个源树并逐文件检查摘要。所有版本的源覆盖及成功构建的元数据保存在 [overlays.gz](../../docs/combat-por-1-night/overlays.gz)。
