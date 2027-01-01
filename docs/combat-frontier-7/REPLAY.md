# 使用和复演

## 从哪里进入

源代码在 [experiments/combat-frontier-7](../../experiments/combat-frontier-7/)。当前版本是本机固定战研究引擎。可切换 C、N、Fast、Plan、消融和加宽对照。未把任何模式接入正式策略、自然跑局或训练。重件保持本机原位。轻包在仓库同级的 `CombatLab25/COMBAT-FRONTIER-7-LIGHT.zip`，包含两个 F7 目录及 `SHA256SUMS`，外侧另有 `.zip.sha256`。不要向原位解压覆盖。

- 仓库目录记作 R，本机为 `C:\Users\31830\Documents\ChatGPT\Slay the Spire 2 AI\sts2-rep`。以下命令在 R 下的 `experiments/combat-frontier-7` 中以 PowerShell 运行。代码沿用父版本 `1c1eb6ea24fb` 的 F5/F6 及其依赖。
- W 为 R 同级的 `combat-frontier-7`，H 为 R 同级 `sts2-assets/experiment-logs/combat-frontier-7/run01`。W 存储逐场证据、原生复演、复价与诊断。H 存储供体清单、物理入口、冷建输入、执行时钟、对照环境及失败。两者的清单与标记见 [CLOSED](CLOSED.json)。复演产生的兄弟目录单独封存。
- 实跑使用 64 位 Python 3.10.11，NumPy 2.2.6、orjson 3.11.9、PyTorch 2.12.0。还需本机既有规则源码、模型、历史开发入口、原生证明程序、Rust Windows GNU 工具链和离线 Cargo 依赖。构建参数完整记录于 `H/clean/cold7/input.json`，使用 `--offline --locked --release -j 3 --features rep3-probe`。仅凭轻包无法在没有本机资产的电脑上重建实战。
- 不要传入 `-O` 或禁用 Python 断言。实跑使用下列进程环境。切换命名空间前确保环境中没有旧的 `F5_REPLAY`、`F6_SPACE` 或 `F7_SPACE`。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
```

## 只读查看证据

```powershell
python -B trace7.py w0111Boss Plan,Gap 4 6
python -B trace7.py w1141Boss Fast,Plan 13 7
python -B trace7.py w1252Boss Plan,T 24 10
python -B trace7.py w1252Boss T,Plan -4 4
python -B outcomes7.py
python -B verifykit7.py
python -B archive7.py check
python -B integrity7.py
python -B archive7.py light
```

[查看器](../../experiments/combat-frontier-7/trace7.py) 按入口、逗号分隔的臂、起步和步数取出证据，负起步从终局倒数。`slot` 是原生合法动作索引，`pick` 是本轮片段在候选表里的索引。`by stage` 对 Plan 顺序是 C、R、R14、D3，未查询者用圆点。附带的费用和牌名取自当步公开手牌。T 和 P 显示原生动作，不虚构它们拥有 F7 的候选表。

[战果分解](../../experiments/combat-frontier-7/outcomes7.py) 只依赖 Python 标准库和轻包里的 CSV、REVIEWED。解压保留原目录层级即可运行，输出解读见 [战果](OUTCOMES.md)。其他命令依赖本机重件。

[综合校验](../../experiments/combat-frontier-7/verifykit7.py) 检查依赖、前次独立构建、失败留样、冷复演数据、主分数、内部流敏感性、首动作和名单枚举。`archive7.py check` 校验 W 和 H 两个主目录，`integrity7.py` 将校验范围扩大到所有封存目录和复核回执，`archive7.py light` 逐文件比较轻包。只做交付验真时可以省去单独的主目录检查。不要对封存目录再次执行一次性生成命令。

## 只用轻包复算区间

在解压后的 `experiments/combat-frontier-7` 中，先执行 `python -B outcomes7.py`。下面这段另需 NumPy，实测版本 2.2.6。它读取同级项目里的轻量表和预定权重参数，逐供体整簇重抽。每人每格的内部流数相同，每次重抽中五个条件一起出现。输出为流数、策略名、参照名、生命差与两个区间端点。同步核对胜率差与区间，遇到不符即失败。不需要原生规则、网络权重和战斗日志。得到相同分数不表示已经完成规则复演。

```powershell
@'
import json
import numpy as np
from outcomes7 import DOC, CELLS, rows, fights

