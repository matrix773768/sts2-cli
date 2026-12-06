# SEARCH-2.1 归档

[结果报告](../../docs/m1-rep-13-search-2.1-results.md) · [截止与资产验收](archive.json) · [外置资产索引](assets.json)

外置资产相对于相邻的 `../sts2-assets`。`coverage.json` 固定旧缓存和本轮重编码缓存。`panel-design.json` 在读取任何新增条件结果前冻结；`panel.json` 关联原生前缀、候选和 8+8 条件世界证明。`fit.json` 固定学习曲线，`control-index.json` 指向正确关联原 SEARCH-2 缓存的早期控制点。原生影子的全部物理动作与独立重放在 `shadow.json` 的分片索引中。

`engine/DrawProbability/draw_launch.py` 通过 Windows Job 执行 `draw_sources`、`draw_panel`、`draw_gate`、`draw_cache`、`draw_fit`、`draw_eval`、`draw_shadow` 和 `draw_native_checks`。复现时隔离现有归档目录并设置新的绝对截止。数据和工程验收先于训练，专项条件采集可并行。用 CUDA 版 Python 执行 `draw_fit`，设置 `CUBLAS_WORKSPACE_CONFIG=:4096:8`；本机使用 `../rep3e-build/venv/Scripts/python.exe`，附加原有 COMPAT_SITE。完整权重、优化器、采样器、CPU/GPU RNG、缓存指纹和消费序列均保存在检查点或对应索引中。

两次专项采集失败由原生恢复与调度修复解决。原失败日志、退出码和已冻结的名单随最终结果保存。
