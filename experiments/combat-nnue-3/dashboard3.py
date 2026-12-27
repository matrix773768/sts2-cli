"""Dependency-free local effect plots and donor drill-down."""
from explain3 import *
from html import escape
def name(x):return {'mu':'μ','T':'T₀[μ] 24','TG':'T₀[G₁] 24','fast':'T₀[G₁] 10'}.get(x,x)
def num(x):return f'{float(x):.3f}'
def generate():
    style="""body{background:#f2f5f5;color:#142a32;margin:0;font-family:system-ui,'Microsoft YaHei',sans-serif;font-variant-numeric:tabular-nums}main{max-width:1120px;margin:auto;padding:28px 4vw}header{background:#123745;color:#fff;padding:32px 4vw;border-radius:16px;margin-bottom:22px}header b{letter-spacing:2px;color:#84e9ce}h1{font-size:clamp(24px,4vw,38px);margin:12px 0}p{line-height:1.7}a{color:#056c67}section{background:white;margin:16px 0;padding:22px;border-radius:12px}label{background:#e1e8ea;display:inline-block;padding:10px 16px;border-radius:18px;margin:3px;cursor:pointer}input{position:absolute;opacity:0}input:focus+label{outline:3px solid #be5e27}input:checked+label{background:#135866;color:white}.panel{display:none}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:14px}td,th{padding:9px;text-align:right;border-bottom:1px solid #e6eded}td:first-child,th:first-child{text-align:left}tr:nth-child(even){background:#f6f9f9}h2{font-size:20px;margin:5px 0 12px}small{color:#52656e}summary{cursor:pointer;color:#105e64}svg{display:block;min-width:200px;width:100%;height:23px}footer{line-height:2}"""
    front="""<header><b>COMBAT · NNUE 03　/　L+</b><h1>固定容量，连续换两代续策</h1><p>Normal 主组 G₃ 相对 G₁ 平均省 0.203 HP，95% 区间跨零。两代对同轮重训均无明确优势。原生小组预指定 G₃a 多付 1.188 HP。</p></header>"""
    def table(headers,values):
        return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+k+'</th>' for k in headers.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(z)+'</td>' for z in v)+'</tr>' for v in values)+'</tbody></table></div>'
    items=['L','R','H','native']
    panels=''
    for j,(stage,room) in enumerate((s,r)for r in ['Normal','Weak']for s in items):
        native=stage=='native'
        def matches(v):return v.get('group',stage)==stage and v['room']==room
        title={'L':'主组','R':'独立复查','H':'现场子组','native':'原生 FULL'}[stage]+' · '+room
        style+=f'#r{j}:checked~#p{j}{{display:block}}'
        front+=f'<input type="radio" name="surface" id="r{j}" '+('checked' if not j else '')+f'><label for="r{j}">{title}</label>'
        pairs1=list(filter(matches,tab('NATIVE_PAIRS' if native else 'PAIRED')))
        scores1=list(filter(matches,tab('NATIVE_AVG' if native else 'AVERAGES')))
        n=pairs1[0]['n']
        sub='每入口一个原生世界，使用预定 a 链。' if native else ('同组前 8 条条件。' if stage=='H' else '每入口 16 条条件。')+'新学生展示三份单网的等权均值。'
        body=f'<section><h2>{title}　·　{n} 个供体</h2><p>{sub}正数表示右侧策略省血。竖线为零，横线为供体配对 95% 区间。</p>'
        extent=1.04*max(abs(float(q[k])) for q in pairs1 for k in ('lo','hi'))
        def pos(z):return round(150+140*float(z)/extent,2)
        def plot(v):
            col='#067766' if float(v['lo'])>0 else '#ad3c22' if float(v['hi'])<0 else '#536d86'
            x,y,mid=[pos(v[k]) for k in ('lo','hi','gain')]
            return f'<svg viewBox="0 0 300 23" aria-hidden="true"><path d="M150 0V23" stroke="#91a2a7"/><path d="M{x} 12H{y}" stroke="{col}" stroke-width="3"/><circle cx="{mid}" cy="12" r="5" fill="{col}"/></svg>'
        body+=table('左 → 右|减少 HP|95% 区间|← 多付　　0　　省血 →|改善 / 持平 / 退化',[[name(q['base'])+' → '+name(q['test']),num(q['gain']),'['+num(q['lo'])+', '+num(q['hi'])+']',plot(q),' / '.join(q[k] for k in ['better','tied','worse'])]for q in pairs1])
        body+='</section><section><h2>每场均值</h2>'+table('策略|实付 HP ↓|用药数|墙钟 ms|CPU ms|片段决策数',[[name(v['arm']),*[num(v[k]) for k in ('paid','drink','wall','cpu','decisions')]]for v in scores1 if native or v['arm'] in base_arms(stage)])+'</section>'
        if not native:
            m=base_arms(stage)
            panel=sorted(filter(matches,tab('DONORS')),key=lambda q:float(q['G1'])-float(q['G3']))
            body+='<section><details><summary>逐入口查看，按 G₃ 相对 G₁ 从退化到改善排序</summary>'+table('入口|遭遇|省血|'+'|'.join(map(name,m)),[[v['rank'],escape(v['enemy']),num(float(v['G1'])-float(v['G3'])),*[num(v[k]) for k in m]] for v in panel])+'</details></section>'
        else:
            body+='<section><h2>逐场还原</h2>'
            for r in tab('ROSTER'):
                if r['native']=='1' and r['room']==room:
                    body+='<details><summary>'+r['rank']+'　'+escape(r['enemy'])+'</summary>'
                    for v in tab('ACTIONS'):
                        if v['rank']==r['rank']:body+='<p><b>'+name(v['arm'])+' · '+v['paid']+' HP</b>　'+escape(v['actions'])+'</p>'
                    body+='</details>'
            body+='</section>'
        panels+=f'<div class="panel" id="p{j}">'+body+'</div>'
    html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NNUE-3 | 战斗策略迭代</title><style>'+style+'</style><main>'+front+panels+'<footer>本地开发研究　·　<a href="REPORT.md">主报告</a>　<a href="METHOD.md">方法</a>　<a href="CASES.csv">首段复价</a>　<a href="WEIGHTS.csv">冻结模型</a></footer></main></html>'
    save(DOC/'INDEX.html',html.encode())
if __name__=='__main__':generate()
