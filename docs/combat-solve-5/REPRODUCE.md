# SOLVE-5 复现与资产

## 只读核对

Windows，在 sts2-rep 根目录执行。要求匹配封存时的库与驱动、同级 sts2-assets、CombatLab25、父版封存物和现有面板访问授权。保留 Python 断言。若只持有结果包，可核对轻表、SHA256SUMS 及下列包内辅助账，不能据此重建物理原件。

~~~powershell
python -B -X utf8 experiments/panel-access-1/access.py
python -B -X utf8 experiments/panel-access-1/test_access.py -v
python -B -X utf8 experiments/combat-solve-5/sealed_s5.py
python -B -X utf8 experiments/combat-solve-5/review_s5.py
$checker = '../CombatLab25/kit/COMBAT-SOLVE-5/audit5.py'
python -B -X utf8 $checker --self-test
python -B -X utf8 $checker --parent docs/combat-solve-4
python -B -X utf8 $checker --ledger docs/combat-solve-5/MOVEMENT.csv
~~~

上项辅助脚本随原任务包提供。sealed_s5 反向逐件验外置资产、轻文件和 ZIP。review_s5 重新验双键、时间锁、服务、候选变动、实走和复核账。一次只复演一个已登记的 DEV 案例。以下示例已在受控作业中通过，按冻结服务重新冷读迁移案例 S32，与原收据逐字节比对。若预检失败、监测不可用或其他重任务占用，停止派发。

~~~powershell
python -B -X utf8 -c "import sys; sys.path.insert(0,'experiments/combat-solve-5'); import guard_s5; guard_s5.gate(); import replay_s5; replay_s5.replay('S32')"
~~~

- 父版提交 08ee73795256508fb062b1f79fb5fc7b7e458a79，启动基点 cffee347b05d660745f2136bb88a4c8e8e253e3a。R4 库已在变更前按原封条核验。本轮独立读者通过父 ZIP 校验原库。旧 sealed4s 会比较工作树当前库，复查旧版须使用对应提交的隔离源树和匹配的外置路径，不能用已演进的库替代。
- 原生 V0_113_0。沿用父 Rust GNU Windows 工具链 1.100.1、父 driver 和锁文件。B0 原服务 SHA-256 为 `3360addc838ae62a8e2bb281dff6d648406f4c22c759a74cba5a387abb2ea440`。B1 为 `171341fcc69bd262197c9b564e9f168e991ab73d0a88ef9e7f7f7dac26f9af2d`。库测试在独立 CARGO_TARGET_DIR 中按[维护说明](../../engine/combat-math-engine.md)运行。单工作线程、离线、锁版本。格式化约 7.6 秒，库测试 16.19 秒，10 项全过。父驱动连接新库编译 17.37 秒。
- 访问只限第一幕 Weak、Normal 的 8,192 个 DEV_ONLY 公开入口。面板按原始 entry_key 和 world_key 校验，2,401 个供体和别名继续排除于独立验收，4,864 个 do_not_open 供体未开。引用的原生、面板和父实验仍由各自权限及清单管理。策略无需身份信息，未使用历史答案、未来状态或物理种子。

## 执行记录

本地时间 2026-12-26，UTC+8。21:06:24 开始现场核对，21:08:24 完成父锁预检，21:14:21 登记供体，21:17:26 冻结 B0，21:22:01 冻结 B1，21:29:15 复核清理后采样。精确封存时间以 closed.json 的 at 和 complete 为准。先导中冷启动和整战均能在单作业预算内完成，两项修复可在已有原生服务重放，故选 L+。完成 39 个不同供体及 8 个迁移案例后停止，未扩大为独立验收。

[资源记录](RESOURCES.json)列出 25 个进程树及重试。守卫约每 0.9 秒检查并按分钟聚合，不逐次落盘，最长事件间隔 58.33 秒。单流式读者，树上限 3 GB。磁盘预扣 1.65 GB，RAM 和提交各预扣 4 GB。预扣后盘余至少 75 GB、可用内存至少 6 GB、提交率低于 80% 才派发。盘余至 72 GB、内存至 4 GB 或提交率至 85% 时停止，保留 70 GB 硬底线。未观察到越线。系统提交率最高 53.21%，树峰值 292,601,856 字节，物理最低可用 14,478,352,384 字节。分页分配 27,586,502,656 字节。

C 卷起始 81,109,946,368 字节，作业监测最低 78,937,899,008，另一次现场采样更低，为 **78,655,901,696**。复核清理后现场 81,090,002,944。采样不能捕获全部瞬时峰值。卷可用量受其他进程影响，不作为本轮净新增。

预检的守卫导入路径已纠正。首次写 B0 锁时大小写与已有 b0.json 冲突，独占写拒绝覆盖。改为 lock-b0.json，复测原七例。复核文件尚未签发时只读检查未通过，签发后已另读通过。单例重放首次遇到导入同名函数，明确冷读函数别名后同例复测通过。保留各次运行记录，不把工具重试计为对局或规则差异。

## 资产索引

- 外置 `../sts2-assets/experiment-logs/combat-solve-5/run01`。draft、b0 记录判定演进，panel、preregister 与两份锁记录选样和版本。quotes 为全板首报价，witness、controls 为隔离反例与对照，pilot、b0、dev、final、cold 为分阶段回执，perf 为性能表原数。build 下保留服务，logs 与 monitor 保留构建及作业记录。
- disposable.json 和 cleanup.json 对应本轮 target 与 cargo-home 的 32 件临时文件，清除逻辑量 6,350,695 字节。封存前外置 6,823,244 字节。含索引和封条的最终外置逻辑净新增以 [manifest.json](../../experiments/combat-solve-5/manifest.json) 的 total_bytes 为准，目录起初为空。无训练样本或私有缓存。未清除父版资产。
- 轻包 `../CombatLab25/COMBAT-SOLVE-5-results.zip` 与同名 .sha256，含本轮文档、研究程序、常驻库和维护说明。外置索引 assets.jsonl.gz 与封条 closed.json 均受清单校验。封后不再派发写入 run01 的守卫或重跑签发和清理脚本。
