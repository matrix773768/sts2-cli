# GRM-BRIDGE-1 阶段封存

见 [中文报告](../../docs/grm-bridge-1/REPORT.md)、[方法与运行边界](../../docs/grm-bridge-1/METHOD.md) 及 [用户缩量记录](../../docs/grm-bridge-1/interim.json)。执行记录为 256 个共同开局，禁止把原来预登记的 1,024 称为已完成样本。没有改动正式控制器或模型。

## 独立复算

从本仓库根目录或解压后的轻量包根目录运行。仅依赖 Python 标准库。第一条检查附件和归档清单，验证自然验收名单，按原始 1,024 个动作槽位重新计数，并用附件实现重算三项配对差。第二条可单独复算。

```powershell
python -B -X utf8 experiments/grm-bridge-1/brverify.py
python -B -X utf8 docs/grm-bridge-1/handoff/reference/bridge_check.py --panel docs/grm-bridge-1/interim/natural.csv
```

本机保留了同级 `sts2-assets` 时，可给第一条增加 `--assets` 二次遍历外置封存清单。外置目录以 `docs/grm-bridge-1/closed.json` 为锚点。计分文件中的问号表示未决。在实际仓库可从此目录导入 `brpolicy.Player("fit")`，用 `encode` 和 `eval` 读取已冻结的五种子集成。需要本机原始资产、NumPy 和 orjson。`brapi.measure` 接收公开快照、按展示排序的四个合法投影、程序库和独立测量域，`brapi.replacement` 适配新的四分读出。`brmirror` 是单构筑标量复算器。

## 证据索引与恢复

| 模块 | 功能 |
|---|---|
| `brids`、`brold`、`brreserve`、`brdata` | 历史隔离，预分配与真实后缀 |
| `brpanel`、`brphysical`、`brgrowth`、`brlocal` | 原生菜单和成长干预，FULL 与第二读者 |
| `brmath`、`brforge`、`brsearch`、`brdev`、`brdimension` | 有界程序、提案、交叉拟合、开发与集中度 |
| `brfeatures`、`brlabels`、`brtrain`、`brpolicy` | 公开特征、掩码监督、训练和冷载 |
| `brstrict`、`br256`、`brinterim`、`brcount256` | 原版自然确认、缩量、独立重算 |
| `brattest`、`brmatrix`、`brarchive` | 原始证据、监督张量复原与封存 |

本地重资产按不可变运行目录保存。保留原始调用顺序、报错和独立核验回执。`streams.json` 绑定 `pool.gz`，`confirm.json` 绑定 `models/fit/index.json`。`natural-runtime.json` 固定四臂原版口径。`accepted/natural` 的 0000 至 0031 共 32 块每块 32 条，下一组为预留表零基位置 256。`accepted/menuIn-0000` 已完成 10 块每块 48 条，下一位置 480。尚未生成独立菜单战斗和成长验收。

当前目录在封存后只读。若后来获得继续验证的明确授权，在独立续跑目录挂接这些摘要，沿用原种子、原动作及冻结身份，跳过已验收位置。运行脚本保留了复现时所用的阶段驱动，不直接对封存目录重新执行。新模型不得再把已揭晓前缀当作未见验收。原始交接包、轻量结果表和脚本随本次提交，原生二进制、权重与大轨迹只留本机。
