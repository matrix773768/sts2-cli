"""Paired estimates in a common panel; both targets and their differing supports are explicit."""
from refbase import *
from html import escape
def render():
 curves=[getcsv(X/f'tables/B-common{h}.csv')for h in (1,2)]
 rows=[{v['model']:v for v in vals if v['group']=='all'}for vals in curves]
 org=next(k for k in rows[0]if k.startswith('B-XL'))
 names=[(org,'原 B-XL')]+[(f'R1.{n}.mean.last',f'R1　{n:,}')for n in (8192,16384,32768)]+[(f'R{i}.32768.mean.last',f'R{i}　32,768')for i in (2,3)]
 s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="770" viewBox="0 0 1200 770" role="img" aria-label="同一批第一幕菜单上两种评价终点的排序与相对正式动作的净胜"><rect width="1200" height="770" fill="#f6f8fc"/><g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif">']
 def text(x,y,label,size=16,color='#192e44',bold=400,align='start'):
  s.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{align}" fill="{color}" font-weight="{bold}">{escape(label)}</text>')
 def line(x1,y1,x2,y2,c='#dee4ed',w=1):s.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')
 text(40,48,'同一批 388 个第一幕菜单，终点如何影响选牌评价',29,bold=700)
 text(40,82,'冻结末步 · 三种子概率均值 · 线段为按祖先配对重抽的 95% 区间 · 原 B-XL 为单个历史权重',17,'#4a6076')
 for i,vals in enumerate(rows):
  y=106+310*i;ink=['#00766e','#3c57ac'][i]
  s.append(f'<rect x="26" y="{y}" width="1148" height="300" rx="14" fill="white"/>')
  text(46,y+34,['击破第一幕 Boss','通过两幕'][i],21,ink,700)
  text(242,y+34,'异果菜单等权排序',17,bold=600);text(690,y+34,'相对 L 的净胜率差（百分点）',17,bold=600)
  text(1060,y+34,'首选胜局',16,bold=600)
  text(46,y+63,['116 个异果菜单','166 个异果菜单'][i],15,'#617389')
  def rx(u):return 232+(u-.28)*575
  def dx(u):return 700+(u+.14)*1440
  for x in (30,40,50,60,70,80):
   j=rx(x/100);line(j,y+76,j,y+279,'#8d9caf'if x==50 else'#e8eff3');text(j,y+63,str(x)+'%',13,'#617389',align='middle')
  for x in (-12,-8,-4,0,4):
   j=dx(x/100);line(j,y+76,j,y+279,'#8d9caf'if x==0 else'#e8eff3');text(j,y+63,str(x),13,'#617389',align='middle')
  for k,(model,label)in enumerate(names):
   r=vals[model];h=y+94+34*k;c=ink if k else'#334155'
   text(46,h+5,label,16,c,600)
   for f,fun,x in [('rank_all',rx,564),('net',dx,972)]:
    u=float(r[f])/(388 if f=='net'else 1)
    a,b=map(lambda t:fun(float(r[f+t])),('_lo','_hi'))
    line(a,h,b,h,c,2);s.append(f'<circle cx="{fun(u)}" cy="{h}" r="5" fill="{c}"/>')
    text(x,h+5,f'{u*100:.2f}%'if f=='rank_all'else f'{u*100:+.2f}',16,c,600)
   text(1092,h+5,str(int(float(r['win']))),16,c,600,'middle')
 text(40,753,'R1 复用原版抽样及一幕监督。R2 只延长监督终点。R3 只将普通状态改为 XL 节点。每个动作沿用一次已有后缀。',16,'#485e74')
 put(X/'paired.svg',''.join(s)+'</g></svg>')
if __name__=='__main__':render()
