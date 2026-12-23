# OUTER-DATA-1 数据字典和使用界限

## 使用入口

默认根为项目同级的 `sts2-assets/experiment-logs/outer-data-1/run01`。迁移时将 `STS2_ASSET_ROOT` 指向资产根，同时保留正式引擎和历史父清单。块、子清单与原始轨迹按相对路径、字节数、SHA-256 三项绑定。例子在仓库的 `experiments/outer-data-1` 内用 Python 3.10 执行，沿用正式运行环境。关闭字节码写入。

```powershell
Set-Location -LiteralPath .\experiments\outer-data-1
python -B -X utf8 reader.py n2048 96
```

```python
from reader import Dataset
from random import Random

ds = Dataset("n32768")
rng = Random(1234)
keys = [ds.sample(rng) for _ in range(96)]
x, y, m = ds.supervised(keys)
assert all(ds.row_id(k) for k in keys)
public = ds.features(keys[0])
# 审计端单独调用，禁止喂给模型
audit = ds.audit(keys[0][0])
```

每个索引文件是 gzip 包裹的 UTF-8 JSON。选择索引名时不用扩展名。正式容量实验只用名为 `n2048`、`n4096`、`n8192`、`n16384`、`n32768` 的五个前缀。按旧源占总量比例分配到每一前缀，累计数四舍五入，分别在两条合格序列内保序。`interim` 开头的四个快照只是早期预览，旧源在前，严禁把预览点接到正式曲线。`legacy` 和 `fresh` 是合格来源分层。`pilot` 只做工程，`development` 沿用已暴露的历史开发用途。使用同一批数据的其他实验仍须从自己可用的开发集合中剔除同祖先或其他重叠。

## 物理与逻辑结构

1. `identity.json` 固定基点、原生运行时、权重、策略与搜索配置依赖。`release.json` 为放量前冻结的代码与负测门槛。`streams.json` 记录预占和承诺。原始身份池只由生产端和独立分区审计端使用，训练端不得读取。开发、确认、未决与未启用尾段均不因本轮复用而获得新资格。
2. `issued` 是按角色和原序登记的分配，`blocks` 是连续处置链。每块有上游父摘要、占用凭据、角色、起点、记录、计时及健康读数。`progress.json` 只跟踪已发布链，`pulse.json` 只记录在途状态。`snapshots` 的 `worlds` 逐项为块下标和块内下标。合格快照不含未决行，全部分配分母按块读取。可用 `tables/admission.csv` 对照核验。
3. `Dataset.record(i)` 取审计记录。`ref` 指向原生轨迹，历史 BV8 相对 `outer-bv-8/main`，新局相对本轮根。`read` 是独立原生读回、战斗计数及里程碑。`audit` 是第二读者重算结果。`part.files` 绑定 inputs、labels 和 index。原局带有动作带、公开菜单及物理索引、已落地选择、非选牌控制器记录、逐战入口与结算、原生校验及 B/C 计数。战斗中止和未决仅供审计。
4. `Dataset.features((i,j))` 只返回当时公开状态。inputs 按局共享卡牌表和地图表，每张永久牌按实例序列展开，重复牌保留重数。公开内容含卡种、等级、附魔、费用、词条和机制属性，遗物与公开计数、药水与槽、生命、上限、金钱、幕次、阶段、位置和地图。`boss`、`boss_visible` 来自动作带在该时点已揭晓的当前幕 Boss。转幕据实使用未知值。旧 B-XL 的空字段复现保留在原始证据。后续得知的遭遇不得倒填。
5. labels 的 `index` 记录原生步、阶段和物理选项。`pre` 与 `post` 分别表示该步点击前和落地后公开事实，`card` 是同一菜单点击前可构造的 AfterCardChoice。后者只保留合法已验证投影，其他菜单留在审计轨迹。三头依次为击破第一幕 Boss、抵达第二幕 Boss、过两幕。事件轴以每步四个位置区分决策前、选牌投影、进入战斗和结算边界。原生 Boss 里程碑以结算步骤的前一个子时点生效。提前死亡只关闭已达成的头，其余未达成目标在死亡前有负例。既成目标、终局后状态、未选候选均没有相应梯度。禁止用 `index`、实际选择、动作顺序、步号、种子、签名、终点、未揭晓牌序或审计元数据作为输入。
6. `Dataset.sample` 先等概率取世界，再等概率取真实可投影选牌或一般状态，各自池内均匀，空池归给另一侧。一般状态用冻结、确定的局内抽样，最多 24 个。索引保留全部可审计时点。`supervised` 返回输入张量元组、三列监督和三列掩码。`row_id` 供跨容量对齐，不能输入网络。没有选牌的死亡局仍可贡献一般状态。
7. `Dataset.hands(i)` 调用冻结只读复演器，用物理动作带重新取得战斗操作帧和手牌。`od1_restore.py` 按正式入口冷启动再现原局和逐战校验回执。`tables/cold.csv` 记录分源倒序复演。审计路径只能用于验真，严禁将复演隐变量带到选牌时刻。

## 复核口径

- `tables/outcomes.csv` 给出各角色完整四类结果及全部分配极值界。每项已知成功数除以分配数为下界，分子再加该项未知数为上界。完整率与只看完整局的目标比例分列。
- `tables/coverage.csv` 报告每组世界、菜单、候选投影与公开 Boss 旧字段空缺。`boss.csv`、`room.csv` 和 `reasons.csv` 分别细分公开 Boss、逐房和决策原因。持有同一角色标签的多次访问不可当成独立世界。`unresolved.csv` 对照原始票据，不能补作死亡或胜利。
- `tables/sources.csv` 记录其他研究资产的排除范围，`history.csv` 按原始历史批次标注处置，`windows.csv` 按连续块统计，`resources.csv` 按作业树读数统计。实际战斗、历史引用和为验真而重复的战斗分列。主控制器始终保持正式策略，XL 的读者和训练另记账。
