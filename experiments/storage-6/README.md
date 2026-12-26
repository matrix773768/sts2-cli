# STORAGE-6 只读复核

在主仓库用 Python 3.10+ 执行，保持断言开启。外部交易仅一份，位于仓库同级的 `storage-6/run01`，禁止重放写入器。

```
python -B experiments/storage-6/test6.py
python -B experiments/storage-6/ledger6.py
python -B experiments/storage-6/ledger6.py --live
```

默认核对外置封条、轻量交付、全体意向、回执、批次校验及终扫金额。加 `--live` 再核查退役路径未出现、无损项及保留见证的内容摘要。加 `--lookup "项目相对路径"` 查一件的历史路径、卷、文件身份、原始字节及证据，路径以工作区为根并使用正斜杠。冷读不写文件，不重新跑研究、终扫或历史清理。新研究开始后现场可能变化，结论截至封存时。

`receipt.json` 锚定 `closed.json`。外置 `scope.json` 冻结边界和基线，`begin`、`end` 为独立扫描分片，`tally.gz` 为历史差分，`*.plan.gz` 保存逐件用途与见证，六个批次目录下 `intent.gz`、`ok.gz`、`checked` 构成核销链。`settle.json` 关闭写入，`reconciled.json` 和 `by-unit.gz` 保存独立重算。阶段名 cargo 仅指 REP11C1 PERF 临时编码副产物。仓库只提交只读工具、说明、单元分配表和小回执。

参见[结果](../../docs/storage-6-results.md)和[保留与损失](../../docs/storage-6-retention.md)。
