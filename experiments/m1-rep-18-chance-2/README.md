# REP-18-CHANCE-2 复现索引

[冻结合同](../../docs/m1-rep-18-chance-2-contract.md) · [结果](../../docs/m1-rep-18-chance-2-results.md) · [完整指纹与 Job 收据](archive.json)

- `source-*` 记录所属种子域、来源逐场原生证明、未产出收据和冻结入口。代表性查询和全部来源分母见 `census-analysis.json`。
- `dev-menus.json` 和 `ind-menus.json` 封存公开快照、首动作、条件键及搜索日志。`menu-admission.json.gz` 给出全部合法动作的实际纳入状态。
- `*-full.json`、`*-short.json` 和 `*-extended.json` 索引原始条件动作带、兑现血量和独立证明。`*-reference-analysis.json`、`*-analysis.json` 保存选择折与复评折、剂量、余量、候选竞争及死亡分项。
- `dev-engineering.json` 的收据包含同键缓存一致性、隐藏状态扰动和越界负例。`online-gate.json` 保存仅基于开发资料的上线判定。
- `factor-lock.json` 和 `factor-live.json` 记录 B40/J-B 四格试验。`pressure-live.json` 单列原历史普通房间的终局延迟压力。`late-build.json` 与 `late-census-*` 记录后续幕独立复验。
- `external-index.json.gz` 的相对路径以同级 `sts2-assets` 为根，包含字节数和 SHA-256。`jobs/` 中每个收据保存退出状态、墙钟、CPU、峰值内存和 Windows Job 排空计数。
- `archive.json` 的 `workspace` 保存本次归档的逐字节指纹，`workspace_lf` 保存文本的 LF 规范指纹，供使用不同 Git 换行配置的检出复验。

## 重跑顺序

在有相同冻结运行资产的独立副本中，保存原归档并给复现实例分配新的输出路径和时钟。使用 `paths2.py` 中的 `OUT`、`RAW` 和 `BUILD` 指向该实例。若重用已验收构建，先比对 `build-r2.json` 中的二进制和源码指纹。

```powershell
python engine/ChanceFirst/job2.py build2 2
python engine/ChanceFirst/job2.py sources2 dev 2048 --lanes 5
python engine/ChanceFirst/job2.py sources2 ind 3072 --lanes 6
python engine/ChanceFirst/job2.py sources2 census 128 --lanes 2
python engine/ChanceFirst/audit2.py census
python engine/ChanceFirst/audit2.py precision-lock
python engine/ChanceFirst/audit2.py precision-all-lock
python engine/ChanceFirst/job2.py study2 menus dev --lanes 5
python engine/ChanceFirst/job2.py study2 menus ind --lanes 6
python engine/ChanceFirst/audit2.py menus
python engine/ChanceFirst/job2.py study2 engineering dev --lanes 2
python engine/ChanceFirst/job2.py study2 full dev --lanes 7
python engine/ChanceFirst/analysis2.py dev --references-only
python engine/ChanceFirst/job2.py study2 short dev --lanes 6
python engine/ChanceFirst/job2.py study2 extended dev --lanes 5
python engine/ChanceFirst/analysis2.py dev
python engine/ChanceFirst/job2.py study2 full ind --lanes 8
python engine/ChanceFirst/analysis2.py ind --references-only
python engine/ChanceFirst/job2.py study2 short ind --lanes 8
python engine/ChanceFirst/analysis2.py ind
```

仅在 `online-gate.json` 通过后执行 `sources2 live 768` 与 `live2 live`。余量允许时，`sources2 factor 768`、`live2 factor`、`live2 pressure` 分别恢复 Hard 四格及历史压力结果。`study2 precision ind` 追加已冻结的条件键，`analysis2.py ind --precision` 在固定根复评标签。

`late2 build`、`late2 census --count 64` 和 `late2 probe` 单独运行后续幕诊断。汇总完成后执行 `python engine/ChanceFirst/audit2.py isolation` 和 `python engine/ChanceFirst/audit2.py archive`，核对来源身份、原生收据和前台工作器回收。
