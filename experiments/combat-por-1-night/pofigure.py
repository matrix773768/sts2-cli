"""Static bilingual-compatible vector summary from the sealed tables. No network or fonts embedded."""
from pobase import *
from html import escape
def view():
 report=read(X/'results.json');p=report['paired'];t={r['arm']:r for r in report['timing']}
 a={r['arm']:r for r in report['results']if r['panel']=='natural'}
 fg='#172C39';gray='#48606C';muted='#D5E1DF';green='#006E62';amber='#AC491D';blue='#385886'
 b=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="718" viewBox="0 0 1120 718" role="img" aria-labelledby="title desc">',
 '<title id="title">两幕通过率与同入口终局生命差</title>',
 '<desc id="desc">Wide 与 L 相比，两幕多通过 151 局，平均每战多留 0.50 HP。固定第二幕 Boss 入口的区间跨零。</desc>',
 '<rect width="1120" height="718" fill="#FAFBF9"/>',
 '<g font-family="Microsoft YaHei, PingFang SC, Noto Sans CJK SC, Arial, sans-serif">']
 def text(x,y,s,size=15,c=fg,w=400,align='start'):
  b.append(f'<text x="{x}" y="{y}" fill="{c}" font-weight="{w}" font-size="{size}" text-anchor="{align}">{escape(s)}</text>')
 def line(x,y,a,z,c=muted,r=1):
  b.append(f'<path d="M{x:.2f} {y:.2f} L{a:.2f} {z:.2f}" fill="none" stroke="{c}" stroke-width="{r}"/>')
 def rect(x,y,width,height,color):
  b.append(f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height}" fill="{color}"/>')
 def dot(x,y,c):
  b.append(f'<circle cx="{x:.2f}" cy="{y}" r="6" fill="{c}" stroke="#FAFBF9" stroke-width="1.2"/>')
 def ci(f,y,mu,l,u,c):
  line(f(l),y,f(u),y,c,3);line(f(l),y-5,f(l),y+5,c,2);line(f(u),y-5,f(u),y+5,c,2);dot(f(mu),y,c)
 def grid(f,xs,y1,y2):
  for v in xs:
   line(f(v),y1,f(v),y2,gray if v==0 else muted,1.5 if v==0 else 1)
   text(f(v),y2+19,str(v),13,gray,400,'middle')
 rect(0,0,1120,6,green)
 text(38,48,'省去战斗 Actor 后，速度与两幕通过率如何变化',26,fg,700)
 text(38,78,'铁甲战士 A10 NoSL  /  6,144 个共同开局  /  以 L 为基准  /  研究策略',16,gray)
 text(38,124,'策略',16,fg,700);text(186,124,'两幕通过率',16,fg,700)
 text(329,124,'通过率差与 95% 区间（百分点）',16,fg,700);text(809,124,'含 FULL 与独立复核（局/秒）',16,fg,700)
 f=lambda v:420+v*83
 grid(f,[-1,0,1,2,3,4],140,296)
 for j,k in enumerate(['L','Line','Focus96','Wide']):
  y=161+j*40;c=[gray,blue,green,green][j]
  text(38,y+5,k,17,c,700);text(185,y+5,f"{100*a[k]['rate']:.2f}%",17)
  if k=='L':dot(f(0),y,gray);text(f(0)+15,y+5,'基准',14,gray)
  else:
   z=next(x for x in p if x['arm']==k and x['reference']=='L'and x['panel']=='natural')
   ci(f,y,100*z['allRate'],100*z['itt_lo'],100*z['itt_hi'],c)
   text(f(100*z['allRate']),y-10,f"{100*z['allRate']:+.2f}",13,c,700,'middle')
  rate=t[k]['fullRate']
  rect(812,y-6,81*rate,12,c);text(1072,y+5,f'{rate:.3f}',16,c,700,'end')
 text(38,347,'自然跑局保留未决和步数上限。Line 保留根与参考线的 Actor，Focus96 和 Wide 战斗内均为零调用。',15,gray)
 line(37,370,1080,370)
 text(38,406,'固定同一战斗入口后，收益集中在哪里',22,fg,700)
 text(38,434,'Wide 减 L，终局 HP 差含阵亡归零。1,536 个独立供体，19,148 对共同结算。',15,gray)
 text(38,472,'战斗类型',15,fg,700);text(218,472,'对数',15,fg,700)
 text(343,472,'平均终局 HP 差与 95% 区间',15,fg,700)
 text(851,472,'HP 差',15,fg,700);text(977,472,'净胜场',15,fg,700)
 g=lambda v:488+v*100
 grid(g,[-1,0,1,2,3],484,636)
 for i,(key,nm)in enumerate([('all','全部战斗'),('A2/ordinary','第二幕普通'),('A2/Elite','第二幕精英'),('A2/Boss','第二幕 Boss')]):
  z=next(x for x in p if x['arm']=='Wide'and x['reference']=='L'and x['panel']=='combat'and x['part']==key)
  y=505+i*38;c=green if z['hp']>0 else amber
  text(38,y+5,nm,16,fg,600 if i==0 else 400);text(218,y+5,f"{z['proved']:,}",16)
  ci(g,y,z['hp'],z['hp_lo'],z['hp_hi'],c);text(851,y+5,f"{z['hp']:+.2f}",16,c,700)
  text(977,y+5,f"{z['added']-z['lost']:+d}",16)
 text(38,694,'区间按原始开局重抽 9,999 次。房间拆分用于解释，完整两幕与同入口续战使用两组独立祖先。',14,gray)
 b.append('</g></svg>')
 return chr(10).join(b)+chr(10)
if __name__=='__main__':
 import xml.etree.ElementTree as parser
 data=view();assert parser.fromstring(data).attrib['width']=='1120'
 if ARC:assert data==(X/'overview.svg').read_text('utf8')
 else:put(X/'overview.svg',data)
 print('figure',sha(data.encode()))
