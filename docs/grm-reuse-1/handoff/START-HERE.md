# GRM-REUSE-1 ｜ 本地 Codex 执行入口

请执行 GRM-REUSE-1，读完本文件、GRM-REUSE-1.md、DISCUSSION.md 和本地项目约定后直接开始。**先导实测后选档，无硬墙钟时限。选定的最高可行档完成后独立复核、封存、本地轻量提交并停止。** 开发中可以自主决定学习方法和工程实现。禁止据终验结果继续调参。正式策略保持冻结，BV9 保持停靠。不得推送、晋级、清理历史资产或启动下一轮。

在解压根目录中运行。前两条只用 Python 标准库，后两条使用项目 NumPy 环境。

```powershell
python -B -X utf8 kit/check.py
python -B -X utf8 kit/paired.py
python -B -X utf8 reference/GRM-REUSE-PILOT/audit.py reference/GRM-REUSE-PILOT/first
python -B -X utf8 reference/GRM-REUSE-PILOT/audit.py reference/GRM-REUSE-PILOT/second
```

预期 10 项自测通过。复算打印 669 对 802，改对 203、改错 70。两份原记录各 10,752、13,824 行。配对脚本与原审计使用不同的重抽随机源，区间端点会略变。数值审计有差异先在隔离目录定位。原先导仅供开发和对账，本轮应独立生成训练、开发和验收环境。

## 包内可以直接使用的部分

- reference/GRM-REUSE-PILOT 保留原始代码和记录。experiment.py 有顶层输出目录逻辑，先读后在隔离副本运行。原实现可批算 512 个完整式子，当作在线反馈时必须改成逐步调用或等价的严格遮蔽方式。
- kit/dispatch.py 是一个参考执行器，负责三队取首项、按次付费、记录残差和首次相容停止。queues 按索引 0、1、2 给出，队内已排序。probe 只接受候选编号，只返回 24 行公开值。策略只接收静态摘要及截至当前的历史。没有接入模型训练或安全隔离，正式投递需另设只读评分进程，不能让回调闭包读取未授权数据。
- kit/paired.py 对单预算、单面板、每环境每层等量的数据做环境配对重抽。CSV 列名为 env,known,case,method,status，其中状态 1 为成功，0 为失败，U 为技术未决。先另核锁定世界名单、父配对关系和唯一性。一个环境如有多个学习种子，分别配对报告，联合统计时在环境内先对身份等权，禁止把身份当环境。参考调用为 python -B kit/paired.py scores.csv R A 64 48，输出 A 减 R。
- kit/check.py 核验原始文件清单、轮换、停止、反馈遮蔽、错行、未决及历史计数。正式实验另做独立验证。
- 任务从先导基础上继续，训练和正式试验由本地 Codex 实际实施。先导代码中的已知片段编号、标准程序、验证输入和层别都不属于模型输入。

交付时第一屏给出主比较、反馈贡献、二级复用的独立结果和真实耗时。清楚说明哪些知识由模型发现，哪些由人工规定，哪一步仍依赖搜索。
