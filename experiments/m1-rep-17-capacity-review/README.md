# CAPACITY-REVIEW 证据索引

本目录保留五场历史诊断的定稿索引、带时限的 Windows Job 收据、候选与条件计划、完整战斗、第一幕护栏和终局资源复验。外置原始动作带、条件标签和独立原生证明位于同级资产库，路径及 SHA-256 在 [归档](archive.json) 中。 [结果](../../docs/m1-rep-17-capacity-review-results.md)

监督入口为 `engine/CapacityReview/review_job.py`。阶段为 `classic plan`、`classic battles`、`classic`、`supplement`、`windows`、`candidate_proof`、`closing`、`terminal` 及 `timing`。终局阶段依次保留复活混杂、库存变化与直接治疗见证，分别使用 `--refine`、`--same-potions` 和 `--heal`。运行 `analyze.py` 聚合两套续策并计算配对区间。归档可只读复验。

```powershell
python -X utf8 engine/CapacityReview/archive_review.py --verify
```

实验中所有候选来自原 O96 菜单或预锁的公开合法行动绑定。训练资产仅按冻结的部署身份读取。
