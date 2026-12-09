# REP-23-RANK-0

真实四选一卡奖菜单的跨幕相对构筑学习。 [研究合同](../../docs/m1-rep-23-rank-0-contract.md) · [架构](../../docs/m1-rep-23-rank-0-architecture.md) · [结果](../../docs/m1-rep-23-rank-0-results.md)

在仓库根目录运行。每个实验 ID 创建独立目录，位于相邻的 `sts2-assets/experiment-logs/rep23-rank-0/`。重跑使用新的 ID 和未来的带时区截止时间。 `--` 后的参数传给具体阶段。

```powershell
$entry = 'experiments/m1-rep-23-rank-0/rank_job.py'
$cuda = '../rep3e-build/venv/Scripts/python.exe'
$deadline = (Get-Date).AddHours(5).ToString('o')
python $entry my-corpus rank_inventory --deadline $deadline -- --workers 6
python $entry my-plan rank_plans --deadline $deadline -- my-corpus
python $entry my-pilot rank_native --deadline $deadline -- my-plan pilot --workers 12
python $entry my-pilot-tensors rank_tensors --deadline $deadline -- my-pilot
& $cuda $entry my-gpu-pilot rank_train --deadline $deadline -- my-pilot-tensors --probe
python $entry my-train-a rank_native --minutes 78 --deadline $deadline -- my-plan train --workers 10 --count 512
python $entry my-train-b rank_native --minutes 62 --deadline $deadline -- my-plan train --workers 12 --start 512 --count 512
python $entry my-dev rank_native --minutes 82 --deadline $deadline -- my-plan dev --workers 4
python $entry my-train-tensors rank_tensors --deadline $deadline -- my-train-a my-train-b
python $entry my-dev-tensors rank_tensors --deadline $deadline -- my-dev
& $cuda $entry my-models rank_train --minutes 35 --deadline $deadline -- my-train-tensors my-dev-tensors
python $entry my-confirm rank_native --minutes 45 --deadline $deadline -- my-plan confirm --workers 12 --seal my-models
python $entry my-confirm-tensors rank_tensors --deadline $deadline -- my-confirm
python $entry my-confirm-eval rank_eval --deadline $deadline -- my-confirm-tensors my-models
```

以上顺序执行的复现命令给出较宽的总截止时间。本次研究并行生产了训练与开发批次，在 1,024 菜单名单中按 512、128、384 分片。 `rank_tensors` 接受同一冻结名单下的多份分片收据。

Boss 使用 `rank_native <计划> boss --seal <封点>`。历史见证先用 `rank_plans --witness-supplement <主计划>` 增补 case-01 F17，再用 `rank_native <补充计划> witness`。两者均由 `rank_tensors` 和 `rank_eval` 生成菜单级报告。若生产窗口已结束，后续窗口可用 `--resume-from <旧运行>` 校验并拾取已完成菜单。

部署通路的研究二进制由 `rank_rollout_build` 构建。 `rank_rollout identity <构建>` 核对原选择回填后的真实动作带。通过选点门槛后用 `rank_rollout smoke <构建> --seal <封点>`，并凭成功收据运行 `rank_rollout natural <构建> --seal <封点> --smoke <冒烟>`。

本次自然对照使用用户修订收据。复现该对照时，冒烟和正式自然跑局均采用封存的 `models-v1`，并附 `--admission-revision natural-admission-revision.json`。 `rank_changed <开发评价> <确认评价>` 从原始封存评价中计算改选率和改选后的兑现。

`archive.json` 记录冻结身份、训练选择、结果及收据。 `external-index.json` 保存压缩证据、文件和模型的可复验引用。运行 `python experiments/m1-rep-23-rank-0/rank_archive.py --verify` 重新核验。
