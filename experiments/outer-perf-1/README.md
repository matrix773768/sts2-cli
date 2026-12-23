# OUTER-PERF-1 只读交付入口

[验收报告](../../docs/outer-perf-1/REPORT.md) · [运行和恢复](../../docs/outer-perf-1/OPS.md) · [交接包](../../docs/outer-perf-1/handoff/START-HERE.md)

所有名单仅用于工程。不要将运行目录、试验身份或余下预留身份接入训练、开发提名和确认。默认打印无绑定、单块配置。无检测通过的本机拓扑时显式选择 default。

在本目录使用 Python 3.10 和原有 orjson 环境。前两条只读参数，不发新局。第三条需要同级 sts2-assets 的实测记录。最后两条只使用仓库内轻量文件。

```powershell
python -B -X utf8 pfconfig.py default
python -B -X utf8 pfconfig.py recommended
python -B -X utf8 pfscore.py read
python -B -X utf8 ../../docs/outer-perf-1/handoff/paired.py ../../docs/outer-perf-1/tables/measured.csv
python -B -X utf8 ../../docs/outer-perf-1/handoff/test_paired.py
```

- `pfbase.py`、`pfregister.py` 负责身份约束、占用过滤和写保护。`pfhost.py`、`pfjob.py` 负责进程级绑定、Job Object 和资源监控。
- `pfworker.py` 以进程隔离方式适配封存的 DATA-1，通过原生生成、独立证明、视图构造、第二读者四池回传。`pfrun.py` 处理发放、按序提交、快照及安全排空。`pfdesign.py` 冻结比较，`pfconfig.py` 为只读配置开关。
- `pfsem.py`、`pfcheck.py`、`pfscore.py`、`pfhistory.py`、`pfprobe.py`、`pftest.py` 分别负责语义、完整性、离线决策、历史只读验证、正式入口复演和反例。
- `pfbuild.py`、`pfshadow.py`、`pfshadow.rs`、`pfenv.rs` 只用于隔离测量，严禁将影子二进制当作正式后端。
- `pfmetrics.py` 汇总时间和资源。`pfseal.py` 封存本轮工程证据。重资产关闭后禁止重新发放或继续写入。
