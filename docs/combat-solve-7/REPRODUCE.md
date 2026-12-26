# 本地复核与重演

在匹配输出提交的仓库根使用 Python 3.10、UTF-8、启用断言。轻包目录结构与仓库一致，仅带本轮驱动、常驻数学库、报告和外置证据索引。完整核验另需本机受保护的证据、父版结果包、固定面板授权和配套依赖。没有授权时只查轻表和包摘要。

```powershell
python -B -X utf8 experiments/panel-access-1/access.py
python -B -X utf8 experiments/panel-access-1/test_access.py -v
python -B -X utf8 experiments/combat-solve-7/review7.py
python -B -X utf8 experiments/combat-solve-7/sealed7.py
```

review7.py 不导入求解器、模拟器或结果生产脚本。它按注册表解析原生定义、比对父版归档与来源摘要，按双键和分支票复算授权分母、首报价、菜单权重、实走和未选证据，另由无序组合重新计算固定后继积分。sealed7.py 只读外置清单、逐文件 SHA、ZIP 和仓库轻表。封存后的读者不能向 run01 追加监控文件。

库的干净构建在独立 CARGO_TARGET_DIR、离线 CARGO_HOME、锁定 Windows GNU 工具链下完成。见 clean7.py 与 logs 下的 rustc、cargo、final-unit。运行命令为 `cargo test --lib --release --locked --offline -j1`。版本为 rustc 1.100.1 和 cargo 1.100.1，服务开启溢出检查，状态协议见 DESIGN。新服务和旧服务不可交换字段表。

## 生产顺序与证据来源

历史复演需隔离副本、匹配父提交和新的空白资产根。不要在已封存根重跑写入脚本。下列参数按阶段供复核，不是向历史根追加数据的入口。

1. 用匹配父树执行父版 review6、sealed6 及任务包 check7 的两种核对。通过 access 预检后，由 guard7 分派 pilot7、lead7、candidates7、survey7、select7。先导与父版验证在修改共享库前完成。pre.json 绑定旧摘要，pilot.json 锁定预算、种子和 panel.gz。父版逐行判定来自 scope6.admit，保留 top.extract。
2. 常驻库和 driver 独立编译。开发证据分 core、proto、r1、r2。最终开发链为 build7 r2，chain7、test7、trigger7、risk7、isolate7 各传 r2，play7 r2 proof、cold7 r2 proof。失败保留原版结果。开发中间版保存二进制、摘要和运行记录，未逐版交付源树。
3. lock7 断言六个预留入口尚无整战文件。随后 play7 b1 final、cold7 b1 final、scope7 b1、breadth7 b1、clean7。冷读从两条原生 FULL 重建，独立核每步及抽查未选边。按实际公开菜单重新报价，断言不把后继物理身份送给规划器。
4. perf7、q7、counter7、release7、observe7、cache7、tables7。release7 用 b1 模式 2 复测最终全部首报价，与原始扫描一致。observed.gz 按原生后继复算触发窗口。早期 observe.gz 仅查回合前弃牌，会少计回合结束时从手牌移入弃牌的攻击，保留作差异记录。
5. review7 check、review7 issue、仅当轮构建目录核验与清理、space7、close7、sealed7。外置证据位于 sts2-assets/experiment-logs/combat-solve-7/run01。manifest.json 指向冻结清单。所有原生输入、完整步骤与失败帧留在本机。试验口径不得进入训练或独立验收。

## 表的读取

MOVEMENT 的 16 位匿名摘要对应原始两键的有序对，表内无碰撞。static、menu、raw 是初筛与原始报价，s7 是追加反例裁定及复测后的最终分子。full 只统计冻结版完整实战。BLOCKS 为 424 个相关入口的多重原因，互斥分组用 SCOPE。BATTLES 的 installed 包含骨架中原来就能打出的能力，target_install 与 target_windows 只归因本轮目标。窗口按公开动作计，末次致死仅在原生终点与唯一来源吻合时归因。

COST 和 MICRO 的时间单位为 ns。整战 cpu_ns 与原生执行 native_ns 分列，首报价与计划时间按调用墙钟计。MICRO 每组三轮交替各 4 个根。QUOTES 的 events 顺序对应 meter.rs，包括十个旧计数和安装、反击、翻倍、消耗抽、回收、第三击复制。INTEGRATION 的 error 为估算减固定后继精确值。RISK 的 first 是从零起的动作下标。
