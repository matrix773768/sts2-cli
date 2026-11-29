# SpireEngine 0.1

CORE 和 RUN 共用的 Rust 库。规则版本为 STS2 v0.113.0，单人铁甲战士 A0。上游为 spire-mentor 的 core、content 和编译辅助 srchash。项目自有的轻量模型可离线运行。

## 构建与验收

需要 Python 3.9 或更高版本，以及可编译该上游的 Rust 工具链。以下 PowerShell 命令在仓库根目录执行，源码目录、构建目录和验收输出目录分别使用新路径。

```powershell
$pin = '7d6d9e97d5a21e307c4afcd0b2d3eca1c4fecbbb'
git clone -c core.autocrlf=false --filter=blob:none --no-checkout --revision=$pin https://github.com/tfriedel/spire-mentor.git ../spire-source
git -C ../spire-source sparse-checkout set --no-cone '/LICENSE' '/NOTICE' '/PROVENANCE.md' '/sts2-rs/LICENSE' '/sts2-rs/Cargo.*' '/sts2-rs/crates/sts2-core/src/' '/sts2-rs/crates/sts2-core/Cargo.toml' '/sts2-rs/crates/sts2-core/build.rs' '/sts2-rs/crates/sts2-content/src/' '/sts2-rs/crates/sts2-content/Cargo.toml' '/sts2-rs/crates/sts2-content/build.rs' '/sts2-rs/crates/sts2-srchash/'
git -C ../spire-source read-tree -mu HEAD
$d = 'engine/SpireEngine'
python -B "$d/prepare.py" ../spire-source ../spire-build
cargo test --release --locked --manifest-path ../spire-build/Cargo.toml -p spire-engine
cargo build --release --locked --manifest-path ../spire-build/Cargo.toml -p spire-engine
$exe = '../spire-build/target/release/spire-engine.exe'
python -B "$d/verify.py" $exe ../spire-verification
```

已有冻结源码时可从 `prepare.py` 开始。准备脚本核对 965 个 Git blob，只复制清单内的规则和构建输入，应用仓库中的小补丁，安装引擎源码、锁文件和上游许可说明。工作区以外的 Rust 客户端可声明路径依赖 `spire-engine = { path = "../spire-build/spire-engine" }`。Linux 上使用没有 `.exe` 后缀的二进制。Windows GNU 实测使用 Rust 1.100.1、自带的 MinGW 链接器和离线 Cargo 源，设置 `CARGO_PROFILE_RELEASE_LTO=false`、`CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16`。源码和衍生数据的分发范围见 [上游说明](https://github.com/tfriedel/spire-mentor/blob/7d6d9e97d5a21e307c4afcd0b2d3eca1c4fecbbb/NOTICE)。

## 两个入口

```powershell
& $exe core ../core.jsonl 1011
& $exe run ../runs.jsonl 1011 1000 1001 1002
& $exe fork ../fork.json 1011
& $exe bench ../times.json 1011
```

每个入口要求新输出文件。标准输出给出 JSON 摘要。当前研究面板沿用 3A 的数字种子映射，1011 对应游戏字符串 `INFRA3A1011`。CORE 从新游戏抵达已验证的 Seapunk 首次发牌，输出完整合法动作、各动作的质量、两步叶、可恢复 C 的后继、模型评价及小型迁移夹具。RUN 直接驱动真实 RunManager。多个种子的同类决策会在同一轮送入模型。每条轨迹保留种子、步序和终局，可从原始公开事实重新编码。

## Rust 接口

| 调用方 | 接口和约定 |
| --- | --- |
| RUN | `Environment::new`、`observe`、`step`、`outcome`。动作索引绑定到这次观察的修订号。局外分叉用 `checkpoint`、`clone`、`restore`，释放用 Rust 的 `drop`。 |
| 真实战斗生产 | 任意正在进行的战斗均可调用 `combat_checkpoint`。返回独立 `CombatEnvironment`，可继续执行真实战斗直到终局。完整跑局继续由原环境完成战后结算。 |
| CORE | `Environment::public_root` 返回受支持的后验或原因。节点提供 `legal`、`observe`、`expand_many`、`expand` 和 `sample`。每条精确边交付条件质量、剩余质量、原因和物理执行数。 |
| C | `boundary()` 返回实际抽牌数和回合开始侧钩子的完成标志。C 没有玩家菜单。精确节点调用 `resume_limited` 或 `resume`，采样节点调用自己的 `resume`。C 的 `resources()` 是入战跑局上下文；当前血量、金币、药水、能力和牌区读 `observe()`。 |
| 机制研究 | `laboratory` 和 `laboratory_piles` 接收公开牌型、升级、已知顶底和未知多重集。用 `describe_play`、`bind_play`、`play_orders` 检查行动重绑定与次序。公开效果提示可由 `Play::effect` 获取。 |
| 学习 | 实现 `Model::batch`，输入是一组公开 `Observation`。每项返回按合法菜单排列的有限 logits 和一个有限 value。实现 `Strategy::select` 可替换选择规则，`run_with_strategies` 分别接受战斗与局外模型和策略。自然搜索节点通过 `model_input` 使用同一接口。 |

`Observation.bindings` 是原生的类型化合法菜单。JSON 中的菜单保留动作名、公开槽位、选项及目标。动作空间为可变长，菜单成员即合法掩码。训练时按批次补齐维度，并屏蔽补齐位置。行动索引只在对应菜单内有意义。研究夹具没有完整跑局上下文，`model_input()` 返回 `None`，其结构化战斗事实仍可读取。

## Python 批接口

将本目录加入 Python 模块路径后，可按整批调度和流式读取经验。搜索或模型执行期间无需回调 Python。

```python
from batch import produce, experiences

summary = produce(executable, "new-cohort.jsonl", [1011, 1000])
for record in experiences("new-cohort.jsonl"):
    if record["type"] == "decision":
        observation = record["observation"]
        selected = observation["menu"][record["index"]]
```

经验流先写版本头，再按 `run` 与 `step` 关联 `battle_root`、`decision`、`battle_end` 和 `run_end`。训练前可按整局终局给各步回填标签。批模型只收到观察；运行种子与事后结果属于轨迹元数据。当前公开字段、精确域、未解决机制及实测数据见[交接报告](../../docs/m1-infra3b-unified-engine.md)。