spec = json.loads((DOC / "FROZEN.json").read_bytes())["plan"]["bootstrap"]
ids = sorted({d for cell,d in fights("P", 0)})
n = len(ids)
draws = np.random.default_rng(spec["seed"]).multinomial(n, [1/n]*n, spec["draws"])
weights = np.vstack([np.ones(n), draws])
for count, sheet in [(1, "SCORES"), (5, "REPEAT_SCORES")]:
    for r in rows(sheet):
        diff = np.zeros((len(CELLS), n, 2))
        mask = np.zeros((len(CELLS), n))
        for seed in range(count):
            a, b = (fights(r[t], seed) for t in ("arm", "base"))
            assert a.keys() == b.keys() == fights("P", 0).keys()
            for key, (start, x, _) in a.items():
                assert b[key][0] == start
                y = b[key][1]
                i, j = list(CELLS).index(key[0]), ids.index(key[1])
                diff[i,j] += (x-y, (x>0)-(y>0))
                mask[i,j] += 1
        denom = weights @ mask.T
        keep = (denom > 0).all(axis=1)
        assert int((~keep).sum()) == int(r["missing"])
        for k, columns in enumerate([("gain","low","high"), ("won","wonLow","wonHigh")]):
            net = ((weights[keep] @ diff[:,:,k].T) / denom[keep]).mean(axis=1)
            result = [net[0], *np.quantile(net[1:], [0.025, 0.975])]
            np.testing.assert_allclose(result, [float(r[c]) for c in columns],
                                       rtol=0, atol=1e-10)
            if k == 0:
                print(count, r["arm"], r["base"], *np.round(result, 4))
