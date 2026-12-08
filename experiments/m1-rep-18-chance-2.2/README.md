# REP-18-CHANCE-2.2 复现索引

[合同](../../docs/m1-rep-18-chance-2.2-contract.md) · [结果](../../docs/m1-rep-18-chance-2.2-results.md) · [归档](archive.json)

`clock.json` 在两项研究间共享。`provenance.json` 验证上游路由、模型与原生构建。`engineering.json` 建立三套新路由及冻结 B2 对照的原生等价证据。`act-lock.json` 冻结独立名单和轮换次序，`act-progress.json` 索引逐批部署和独立验证。`act-results.json` 与 `act-profile.json` 保存通过率、资源和成本。

在有相同资产的独立复现目录中重设本研究的输出路径和时钟。外置文件索引相对于同级 `sts2-assets`。

```powershell
python engine/ChanceRoute/audit22.py provenance
python engine/ChanceRoute/job22.py route build22
python engine/ChanceRoute/job22.py route act22 pilot --lanes 4
python engine/ChanceRoute/job22.py route act22 act --lanes 12
python engine/ChanceRoute/job22.py route act22 act-termination
python engine/ChanceRoute/audit22.py profile
python engine/ChanceRoute/audit22.py archive-route
```

`build22 cached` 与 `act22 calibrate-proof` 复现等语义的离线证明缓存。`act22 host-profile` 使用工程名单细分宿主回调耗时。若 `audit22.py direct-plan` 允许分配额外直接对照，可运行 `act22 direct --lanes 12 --cached-proof`，并单列 `act22 direct-termination`。如果正式运行确有中断，`act22 act --resume` 按原锁恢复，保留已完整执行和验证的实测批次时间。
