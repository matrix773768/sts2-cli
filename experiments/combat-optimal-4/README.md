# COMBAT-OPTIMAL-4

本目录是冻结研究的轻量源码。[报告](../../docs/combat-optimal-4/REPORT.md) 解释口径，[复算说明](../../docs/combat-optimal-4/REPRODUCE.md) 说明环境与外置索引。无线上接线、训练或策略晋级。

- light4.py 只读 CSV 和 SHA-256 清单，用 Python 标准库核对区间、权重、边际、首动和计时。
- cold4.py 以临时构建从源码重新解指定格，可单独核对检查点。默认 Cubex D0。
- pool4.py、survey4.py、screen4.py、plan4.py 分别处理来源、调查、筛查和锁定。
- kernel.rs、dp.py、rules4.py、cache4.py、stream4.py、clock4.py 构成主求解和资源控制。
- reverse.rs、pair.rs、duet4.py、slab4.py、lower4.py 是独立逐卡读者，graph4.py、binary4.py、verify4.py 生成或强制重走策略。
- entry.rs、lab.rs、native4.py、delta.py、fight4.py 处理原生造局、差分和两臂复演。
- online4.py、auditonline4.py、snapshot4.py、earlier4.py 区分在线停止和离线复核。quote4.py、diagnose4.py 处理观察段与候选。
- gate4.py 只在主线全部通过后放行两格挑战。full4.py、seal.py 分别处理独立验收与一次性封存。

原始资产目录为仓库同级 sts2-assets/experiment-logs/combat-optimal-4/run01。写入器仅用于本次运行，封存后应使用只读入口。不得向已封存的 run01 追加结果。