'@ | python -B -
```

## 重新跑一批固定战

[独立入口](../../experiments/combat-frontier-7/replay7.py) 使用一个未占用的 `F7_SPACE`。它只会新建两个同级证据目录，拒绝复用旧名称。每次执行前换成未使用的标识。示例使用八格各一场的 `scout`，把最后一项 `copy` 换为 `rebuild` 可从冻结输入和 F7 补丁离线冷建。

```powershell
$env:F7_SPACE = 'example7trial'
try {
    python -B replay7.py C,N,Fast,Plan scout copy
} finally {
    Remove-Item -LiteralPath 'Env:F7_SPACE'
}
```

`copy` 先验原始冷建二进制摘要。`rebuild` 从 F6 beta 的已验源码、F7 补丁和四份 Rust 代码重新生成全部输入，再逐项比对 cold7。程序只接受列出的面板名，可在最后加正整数限制前几场。`tune`、`hard`、`dev` 为本夜开发材料，`locked` 为一次复测的固定历史入口，留作复现，不能重新当作未看数据。原 P 和 T 的对照使用单独的进程，不通过这里的模式名代打。

## 本夜执行记录

以下是本夜关键环节的入口与参数，供溯源。一次性脚本依赖夜间时钟、独占输出和当时父提交。它们不会覆盖旧结果。完整重跑请用上面的新命名空间。

```powershell
python -B clock7.py start
python -B pool7.py
python -B inherit7.py write
python -B speed7.py quick1
python -B speed7.py cold7
python -B f7_pilot.py bench tune run
python -B lock7.py
python -B accept7.py measure
python -B accept7.py check
python -B truth7.py nativeExtra safety robust/P,T,Fast1,Plan1,Uniform1,Fast2,Plan2,Uniform2,Fast3,Plan3,Uniform3,Fast4,Plan4,Uniform4 crobust
python -B replica7.py
python -B veil7.py hideFinal cold7 Fast,Plan,Uniform,More,Gap,Blind,Extra
python -B veil7.py check hideFinal SWAPS
python -B checks7.py nativeFinal locked Plan tamperPlan
python -B checks7.py nativeFinal locked Fast tamperFast
```

`accept7.py measure` 的四次执行顺序为 `final`、`cold`、`robust`、`crobust`。主组和补充组分别核验。[预锁定义](FROZEN.json) 记录实际臂顺、参数、两批入口的摘要、四个额外内部流和抽样口径。逐次命令及两方向计时见 `H/matches/各方向/order.json`，每项包括入口下标、臂、开始偏移、主机墙钟和简短返回值。主组臂顺见 [f7_pilot](../../experiments/combat-frontier-7/f7_pilot.py)。独立核验作业保留在 `H/jobs/nativeFinal_0_0.json` 与 `nativeExtra_0_0.json`。

```powershell
python -B follow7.py choose 24
python -B follow7.py run 0 1
python -B follow7.py verify
python -B condition7.py run
python -B condition7.py proof
python -B case7.py
python -B runtime7.py
python -B explain7.py
python -B capacity7.py lock
python -B capacity7.py run
python -B capacity7.py check
python -B readback7.py run readPlanFinal
python -B readback7.py check readPlanFinal
python -B hint7.py readPlanFinal
python -B shadow7.py run shadowOne quick1
python -B shadow7.py run shadowTwo cold7 0 1
python -B shadow7.py check shadowOne shadowTwo
python -B latitude7.py shadowOne
python -B reach7.py
python -B custody7.py
python -B recount7.py
python -B witness7.py
python -B verifykit7.py record
python -B archive7.py seal
python -B archive7.py check
```

诊断与复核有部分并行，以上按输入依赖分组。第一个附加冷建复现使用 `reader7`。逐配置独立证明先用 `unsharedTry` 在两批各取一个入口，再用 `unsharedAll`。这些均为封存后独立程序，拒绝在已使用的目录重新开始。

```powershell
$env:F7_SPACE = 'reader7'
python -B replay7.py N,C,Fast,Plan,Uniform,More,Gap,Blind,Extra locked rebuild
Remove-Item -LiteralPath 'Env:F7_SPACE'
python -B portable7.py reader7
$env:F7_SPACE = 'unsharedTry'
python -B unshared7.py 1
Remove-Item -LiteralPath 'Env:F7_SPACE'
$env:F7_SPACE = 'unsharedAll'
python -B unshared7.py 0
Remove-Item -LiteralPath 'Env:F7_SPACE'
python -B unshared7.py check unsharedTry unsharedAll
```

随后用原 F6 冷建和反序试算核对主组。前者直接执行旧程序，后者同时取消 F7 的边界传输压缩、改用普通步进并颠倒内部计算顺序。`order7a` 的两轮写入不同子目录。末尾列出仅在首次封存时使用的命令。外部回执、独立复核及轻包内容见 [复核报告](REVIEW.md)。

```powershell
$env:F7_SPACE = 'baseline7'
python -B play7.py oldPilot cold1 locked N,C 0 1 4
python -B play7.py original cold1 locked N,C
Remove-Item -LiteralPath 'Env:F7_SPACE'
python -B parity7.py baseline7
$env:F7_SPACE = 'order7a'
python -B reverse7.py run first Fast,Plan,Uniform 4
Remove-Item -LiteralPath 'Env:F7_SPACE'
python -B reverse7.py check order7a first
$env:F7_SPACE = 'order7a'
python -B reverse7.py run verify Fast,Plan,Uniform,Gap 0
Remove-Item -LiteralPath 'Env:F7_SPACE'
python -B reverse7.py check order7a verify
python -B reverse7.py seal order7a first verify
python -B integrity7.py record
python -B verifykit7.py
python -B archive7.py lint
python -B integrity7.py
python -B archive7.py pack
python -B archive7.py light
```

## 维护入口

| 想检查的环节 | 源码 |
|---|---|
| 兼容层、菜单与报价请求 | [引擎](../../experiments/combat-frontier-7/engine7.py)、[底层批次](../../experiments/combat-frontier-7/adaptive7.py)、[补回规则](../../experiments/combat-frontier-7/menus7.py) |
| 条件世界与真实支付 | [原生推进](../../experiments/combat-frontier-7/forward7.rs)、[紧凑传输](../../experiments/combat-frontier-7/balance7.py) |
| 价格驱动的追加预算 | [两手表](../../experiments/combat-frontier-7/supply7.py)、[优先级](../../experiments/combat-frontier-7/passage7.py)、[确认](../../experiments/combat-frontier-7/concord7.py) |
| 生产配置及阶段防护 | [入口](../../experiments/combat-frontier-7/f7_projector.py)、[参数展开](../../experiments/combat-frontier-7/delivery7.py) |
| 盲核和统计 | [动作与叶子](../../experiments/combat-frontier-7/evidence7.py)、[分配](../../experiments/combat-frontier-7/credit7.py)、[原生绑定](../../experiments/combat-frontier-7/truth7.py)、[独立复算](../../experiments/combat-frontier-7/recount7.py) |
