# COMBAT-POR-2 研究入口

本目录为已封存研究源码。参阅 [中文报告](../../docs/combat-por-2/REPORT.md)、[方法](../../docs/combat-por-2/METHOD.md) 与 [复算说明](../../docs/combat-por-2/REPRODUCE.md)。新入口没有挂到正式配置。

| 文件 | 作用 |
|---|---|
| pobase.py、postart.py、poreg.py、pojob.py | 资产路径、初始身份、祖先排除、Windows 作业对象与资源门禁 |
| patch2.py、pobuild.py、polab.py | P10 隔离副本、原生屏障和研究运行环境 |
| prior.py、fixed.py、labtest.py、calibrate.py | 旧版与固定前缀回归、私有带对照、小手牌校准 |
| light.rs、routes.rs、cert.rs | 顺序状态更新、根提案及 UID 绑定、保守双序检查 |
| series.py、tier.py、adjust.py、increase.py、ifreeze.py | 配对生产、档位轨迹及独立人工版冻结 |
| teacher.py、model.py、residual.py、larger.py、supply.py | 根上候选的 C 监督、三档实训与训练前缀复核 |
| prelock.py、sequential.py、schedule.py | 提名、预登记、分阶段自然确认 |
| reader2.py、repeat.py、panel.py | 独立读者、冷载实跑和同根候选并集 |
| summarize.py、bundle.py、replicate.py、costs.py | 主统计、轻量复算输入、独立算法和成本 |
| examples.py、followthrough.py | 提案与实际动作逐项匹配、Boss 丢胜定位和先导 K 对照 |
| evidence.py、verify2.py、seal.py | 回归证据、终验和双遍外置清单 |

仓库内可以直接运行 `python -B replicate.py`。生产脚本仅限原始研究隔离路径，已有档案拒绝写入。不要把中途暂停的 T1 当作待恢复生产任务。
