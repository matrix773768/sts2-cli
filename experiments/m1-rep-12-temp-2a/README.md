# REP-12-TEMP-2A 复现与恢复

工作树为研究分支 research/m1-rep-9d2a，起点为 eec95fcbb6385e3577217e9cf33653b3d81997ba。Python 需要已有研究环境的 orjson、NumPy 与 CPU PyTorch，原生编译使用归档的 Windows Rust 工具链。数据保留在相邻 sts2-assets。模型、引擎和输入资产以 [生产身份](first/production-identity.json) 和 [归档](first/archive.json) 的 SHA-256 为准。

## 启动与恢复

首次执行按下列顺序。Windows Job 从挂起状态开始，绑定杀树并执行 [绝对截止](first/budget.json)。到安全收尾时间前不再提交新波次，硬截止强制回收全树。

```powershell
python -u engine/TemporalProduction/launch.py build
python -u engine/TemporalProduction/launch.py prepare
python -u engine/TemporalProduction/launch.py produce pilot
python -u engine/TemporalProduction/launch.py audit_data pilot
python -u engine/TemporalProduction/launch.py produce formal
python -u engine/TemporalProduction/launch.py archive
python -u engine/TemporalProduction/report.py
```

同一绝对预算内，恢复时从中断的阶段重跑同一命令。已封存的目录以及历史源资产保持原样。归档后的 formal-checkpoint.json.gz 可解压恢复同名 formal-progress.json。每个块先分别原子写入、同步自然、配对和分支三表，再发布块收据。生产器检查块的身份、入口、完整数据 SHA-256，并重算只有临时文件的块。归档额外收纳已发布收据但尚未写入波次索引的块。重新生产时用单独运行 ID 与独立预算文件。已有进程仍活动时，等待守卫退出再重跑同一 ID。

## 读法

- [自然入口目录](first/legacy-catalog.json.gz) 绑定 12J 原自然完整轨迹，包含无法成组与配额满足后无需恢复的所有原自然入口。新来源的完整自然跑局及独立原生证明在分片索引的 origin 中。
- [分片及配对索引](first/shard-index.json.gz) 的 admit 数组为正式收录组的零基下标。收据的 natural、pairs、branches 三项分别指向原始表。已完整核验的超配额组仍保留在分片中。
- [原生核验索引](first/native-proof-index.json.gz) 指向每个块及三表。新自然和分支记录逐条保存独立结算、完整动作与完整 C 流哈希。12J 自然项保存已核验的原分片和行位置。
- 每组 choices 的第一项是原实际路线，指向自然记录与该 C 的行下标。其余三项各自绑定一个实际物理差异路线。候选起点 C 在组中，分支表的 later_C 只含候选之后的新 C。监督按该路线实际结算计算 H(C)-H_T。
- engine/TemporalProduction/corpus.py 的 natural 和 paired 可以分开取数。samples 支持按 split 流式读取点态监督，只发射一次自然 C。split 由来源世界确定，延续旧训练源的身份。所有新表可用 TEMP-1 公开特征编码从原始 C 构建。
