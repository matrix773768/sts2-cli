"""Self-contained interval plots from the sealed CSV/JSON estimates. No fonts or files fetched."""
from base2 import *
from html import escape
import xml.etree.ElementTree as ET
def writefig(filename,title,subtitle,entries,ticks,footer):
 w=1120;h=198+len(entries)*51
 v=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">',
 f'<title>{escape(title)}</title><desc>{escape(subtitle)}</desc><rect width="100%" height="100%" rx="16" fill="#f6f8fa"/>',
 '<style>text{font-family:"Segoe UI","Microsoft YaHei","Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}</style>']
 def txt(x,y,s,size=17,tone='#1c354b',weight=400,anchor='start'):
  v.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{tone}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')
 def line(x1,y1,x2,y2,c,w):
  v.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')
 def x(t):return 330+484*(t-ticks[0])/(ticks[-1]-ticks[0])
 def pp(t):return ('+'if t>0 else '')+f'{t:.2f}'.replace('-','−')
 txt(34,43,title,26,weight=700);txt(34,75,subtitle,16,'#496277')
 txt(35,113,'比较范围',15,'#50677b',600)
 txt(1086,113,'百分点       [ 95% 区间 ]',15,'#50677b',600,'end')
 for i,e in enumerate(entries):
  if e[-1]:v.append(f'<rect x="20" y="{126+i*51}" width="1080" height="50" rx="5" fill="#e1edf3"/>')
 for y in ticks:
  t=x(y);txt(t,113,str(y).replace('-','−'),15,'#50677b',500,'middle')
  line(t,125,t,h-72,'#bfcfd9'if y else '#718ca1',1 if y else 2)
 for i,(label,u,l,r,bold)in enumerate(entries):
  y=151+i*51
  u,l,r=[100*float(a)for a in [u,l,r]];assert ticks[0]<=l<=u<=r<=ticks[-1]
  c='#006f65'if l>0 else '#a34218'if r<0 else '#456686'
  txt(35,y+6,label,17,weight=700 if bold else 450)
  line(x(l),y,x(r),y,c,3)
  for p in [l,r]:line(x(p),y-6,x(p),y+6,c,2)
  v.append(f'<circle cx="{x(u)}" cy="{y}" r="6" fill="{c}" stroke="#f6f8fa" stroke-width="1.5"/>')
  txt(912,y+6,pp(u),18,c,700,'end')
  txt(1085,y+6,f'[{pp(l)}, {pp(r)}]',16,'#314d64',450,'end')
 line(30,h-59,1090,h-59,'#cad6df',1)
 txt(35,h-26,footer,15,'#405c70')
 body='\n'.join([*v,'</svg>']);ET.fromstring(body);put(X/filename,body)
def mechanism():
 a=readtab('stack');entries=[]
 for card,n in [('StampedeCard','惊逃'),('Tremble','战栗')]:
  for k,t in [('gain0','首张对备选'),('gaint','第二张对备选'),('gainu','先拿另一张再选目标'),('0minusT','首张优势减第二张优势')]:
   z=next(r for r in a if r['measure']==k and r['card']==card)
   entries.append([n+'   '+t,z['mean'],z['lo'],z['hi'],k=='0minusT'])
 writefig('copies.svg','固定构筑时，先拿一张会改变下一次选牌的价值','当场挑战公开 Boss 的击破率差。正值有利于拿目标牌，加粗行衡量重复后优势下降多少。',entries,[-12,-8,-4,0,4,8,12,16],'惊逃 134 副，战栗 296 副。每副四键，按受体重采样。额外奖励为受控实验，未模拟两次奖励之间的地图。')
def policy():
 entries=[]
 for label,k in [('第二幕标准奖励一律跳过','skip2'),('仅用幕次、牌名与升级','constant'),('转幕稀有奖励分档','wide'),('保留重复与敌人修正','stable'),('只加分幕单卡修正','card'),('独立验收  ·  分幕单卡修正','confirm')]:
  d=read(X/(k+'-summary.json'))['clear2']
  entries.append([label,d['delta'],d['l'],d['h'],k=='confirm'])
 writefig('policy.svg','完整自然开局的两幕通过率变化','每行都与同开局的正式策略配对。上五行使用历史开发样本，底行为唯一独立验收。',entries,[-10,-8,-6,-4,-2,0,2,4,6],'不同开发行可以共享开局，不能合并。区间按双方结局已知的开局重采样，技术未决另报。')
if __name__=='__main__':
 with job():dict(copies=mechanism,policy=policy)[sys.argv[1]]()
