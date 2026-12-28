"""Fixed scale paired intervals from the independently validated world table."""
from env4 import *
def plot():
    data={(r['old'],r['new']):r for r in tab('TEST-PAIRS.csv')if r['seed']=='both'}
    rows=[('E58','S'),('M50','S'),('Ftree','S'),('M0','D'),('Fd','D'),('G','D')]
    def x(v):return round(410+600*v,2)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="352" viewBox="0 0 880 352" role="img" aria-labelledby="heading detail">',
        '<title id="heading">普通战平均省血与世界配对 95% 区间</title>',
        '<desc id="detail">上三行比较搜索，下三行比较直评。所有区间跨零。E58 相对 S 的差值为正 0.095，区间上端 0.278。</desc>',
        '<rect width="880" height="352" rx="12" fill="#f8fafc"/>',
        '<g font-family="Segoe UI,Microsoft YaHei,sans-serif" font-size="14" fill="#18334b">']
    def label(a,b,t,style=''):out.append(f'<text x="{a}" y="{b}" {style}>{t}</text>')
    label(22,31,'普通战 · 旧方案减新方案（HP）','font-weight="700" font-size="18"')
    label(855,31,'128 个世界   /   两条训练链   /   95% 配对区间','text-anchor="end"')
    for n in [-.4,-.2,0,.2,.4]:
        col='#435769'if n==0 else '#d3dce5'
        out.append(f'<path d="M{x(n)} 60v244" stroke="{col}"/>')
        label(x(n),327,f'{n:g}','text-anchor="middle"')
    label(x(.3),56,'主目标 +0.30','text-anchor="middle" fill="#a34b18"')
    out.append(f'<path d="M{x(.3)} 62v36" stroke="#b94e21" stroke-dasharray="4 2" stroke-width="2"/>')
    out.append('<path d="M20 182H860" stroke="#d3dce5"/>')
    for i,(a,b)in enumerate(rows):
        y=80+39*i+(8 if i>2 else 0)
        r=data[a,b];v,l,h=[float(r[k])for k in ('gain','lo','hi')]
        col='#00675d'if i<3 else '#4755a1'
        label(24,y+5,f'{a} − {b}','font-weight="600"')
        out.append(f'<path d="M{x(l)} {y}H{x(h)} M{x(l)} {y-5}v10 M{x(h)} {y-5}v10" stroke="{col}" stroke-width="2"/>')
        out.append(f'<circle cx="{x(v)}" cy="{y}" r="5.5" fill="{col}" stroke="white"/>')
        label(856,y+5,f'{v:+.3f}  [{l:.3f}, {h:.3f}]','text-anchor="end" font-family="Consolas,monospace"')
    out.append('</g></svg>')
    save(DOC/'INTERVALS.svg',('\n'.join(out)+'\n').encode())
if __name__=='__main__':plot()
