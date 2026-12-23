# OUTER-XL-REF-1　原版 B-XL 对照

[研究报告](../../docs/outer-xl-ref-1/REPORT.md) · [同菜单复核](../../docs/outer-xl-ref-1/A.md) · [原任务书](../../docs/outer-xl-ref-1/handoff/OUTER-XL-REF-1.md)

在本目录使用 Python 3.10 或更高版本即可离线复算。只需要标准库，推荐首先执行第一条。第二条在任务书目录运行原附件测试。

```powershell
python -B -X utf8 recheck.py
Push-Location ../../docs/outer-xl-ref-1/handoff
python -B -X utf8 -m unittest -v
Pop-Location
```

完整外置资产在同级 sts2-assets/experiment-logs/outer-xl-ref-1/run01，可由 STS2_ASSET_ROOT 指向同一资产树。具备原始 Python 环境和对应只读依赖时，`python -B -X utf8 seal_ref.py test` 额外核对封存清单、脚本和本地父依赖。运算清单和恢复边界见[复算说明](../../docs/outer-xl-ref-1/REPRODUCE.md)。封存副本不能写入生产树。
