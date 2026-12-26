# 复现与依赖

## 只用常驻库

复制 engine/combat-math-engine 目录到新路径。使用已配置好链接器的 Rust 工具链。实测 rustc / cargo 1.100.1，x86_64-pc-windows-gnu，2021 edition。无需下载依赖。

~~~powershell
Set-Location engine/combat-math-engine
$env:CARGO_TARGET_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
cargo test --offline --locked --release -j1
cargo run --offline --locked --release -j1 --example resume
~~~

本机如未将工具链加入 PATH，在仓库根、进入 crate 前运行下列配置。

~~~powershell
$bin = (Resolve-Path '../infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin').Path
$env:Path = "$bin;$env:Path"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER = Join-Path (Split-Path $bin) 'lib/rustlib/x86_64-pc-windows-gnu/bin/self-contained/x86_64-w64-mingw32-gcc.exe'
~~~

预期 7 项通过。resume 得到两行 Decision，敌人 HP 分别 [0,6]、[3,3]，质量 189/216、27/216，E=2、挡 3。测试含复制、反序、恢复、错队列、非法输入、提前清场、强制续步死亡和逐击光环失效。

实际 clean4s 在全新 scratch/b/src-only 中只复制锁定库，清理继承环境，用新 Cargo home、用户目录和 target，先 metadata，再 test --no-run 与 build --example resume，均 --locked --offline，release 单任务，手动启动测试和示例。外置 clean.json、clean/b 的 -vv、dep-info、编译器和执行输出可查。Cargo 无依赖、无 build.rs、默认无特性，源码排查隐式嵌入、环境及外部 I/O。两执行进程 GetProcessIoCounters 的读取操作和字节均为 0。此检查不含操作系统装载与编译器全部访问路径，未使用 ACL 隔离或逐文件系统追踪。

## 真实研究环境

|组件|独立性与来源|
|---|---|
|库、配方、示例|独立。一次性参考父版 build/prod/code.rs，来源摘要和行区间见 [LINEAGE](LINEAGE.json)。现有模块由 Cargo 直接构建，无历史拼接|
|搜索控制器|driver 只依赖上述路径库，启用 meter，可独立编译。实际运行需匹配的公开协议输入，实验参数保留在外层|
|规则表核对|离线需要父版 parse3s、emit3s、固定的原生注册及升级源。按 [PROGRAMS](../combat-solve-3/PROGRAMS.json) 和 lineage4s 的 make、rust 过程重建 11 种牌的 22 个分支并核对规范化内容。新版本须重新校验和更新表，不能换源沿用|
|原生与输入|依赖 SOLVE-2/3、MATH、OPTIMAL-5 的桥、面板和外置构建，g3 锁 V0_113_0，物理源码根为 combat-por-2/run01/build/guarded/simulation/crates。关键源 SHA 见 LINEAGE|
|复核|本地依赖仓库及外置证据，真实重放另需原生服务和 DEV 授权。封存校验无须启动战斗|

权威时序定位于 sts2-core/src。combat_loop.rs 3080、3161、3224、3613 及 hooks.rs 2262 核对强制出牌和收尾。hooks.rs 10180 起及 monsters.rs 1904 核对尸蛞蝓，hooks.rs 4336、8805 核对缩小。配方另核 card_effects.rs。稳定编号保留旧 0–117，新增范围沿用父版的 118–122。

在授权工作区仓库根逐条执行，任何校验失败即停。只读检查不应重开封存写作业。

~~~powershell
python -B -X utf8 experiments/panel-access-1/access.py
python -B -X utf8 experiments/panel-access-1/test_access.py -v
python -B -X utf8 experiments/combat-solve-4/sealed4s.py
python -B -X utf8 experiments/combat-solve-4/review4s.py
python -B -X utf8 experiments/combat-solve-4/replay4s.py programs
python -B -X utf8 experiments/combat-solve-4/replay4s.py C32
~~~

启动核对面板回执和别名，使用继承的 openings、Host.load 等受审读者，在读取 b2 前比较 entry_key 与 world_key 原始字符串。限制 Weak 和 Normal 各 4,096 个 DEV_ONLY。2,401 供体及别名不用于新确认，4,864 do_not_open 供体保护。父版封存、面板测试、源码清单和六行定位已核。C01–C38 可按编号替换重放。外置 sts2-assets/experiment-logs/combat-solve-4/run01 只读，完整输入不进 Git。交付包在仓库同级 CombatLab25/COMBAT-SOLVE-4-results.zip，旁有独立摘要。
