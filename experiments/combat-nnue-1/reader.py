"""Build a self-contained, script-free comparison of all matched actions."""

from env1 import *
import csv, html
from html.parser import HTMLParser


def rows(name):
    with (DOC / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def render():
    start = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>COMBAT-NNUE-1 · 搜索代价和逐根复价</title>
<style>
:root{--ink:#152c3c;--teal:#087265;--bad:#b04321;--muted:#48606b;--edge:#d9e2e5}
*{box-sizing:border-box}body{margin:0;background:#f2f5f5;color:var(--ink);font:15px/1.6 system-ui,"Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1050px;margin:auto;padding:32px 20px 76px}section{background:white;padding:22px 26px;margin-top:20px;border:1px solid var(--edge);border-radius:13px}
h1,h2,p{margin:.4em 0}h1{font-size:clamp(22px,4vw,34px)}h2{font-size:20px}p,small{color:var(--muted)}small{font-size:13px}
.k{letter-spacing:.12em;color:var(--teal);font-size:13px;font-weight:bold}
.track{background:#eff3f4;display:flex;height:17px;border-radius:4px;overflow:hidden}
.bar{background:#275473}.net{background:#dc973d}.gain{background:#16927e}.loss{background:#d46943}
.mode,summary{display:grid;align-items:center;gap:14px;grid-template-columns:150px 1fr 110px 86px;padding:8px 0}
.num{text-align:right}.mode b{font-weight:600}details{border-top:1px solid var(--edge)}
summary{cursor:pointer;grid-template-columns:minmax(240px,1.1fr) 1fr 90px 90px;padding:12px 0}
summary:hover{background:#f7fbfc}summary strong:before{content:"▸ ";color:var(--teal)}details[open] summary strong:before{content:"▾ "}
.green{color:var(--teal)}.red{color:var(--bad)}.scroll{overflow:auto}
table{border-collapse:collapse;width:100%;white-space:nowrap;margin:10px 0;text-align:right}
th,td{padding:7px 11px;border-bottom:1px solid #e7eeee}th{color:var(--muted);font-size:13px;background:#f1f6f7}
th:first-child,td:first-child{text-align:left}td.pick{background:#dbefe8;color:#075448;font-weight:700}
.note{padding:8px 12px;border-left:3px solid var(--teal);background:#f3f8f7}
@media(max-width:700px){main{padding:18px 9px}section{padding:14px 12px}.mode{grid-template-columns:88px 1fr 68px 61px;gap:6px;font-size:13px}summary{grid-template-columns:1fr 80px 80px;gap:6px}summary strong{grid-column:1/-1}td,th{padding:6px}}
</style><main><div class="k">COMBAT-NNUE-1　/　L4　·　2026-12-27</div>
<h1>什么时候值得更新战斗记忆？</h1>
<p>第一幕普通战历史开发组。28 个战斗根来自 26 个开局，同池 268 个候选。所有代价越低越好。</p>
<section><h2>每条边维护的代价</h2>
<p>横条为 E2 的整根时间。深蓝含候选生成、复制、转移和差分记录，橙色为实际报价时间。每次报价平均对应 86.1 次试探。</p>
<div class="mode"><small>实现</small><small>平均耗时</small><small class="num">毫秒 / 根</small><small class="num">μs / 报价</small></div>"""
    out = [start]
    times = rows("TIME.csv")
    top = max(float(t["ms"]) for t in times)
    names = ["完整重算", "沿边记差分", "实时维护", "只对照根快照"]
    for t, name in zip(times, names, strict=True):
        y, n = float(t["ms"]), float(t["net_ms"])
        out.append(
            f'<div class="mode"><b>{name}</b><div class="track"><i class="bar" style="width:{100*(y-n)/top:.4f}%"></i><i class="net" style="width:{100*n/top:.4f}%"></i></div><b class="num">{y:.2f}</b><span class="num">{float(t["net_us"]):.3f}</span></div>'
        )
    out.append(
        """<p class="note">报价最快的实时维护版，整根耗时增加 27.7%。其余三种方法的配对区间重叠，默认保留完整重算。</p></section>
<section><h2>报价准不准，选完后付多少？</h2><p>前两列以共同条件续策 V 为参照。后两列使用各自的首段和执行规则，另以两批各 72 票复价。全部单位为 HP。</p>
<div class="scroll"><table><tr><th>方法</th><th>报价 MAE</th><th>首段后悔</th><th>接固定续策</th><th>按自身策略执行</th></tr>"""
    )
    prices = {r["method"]: r for r in rows("PRICE.csv") if r["reference"] == "V"}
    execution = read(DOC / "EXEC.json")
    for key, arm, name in [
        ("old2", "oldE2", "旧小网 E2"),
        ("E0", "CE0", "新网直接报价"),
        ("E1", "CE1", "新网展开一次"),
        ("E2", "CE2", "新网展开两次"),
        ("T0", "T0", "推到终局 T0"),
        ("T1", "T1", "改选再推演 T1"),
    ]:
        v = prices[arm]
        out.append(
            f'<tr><td>{name}</td><td>{float(v["action_mae"]):.3f}</td><td>{float(v["regret"]):.3f}</td><td>{execution[key+"_fixed"][0]:.3f}</td><td>{execution[key][0]:.3f}</td></tr>'
        )
    out.append(
        """</table></div><p>新网 E2 相对 E0 少付 1.746 HP，95% 供体区间 [0.850, 2.817]。相对 T1 少付 0.016 HP，区间 [−0.345, 0.462]。本次是数学模拟，不代表正式策略的整战收益。</p></section>
<section><h2>展开查看每场的全部候选</h2>
<p>按 E0 到 E2 的首段后悔改善排序。绿条为改善，橙条为恶化。右侧依次列出后悔减少和自身策略少付的 HP。点击标题可见数学引擎动作编号序列、该片段已付和各方法总报价。浅绿底标出每列首选。</p>"""
    )
    moves = rows("MOVES.csv")
    roots = sorted(rows("ROOTS.csv"), key=lambda r: -float(r["gain02"]))
    scale = max(abs(float(r["gain02"])) for r in roots)
    for r in roots:
        g = float(r["gain02"])
        name = html.escape(r["enemy"].replace("_NORMAL", "").replace("_", " ").title())
        sign = "green" if g > 0 else "red" if g < 0 else ""
        color = "gain" if g >= 0 else "loss"
        out.append(
            f'<details><summary><strong>{r["rank"]} · {name}</strong><span class="track"><i class="{color}" style="width:{100*abs(g)/scale:.2f}%"></i></span><b class="num {sign}">{g:+.3f}</b><span class="num">{float(r["exec02"]):+.3f}</span></summary>'
        )
        out.append(
            '<div class="scroll"><table><tr><th>动作词</th><th>已付</th><th>旧 E2</th><th>新 E0</th><th>新 E1</th><th>新 E2</th><th>T1</th><th>参照 V</th></tr>'
        )
        group = [m for m in moves if m["rank"] == r["rank"]]
        tags = ["oldE2", "CE0", "CE1", "CE2", "T1", "V"]
        best = {k: min(range(len(group)), key=lambda j: float(group[j][k])) for k in tags}
        for j, m in enumerate(group):
            out.append(f'<tr><td><code>{html.escape(m["path"])}</code></td><td>{m["paid"]}</td>')
            for k in tags:
                css = "pick" if j == best[k] else ""
                out.append(f'<td class="{css}">{float(m[k]):.3f}</td>')
            out.append("</tr>")
        out.append("</table></div></details>")
    out.append(
        "</section><p>共同候选和公开规则沿用 SOLVE-10。已付已计入总价。尾部抽样近似不构成精确最优性证书。离线文件无外部资源。</p></main></html>"
    )
    text = "\n".join(out)
    HTMLParser().feed(text)
    assert (
        text.count("<details>") == 28
        and text.count("<code>") == 268
        and text.count('class="pick"') == 168
    )
    write(DOC / "REVIEW.html", (text + "\n").encode())


if __name__ == "__main__":
    render()
