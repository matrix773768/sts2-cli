# REP-13-SEARCH-2 研究归档

以 [冻结合同](../../docs/m1-rep-13-search-2-contract.md) 和 [结果报告](../../docs/m1-rep-13-search-2-results.md) 为准。归档索引和权重指纹以本机相邻的 `../sts2-assets` 为根。

## 证据

- `archive.json` 固定合同、结果、仓库内账本和 Windows Job 回收收据的 SHA-256。`assets.json` 固定外置原生采集、复放、模型、优化器、采样序列及原始日志。
- `allocation.json` 是基于先导吞吐冻结的配额。`production-main.json` 区分全部尝试、原生核验与实际采用。每个来源战斗的分片能追到公开根、候选前缀、8 条主批及开发的额外 8 条复评，也能追到自然路线的完整原生动作带。
- `features-main.json` 指向训练用 CPU FP32 缓存及每根 split 分配。`fit-primary.json` 保存检查点、梯度和开发主批。`selection.json` 在打开独立复评前锁定候选。`offline.json` 包含独立复评、规则分层、真实救回及新增死亡。`battle.json` 指向逐场原生核验记录。
- 人工读数见 [量化账本](metrics.md) 和 [数据分类](dataset-ledger.json)。既有 SEARCH-1 与本轮新增开发根各自独立记账。

## 复现

使用仓库基点 `2cf0f1952e7f431af452ccdda3711a0c7f67aa62` 加本轮研究代码，保留相邻模型和构建资产。给新运行设置 `SEARCH2_RUN` 和新的绝对时钟 `experiments/m1-rep-13-search-2-<运行名>/clock.json`。时钟字段见 [本轮守卫](clock.json)。先核对新运行目录和本轮归档路径分离，再按以下顺序在仓库根目录执行。

```powershell
python -X utf8 engine/GeneralReveal/general_launch.py general_sources
python -X utf8 engine/GeneralReveal/general_launch.py general_data pilot
# CUDA 版 Python 下执行下列两个阶段。CUBLAS_WORKSPACE_CONFIG=:4096:8。
python -X utf8 engine/GeneralReveal/general_launch.py general_gate gate-final.json
python -X utf8 engine/GeneralReveal/general_launch.py general_data main
python -X utf8 engine/GeneralReveal/general_launch.py general_fit
# CPU 原生逐菜单评分与独立物理复放。
python -X utf8 engine/GeneralReveal/general_launch.py general_battle
python -X utf8 engine/GeneralReveal/general_launch.py general_diagnostics
python -X utf8 engine/GeneralReveal/general_results.py summarize
```

训练守卫记录基础解释器和 CUDA 指标。检查点的 `model`、`optimizer`、`sampler`、`cpu_rng`、`cuda_rng`、缓存指纹和已消费索引 SHA 一起保存。第 2,048 步的恢复检查使用序列中的下一批，在 GPU 上复算两臂的损失与更新后全参数。
