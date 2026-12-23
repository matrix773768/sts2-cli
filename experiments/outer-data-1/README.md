# OUTER-DATA-1

[报告](../../docs/outer-data-1/REPORT.md) · [数据字典及实际加载范例](../../docs/outer-data-1/DATA.md) · [断点协议](../../docs/outer-data-1/OPS.md)

在此目录执行 `python -B -X utf8 reader.py n2048 96`，以固定快照抽取 96 行。执行 `python -B -X utf8 od1_seal.py test` 校验轻量文件及外部父依赖。重资产位于 STS2_ASSET_ROOT 下 experiment-logs/outer-data-1/run01。只读，生产入口已关账。