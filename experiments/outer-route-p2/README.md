# P2 独立自然跑局与正式接管

本轮用户授权在 1,024 个新开局上单独确认 OUTER-ROUTE-1 的 P2，确认后由它正式接管。基点为 `8017673a648edea4bb26db560ce48cfa864912d8`。[结果与适用范围](../../docs/outer-route-p2-results.md) · [上轮策略定义](../outer-route-1/README.md) · [现行局外配置](../../configs/rep-outer-official.json)

## 正式运行

在仓库根目录执行 `python -B engine/OuterBuild/official20.py SEED`，把 SEED 换成无符号 32 位开局编号。返回局外策略、战斗身份、通过标志、独立 FULL 结果和确定性摘要。正常终点为死亡或第二幕 Boss 击破。若像本轮一样在第二幕战斗中触及上限，命令行非零退出，回执单列 `ActionLimit` 和 `FULL-prefix`，`verified=False`、`prefix_verified=True`、`clear2=None`。`--legacy` 显式调用旧的第一幕战斗入口，不能把它当成本次双幕对照。底层战斗核、旧研究工具及正式整局入口分开维护。现行局外身份在 `configs/rep-outer-official.json`，战斗核身份仍由 `configs/rep-battle-official.json` 钉住。

批量调用可复用同一个进程内的会话。Windows 上须在可导入的 Python 文件中使用主程序保护。

```python
from engine.OuterRoute import Official

if __name__ == "__main__":
    with Official() as session:
        world, receipt = session.actual(12345)
        print(receipt["outer"], receipt["clear2"], receipt["verified"])
```

保留 `engine/OuterRoute`、上轮 `results/updated.json.gz`、`results/tags.json`、本轮 `results/confirmation.json`、配置引用的全部权重与正式版原生可执行文件。后者放在同级资产库 `engine-builds/official-outer-p2-v1`，与上轮验收版本字节相同。生产需要本机已有的 Windows 原生运行环境、CO1 的 ALL96 及其 W40-TD 权重、B2-NBC 基础依赖和整局验真服务。会话复用已认证的部署原生桥，不加载 V7 预测网络，不发起研究任务。缺失或不一致时直接报告错误。API 的轻量返回保留实战轨迹及入口，`trace=True` 另保留详细搜索与条件见证。

## 独立复核

以下只读命令在项目根目录运行。完整核验需要本轮外置目录 `../sts2-assets/experiment-logs/outer-route-p2/main` 及原有依赖。

```powershell
python -B -X utf8 experiments/outer-route-p2/test_p2.py
python -B -X utf8 experiments/outer-route-p2/review_p2.py check
python -B -X utf8 experiments/outer-route-p2/limit_audit.py
python -B -X utf8 experiments/outer-route-p2/archive_p2.py check
```

[锁文件](results/lock.json)记录全部 1,024 个开局、完整顺序、预先指定的 8 个冷重放位置、版本和摘要。继承 CO1 累计隔离表，追加 DEPLOY-1 全部 2,088 个预留身份和 ROUTE-1 全部 2,064 个身份，按种子、别名、主键和低 32 位验证。[本次隔离表](results/exclude.csv) 供后续注册使用。有效样本量为 1,024，任何相同开局的回放和入口验收均不增加分母。主指标为真实第二幕 Boss 击破次数除以全分配数，区间使用双侧 Wilson 95%。单臂结果仅用于确认冻结策略的绝对表现。

[逐开局表](results/settled.csv) 中 reach 和 clear 按原生进入与幕末结算计数。数字后缀 1、2 表示幕次。elite 为实际精英战，won_elite 为击杀，camp 为地图营火，rest 和 smith 为实际营火动作。route_switch 和 rest_switch 表示相对同一真实菜单的基础动作改选次数。ns 是局外回调耗时，cpu 是整局进程及工作器记账，单位均为纳秒。内部 B、C 计数为核验项。[Boss 入口表](results/entries.csv) 的 receipt 对应外置 `confirm/{seed}-P2.gz` 摘要，`world.od_entries` 保存战前快照，`world.tape[:tape_end]` 可从自然祖先恢复。额外的大件包括审计输入、逐决策比对、区块回执、遥测与归档索引。

其中 1,023 局有完整终局回执。`2020101232` 对应外置 `prefix.gz`，第二幕 `clear2` 为 `?`。第一幕 Boss 已实结，入口摘要同样指向此前缀。另存的 `extended/result.gz` 仅用于同键上限诊断，未纳入统计或改写原动作。

## 执行记录

以下仅说明已完成的执行顺序，不能在原封存上重新派发。

1. `register_p2.py` 复核父封存、依赖、工作器、正式配置和排除域，单次登记。`run_p2.py` 每块 64 局、8 个并发进程，复用修复过同坐标节点绑定的原版 P2，指向独占工作目录。完整 FULL 在生产端先行。受控作业用 Windows Job Object 和五秒资源采样，低于 105 GB 停发，保留 100 GB 底线。
2. `readback_p2.py` 独立按原生动作带回放，核对起止状态、合法菜单、战斗、Boss 及公开可见信息。`parity_p2.py` 在全部已揭晓决策上逐一比较正式实现与研究版的评分、动作、回退及次序。正式实现只有 P2，去掉了其他臂及 V7 加载。
3. `review_p2.py publish` 从封闭回执独立复算并发布确认表。`release_p2.py stage` 绑定证据，`probe` 在上线前做冷载，`install` 发布配置，随后切换默认入口。`accept` 对预锁的 8 个键逆序运行，`archive_p2.py cli` 从默认命令再核验首个键。可核对[冷载](results/probe.json)、[入口复验](results/accept.json)和[命令行回执](results/cli.json)。
4. `check_cap.py` 通过正式默认会话单独复验未决局，核对轨迹、逐决策回执和[返回状态](results/limit-replay.json)。预锁的 8 个开局均为死亡，`check_clear.py` 追加[首个实胜键的接口测试](results/clear-replay.json)，只检查胜利返回分支。`archive_p2.py publish` 与 `check` 发布并读回本地封存。未训练、修改战斗权重、清理历史资产、推送或启动后续工作。

### 生产中断与恢复

原辅助回放器只接受已结算战斗，在第 846 个开局的未决战斗处断言失败。`continue_p2.py` 锁定已完成的 887 份回执，仅派发另外缺少的 136 个原键。`inspect_p2.py` 保存问题开局的原生轨迹和回放边界，`prefix_p2.py` 核验同键再次运行，`resume_blocks.py` 合并区块并单列未决键。`long_p2.py` 在隔离构建中仅延长动作上限。两次诊断都在原辅助回放器拒收前保留了快照，不能把报错视为死亡。`limit_audit.py --publish` 独立核对两份快照、原始动作前缀和源码差异，生成[诊断表](results/limit.json)。诊断没有改动正式上限或局内策略。
