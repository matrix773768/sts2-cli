"""Portable, offline ledger with expandable paired cases."""
from env2 import *
from html import escape
from html.parser import HTMLParser
def rows(file):
    with (DOC/(file+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def render():
    entry=defaultdict(dict)
    for v in rows('BATTLES'):
        if v['batch']=='L' and v['room']=='Normal':entry[v['rank']][v['arm']]=v
    outcome={r['rank']:r for r in rows('GAPS')}
    native=defaultdict(dict)
    for v in rows('NATIVE'):
        if v['round']=='results':native[v['rank']][v['arm']]=int(v['paid'])
    top="""<!doctype html><html lang="zh-CN"><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>COMBAT-NNUE-2 · 逐场核对</title><style>
*{box-sizing:border-box}body{background:#f4f3ee;color:#183142;margin:0;font:16px/1.64 "Microsoft Yahei",system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1020px;padding:30px 20px 64px;margin:auto}
h1{font-size:clamp(23px,3vw,36px);line-height:1.35;letter-spacing:.01em;margin:12px 0}
header{color:#006657;letter-spacing:.12em;font-weight:bold;font-size:13px}
section{background:white;border:1px solid #e3e0d7;border-radius:12px;margin:16px auto;padding:14px 18px}
h2{font-size:20px;margin:0 0 8px}h3{font-size:16px;margin:0 0 8px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
table{border-collapse:collapse;width:100%;text-align:right;font-size:14px}
td,th{padding:6px;border-bottom:1px solid #e5e9eb;white-space:nowrap}
td:first-child,th:first-child{text-align:left}
.pos{color:#06735e}.neg{color:#b14529}.q{font-size:13px;color:#536877}
strong{font-size:18px}.scroll{overflow-x:auto}
summary{cursor:pointer;display:grid;grid-template-columns:65px minmax(120px,1.05fr) 1fr 79px;align-items:center;gap:6px;padding:9px 0}
summary:hover{background:#f5f8f8}details{border-top:1px solid #e1e7e6}
details[open]{background:#f7faf9;padding:0 10px 10px}
summary span:last-child{text-align:right;font-weight:600}
.track{position:relative;height:12px;background:linear-gradient(to right,#f0f2f1 49.8%,#a2b0af 49.8%,#a2b0af 50.2%,#f0f2f1 50.2%)}
.bar{position:absolute;top:0;height:12px}
a{color:#006c5c}p{margin:8px auto}
@media(max-width:730px){.grid{display:block}summary{font-size:12px;grid-template-columns:45px minmax(88px,1.3fr) .9fr 60px}section{padding:12px}main{padding:18px 10px}td,th{padding:4px;font-size:12px}}
</style><main><header>COMBAT-NNUE-2　 /　L+　 /　开发组</header>
<h1>持续重选能省多少血？</h1>
<p>普通战 88 个新供体，每个入口配对 8 条外部条件。绿色表示学生省血，橙色表示多付。数学域按无限生命累计实付，原生按治疗前实损。</p>
<div class="grid"><section><h2>数学整战</h2><table><tr><th>策略</th><th>实付 HP</th><th>墙钟 ms</th><th>CPU ms</th></tr>"""
    avg={v['arm']:v for v in rows('AVERAGES') if (v['part'],v['room'],v['batch'])==('all','Normal','L')}
    aliases=[('mu','μ'),('once','G-once'),('G','G-all'),('T','T0-all'),('old','NNUE-1')]
    def summary(v,title):
        return '<tr><th>'+title+'</th>'+''.join(f"<td>{float(v[k]):.3f}</td>" for k in ['paid','wall','cpu'])+'</tr>'
    top+=''.join(summary(avg[k],title) for k,title in aliases)
    top+='</table><p class="q">G-all 省 0.737 HP，95% 区间 [0.192, 1.270]。其中约 0.668 HP 来自第一次选择之后。</p></section>'
    top+='<section><h2>原生 FULL · 22 个普通战入口</h2><table><tr><th>策略</th><th>实付 HP</th><th>墙钟 ms</th><th>CPU ms</th></tr>'
    av={v['arm']:v for v in rows('NATIVE-AVG') if v['room']=='Normal'}
    top+=''.join(summary(av[k],title) for k,title in [('m','μ'),('G','G-all'),('r','冻结 r'),('K','学生前四 + E2'),('H','前四加票')])
    top+='''</table><p class="q">原生每入口只有一次实走。G 比 μ 多付 0.591 HP，95% 区间跨零。前四加票没有超过 r。</p></section></div>
<section><h2>按供体检查收益</h2>
<p>改善 52 场，持平 16 场，退化 20 场。点击任一行核对共同条件下每次实际执行的付款和分歧复价。表中的“独立复价”沿 G 自己访问的状态，给两条分歧路线各接同一 μ，每次用两批 72 票。</p>
<p class="q">按 μ − G-all 从大到小排列。每个条形自中线起算，同一刻度。正向在右。</p>'''
    delta=lambda k:float(outcome[k]['actual'])
    peak=max(abs(delta(k)) for k in entry)
    for k in sorted(entry,key=delta,reverse=True):
        data=entry[k]
        x=delta(k)
        st='pos' if x>0 else 'neg' if x<0 else ''
        col='#097863' if x>0 else '#c75a35'
        w=abs(x)/peak*50
        start=50 if x>=0 else 50-w
        title=escape(data['G']['enemy'].removesuffix('_NORMAL').replace('_',' ').title())
        top+=f'<details><summary><b>{k}</b><span>{title}</span><span class="track"><span class="bar" style="background:{col};width:{w}%;left:{start}%"></span></span><span class="{st}">{x:+.3f}</span></summary>'
        out=outcome[k]
        top+=f'<p class="q">分歧 {out["n"]} 次，学生估计每场省 {float(out["predicted"]):+.3f} HP，独立复价 {float(out["qsum"]):+.3f} HP。</p>'
        top+='<div class="scroll"><table><tr><th>数学策略</th>'+''.join(f'<th>{n}</th>' for n in range(1,9))+'<th>均值</th></tr>'
        for a,title in aliases:
            top+='<tr><th>'+title+'</th>'+''.join(f'<td>{int(y)}</td>' for y in data[a]['paid_list'].split())+f'<td>{float(data[a]["paid"]):.3f}</td></tr>'
        top+='</table></div>'
        if k in native:
            f=native[k]
            top+=f'<p>原生实付　μ {f["m"]}　G {f["G"]}　r {f["r"]}　前四再 E2 {f["K"]}</p>'
        top+='</details>'
    top+='</section><p class="q">离线计算结果。<a href="REPORT.md">中文报告</a>　<a href="PAIRED.csv">配对区间</a>　<a href="TOPK.csv">筛选结果</a>　<a href="NATIVE.csv">原生逐场</a></p></main></html>'
    assert top.count('<details>')==top.count('</details>')==88 and '<script' not in top
    HTMLParser().feed(top)
    save(DOC/'INDEX.html',top.encode())
if __name__=='__main__':render()
