# SEARCH-3 归档

[冻结合同](../../docs/m1-rep-13-search-3-contract.md) · [研究结果](../../docs/m1-rep-13-search-3-results.md) · [验收索引](archive.json)

`data-audit.json` 绑定了原生端点、旧经验和续策身份。原生终局与自然 C 语义在各自的分片及原始 SHA-256 下保留。`feature-index.json` 指向参数无关的公开缓存。`fit.json` 固定匹配样本序列、恢复权重及训练索引，`fit-progress.json` 保存各损失、共享梯度与诊断。`selection.json` 在独立复评前冻结共同步数和窄门槛。`battle.json` 指向完整动作带、C-only 筛选、原生重放和耗时分片。

外置路径相对于相邻的 `../sts2-assets`。复现使用隔离目录和新绝对时钟，依次运行 `engine/JointReveal/joint_launch.py joint_audit`、`joint_cache`、`joint_gate`、`joint_fit`、`joint_eval`、`joint_battle`、`joint_cost`。本机 CUDA 使用 `../rep3e-build/venv/Scripts/python.exe`，启用 `CUBLAS_WORKSPACE_CONFIG=:4096:8`，保持既有 COMPAT_SITE。检查点保存不同研究臂的权重、优化器、采样器、CPU/GPU RNG 和已消费批次摘要。验证入口 `joint_archive.py` 在归档前检查原生研究工作器、数据隔离及外置指纹。
