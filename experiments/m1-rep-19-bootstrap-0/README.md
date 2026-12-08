# REP-19-BOOTSTRAP-0 复现索引

[合同](../../docs/m1-rep-19-bootstrap-0-contract.md) · [结果](../../docs/m1-rep-19-bootstrap-0-results.md) · [归档](archive.json)

正式研究的两类标签分开存储。`diagnosis-plan-r2.json.gz` 冻结独立根、共同条件键和相同公开 C 候选。`diagnosis-*` 保存原生核验状态和新旧续策估计。`safety.json` 保存历史终局与公开牌顶故障见证，`production-*` 保存新自然来源、原子库存分片及停止或外推所用吞吐。

重设输出路径和共享时钟后，复用 CHANCE-2.2 的冻结原生构建。外置索引以同级 `sts2-assets` 为根。

```powershell
python engine/ChanceRoute/job22.py bootstrap safety22
python engine/ChanceRoute/job22.py bootstrap build22 layered
python engine/ChanceRoute/job22.py bootstrap bootstrap22 sources --lanes 4
python engine/ChanceRoute/job22.py bootstrap bootstrap22 base --lanes 4 --pilot-only
python engine/ChanceRoute/job22.py bootstrap bootstrap22 base --lanes 4
python engine/ChanceRoute/job22.py bootstrap bootstrap22 production-smoke
python engine/ChanceRoute/job22.py bootstrap bootstrap22 production --lanes 4
python engine/ChanceRoute/audit22.py inventory
python engine/ChanceRoute/audit22.py diagnosis
python engine/ChanceRoute/audit22.py archive-bootstrap
```

本轮正式生产采用两条工作器，与同时进行的正式路由试验和条件标签工作保持有限并发。`precision-plan` 通过时可追加 `bootstrap22 extend`，按照冻结键将同一名单统一扩充至 16+16。`bootstrap22 hidden` 验证前置隐藏扰动，`bootstrap22 matched-cost` 复查与已验证库存匹配的同物理 OLD／NEW 标签成本。
