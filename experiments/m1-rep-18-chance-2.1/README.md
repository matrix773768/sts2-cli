# REP-18-CHANCE-2.1 复现索引

[合同](../../docs/m1-rep-18-chance-2.1-contract.md) · [结果](../../docs/m1-rep-18-chance-2.1-results.md) · [归档](archive.json)

- `provenance.json` 储存原策略、模型及上轮条件证据的身份。`source-isolation.json` 保存来源去交集验证。
- `single-*` 与 `online-*` 分别锁定单根干预和持续在线面板，保留每场实际带、条件样本、未改选和异常收据。
- `act-lock.json` 锁定三臂整幕名单和批次次序。`act-progress.json` 索引实跑与场后证明。`act-results.json` 保存整幕配对及正式晋级护栏。
- `terminal-witnesses-r2.json` 记录安全阈值、历史长延迟、合理治疗和被动复活资源见证。首轮工程失败收据另存。安全策略从未进入三臂能力主比较。
- `terminal-common-cap-detail.json` 复查三臂共用的截断动作带与隔离 GB2 完整原生回放。`safety-act-results.json` 单列新自然世界的安全配对。
- `single-reference*` 存放以早期来源清单冻结的十二根辅助研究。`late-census-3.json.gz` 与 `late-probe.json` 记录后续幕自然来源与条件复评，追加来源单列于 `later-extension/`。
- `jobs/` 记录原生监督运行，`external-index.json.gz` 中相对路径以同级 `sts2-assets` 为根。归档文本提供逐字节与 LF 规范指纹。

在有相同冻结资产的独立副本中，先更换 `paths21.py` 中的复现输出路径并记录新时钟。

```powershell
python engine/ChanceConfirm/audit21.py provenance
python engine/ChanceConfirm/job21.py build21 1
python engine/ChanceConfirm/job21.py sources21 online --workers 7
python engine/ChanceConfirm/job21.py sources21 single --workers 6
python engine/ChanceConfirm/job21.py battle21 pilot-r2 --workers 5
python engine/ChanceConfirm/job21.py battle21 online --workers 7
python engine/ChanceConfirm/job21.py battle21 single --workers 8
python engine/ChanceConfirm/job21.py act21 pilot --lanes 5
python engine/ChanceConfirm/job21.py act21 run --lanes 12
python engine/ChanceConfirm/job21.py build21 resource
python engine/ChanceConfirm/job21.py guard21 --attempt 2
python engine/ChanceConfirm/job21.py guard21 --g3
python engine/ChanceConfirm/job21.py guard21 --common-cap 4021931547
python engine/ChanceConfirm/guard21.py --common-cap-detail
python engine/ChanceConfirm/job21.py sources21 safety --workers 2
python engine/ChanceConfirm/job21.py battle21 safety --workers 3
python engine/ChanceConfirm/job21.py single_reference21
```

余量足够时，`sources21 online-extra` 和 `battle21 online-extra` 会在新的 Hard 面板用原配置复验。新增自然保障整幕使用 `job21.py guard21 --natural-act`。后续幕诊断使用 `job21.py late21 census` 和 `job21.py late21 probe`，追加来源使用 `--extended`。各产物与第一幕能力主面板分开。全部工作结束后执行 `audit21.py isolation` 与 `audit21.py archive`。
