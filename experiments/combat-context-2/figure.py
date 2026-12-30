"""Render cost and effect at the registered, actually executed budgets."""
from secondread import table
from activeenv import export
import math
def figure():
    a=[]
    def rect(x,y,w,h,c):a.append(f'<rect x="{x}" y="{y}" width="{w:g}" height="{h}" fill="{c}" rx="3"/>')
    def label(x,y,text,size=15,c='#203043',anchor='start',weight=400):
        a.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}">{text}</text>')
    def line(x,y,z,w,c,sw=1):
        a.append(f'<line x1="{x:g}" y1="{y}" x2="{z:g}" y2="{w}" stroke="{c}" stroke-width="{sw}"/>')
    def point(x,y,c):
        a.append(f'<circle cx="{x:g}" cy="{y}" r="5" fill="{c}" stroke="white" stroke-width="1.2"/>')
    a.append('<svg width="1080" height="990" viewBox="0 0 1080 990" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="固定首段与原生整战的实测成本和收益"><g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif">')
    ink='#15273c';teal='#00776d';red='#b04226';gray='#546376';warm='#fff1d9';blue='#446298'
    rect(0,0,1080,990,'#f7f8fa')
    label(36,45,'把下一份时间用在哪里',26,ink,weight=700)
    label(36,74,'按实测时长排序。竖线为零差，右侧表示改善。上、下两组的收益单位不同。',16,gray)
    names={'same':'原 H 调度','joint4':'联合 ×4','mass4':'概率 ×4','open4':'重开 ×4','more':'同类加量','floor':'最低档','reduced':'低预算',
           'rank':'独立复价 48','rank:16':'独立复价 16','P':'W-safe 192','T':'TREE-10','b7':'b7','fix':'T 定点纠错','extend':'T 追加 8 对'}
    def panel(y,title,rows,unit,desc):
        rect(24,y,1032,403,'#ffffff');label(44,y+32,title,19,ink,weight=700)
        label(44,y+60,'方法',14,gray);label(232,y+60,unit,14,gray);label(598,y+60,desc,14,gray)
        span=max(.01,max(abs(b)for m,t,a,b,c in rows),max(abs(c)for m,t,a,b,c in rows))
        upper=max(t for m,t,a,b,c in rows)
        px=lambda v:790+166*v/span
        for i,(m,t,v,lo,hi)in enumerate(sorted(rows,key=lambda x:x[1])):
            cy=y+86+i*35
            if m in ('joint4','fix'):rect(36,cy-15,1008,31,warm)
            line(790,cy-17,790,cy+18,'#b2c0ce')
            label(44,cy+5,names[m],15,ink)
            rect(232,cy-6,t/upper*260,12,teal if m in ('joint4','fix')else blue)
            label(561,cy+5,f'{t:.1f}'if unit.startswith('毫')else f'{t:.2f}',15,ink,'end')
            c=teal if v>0 else red if v<0 else gray
            line(px(lo),cy,px(hi),cy,c,2);point(px(v),cy,c)
            label(1030,cy+5,f'{v:+.3f}',15,c,'end',600)
    pilot=[(x['method'],*[float(x[k])for k in ('two_way','mean','lo','hi')])for x in table('RESULTS')if x['study']=='trial'and x['two_way']]
    panel(99,'01    76 个决策根   /   强制首段后由 b7 续战',pilot,'毫秒 / 根','相对原 H 的 ΔU 及供体整簇 95% 区间')
    native=[(x['method'],float(x['mean_s']),*([float(x['gain'])]*3))for x in table('ROOMS')if x['batch']=='review'and x['cell']=='all'and x['method']!='pair']
    panel(519,'02    42 场实战   /   各策略持续重搜',native,'秒 / 场','相对 TREE-10 的结算 HP 差，描述性均值')
    label(36,960,'时钟取交错与反序两次平均。逐场速度上限按同一轮的 W-safe@192 单独核验。',15,gray)
    a.append('</g></svg>')
    export('TRADEOFF.svg',('\n'.join(a)+'\n').encode('utf8'))
if __name__=='__main__':figure()
