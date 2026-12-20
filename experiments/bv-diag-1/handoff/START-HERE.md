# 请执行 BV-DIAG-1

请先读 BV-LONG-TERM.md 和 BV-DIAG-1.md，按后者在本地运行 V8-BOSS-2 与 OUTER-GROWTH-1。总墙钟最多两小时，从接手起计。按含独立验证的先导速率选档，保留两项、四阶段与两类窗口。将长期纪要和任务书一并原文纳入仓库。只本地提交，保持 P2、Legacy、局内与 V8 冻结，不训练、不推送、不晋级、不清理、不启动后续任务。

## 核对工具

check.py 是独立算术参考，只读，不含模拟器。Python 3.10+ 与 NumPy。先在本包目录运行，自行替换绝对路径和测速。例中的 3600 是扣除工程与收尾后的示例剩余秒数，6 与 10 是 B、G 每秒通过独立验收的示例战斗数。

~~~powershell
python -B check.py --test
python -B check.py --index "路径/experiments/outer-bv-8/results/boss-index.json.gz"
python -B check.py --budget --seconds 3600 --rates 6 10
python -B check.py --boss "路径/boss-loss.csv"
python -B check.py --growth "路径/growth-loss.csv"
~~~

- boss-loss.csv 表头为 `world,key,N_L,N_P,R_L,R_P,pred_N_L,pred_N_P,pred_R_L,pred_R_P`。一行一个完整世界键，四个实际净损与同口径预锁预测。检查等世界配对差和百分位区间，仅作独立交叉验证。正式分层权重、胜率和缺失项由本地分析程序按任务书实现。
- growth-loss.csv 表头为 `root,stage,horizon,m,k,A,B`。每行是一对终点净损，m、k 为根内从零连续编号的后缀与重复编号。horizon 填窗口类别，另留实际长度。每根一个独立祖先，按窗口及阶段给出等根均值。A/B/D 下的 mean、combat、menu、observed_menu 分别指均值、战斗方差、校正后的菜单方差、后缀均值的原始方差。输入仅包含完整矩形。主实现从预分配账本独立核验全部 ID、键、分母、来源、FULL 与排除项，另做根级区间和反转噪声参照。

SHA256SUMS 包含上述两份文档、本说明和脚本。初次发放已核对历史索引和算术样例。模拟器、真实权重、增长后缀对接、独立实战与封存由本地 Codex 执行。
