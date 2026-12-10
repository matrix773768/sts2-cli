# REP-23-RANK-1

[合同](../../docs/m1-rep-23-rank-1-contract.md) · [架构](../../docs/m1-rep-23-rank-1-architecture.md) · [结果](../../docs/m1-rep-23-rank-1-results.md) · [归档](archive.json)

从仓库根运行。实验资产保存在相邻的 `sts2-assets/experiment-logs/rep23-rank-1`。每次作业以独立的新 ID 写入结果。Windows Job 负责时限和回收。

```powershell
$entry = 'experiments/m1-rep-23-rank-1/r1_entry.py'
$cuda = '../rep3e-build/venv/Scripts/python.exe'
python $entry plan-v1 r1_plan --minutes 10 --boundary production_end
python $entry pilot-v1 r1_native --minutes 20 --boundary production_end -- plan-v1 train1 --pilot --workers 6
python $entry production-v1 r1_native --minutes 285 --boundary production_end -- plan-v1 dev train1 --workers 12 --prior pilot-v1
python $entry wire-v1 r1_wire --minutes 19 --boundary production_end
python $entry identity-v1 r1_play --minutes 18 --boundary production_end -- identity wire-v1 --workers 2
python $entry pilot-packed-v1 r1_pack --minutes 10 --boundary production_end -- plan-v1 train pilot-v1 --probe
& $cuda $entry gradient-v2 r1_model --minutes 8 --boundary production_end -- pilot-packed-v1 --probe
python experiments/m1-rep-23-rank-1/r1_campaign.py production-v1 --pilot pilot-v1
```

以上命令以已初始化的同一研究钟为前提。实际执行中的阶段签名与恢复尝试在外置 `clock.json`、`identity.json` 和 `campaign.json`。绝对时间从 RANK-0.2 最新完整已核验提交锁定后开始。独立确认由模型封存结果准入。终了后可按归档的实际参数使用 `--replay` 和全新的 `replay-` 作业 ID。既有结果用哈希核验即可。

每个原生菜单都有紧凑结算和逐候选证明。重试从原冻结遭遇的下一备份键接受完整四候选。未决证据另外保留。脚本使用 `--prior` 从已排空的 Windows Job 复用合格结果。若有全量散列校验需求，执行以下第二条命令。

```powershell
python experiments/m1-rep-23-rank-1/r1_archive.py --verify
python experiments/m1-rep-23-rank-1/r1_archive.py --verify --full-hashes
```

额外构筑覆盖名单由 `r1_breadth` 从剩余祖先封存。核心标签、独立确认和自然验证具备足够余量时，使用 `r1_native -- <名单 ID> breadth --workers 12` 生产普通 K8、精英 K8、Boss K4 的独立证据。若在本轮封存后完成，结果单独随档保留。

## 重启恢复

第三轮的原目录为 `production-round3-v1`。`r1_recovery.py` 对 704 个已落盘整菜单复核冻结条件和已存证据指纹，并在 `recovery-intake-v1` 单独记录收据引用、重启后进程检查、缺失菜单与恢复时窗。原 Job 收据及 CPU 工时缺口由清单显式标记。只有该清单能为这个中断批次提供补跑前缀。

经授权的恢复队列沿 `plan-v1` 加载零基索引 699、704、706–1021，共 318 个待补菜单。工作器通过 `r1_native -- plan-v1 train3 --workers 12 --prior recovery-intake-v1` 执行，原条件及合法备份规则均由计划派生。连续流程由 `r1_resume_campaign.py` 限定于恢复时窗内，依次完成打包、匹配训练、独立确认与符合护栏的自然验证。恢复窗口没有追加构筑覆盖作业。

归档时用 `r1_report.py` 从新旧收据生成结果与资源账本，然后运行 `r1_archive.py`。原中断标记保留在旧 `campaign.json`，延续阶段由 `resume-state.json` 记录。
