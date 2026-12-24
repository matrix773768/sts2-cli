"""Render fixed paired effects directly from the public estimates file."""
import math,json,sys
from pathlib import Path
def render(data):
 def find(key):
  return next(v for v in data['effects'] if v['group']==key and v['arm']=='Carry' and v['base']=='Width')
 labels=['逐局等权','第一幕  ·  弱怪','第一幕  ·  强怪','第一幕  ·  精英','第一幕  ·  Boss','第二幕  ·  弱怪','第二幕  ·  强怪','第二幕  ·  精英','第二幕  ·  Boss']
 r=[find('fight')]+[find('fight.cell.'+str(a)+'.'+b)for a in [1,2] for b in ['Weak','Normal','Elite','Boss']]
 def interval(i):return [r[i][s+('95'if i else'975')]for s in ('lo','hi')]
 span=max(abs(x)for j in range(len(r))for x in interval(j))
 step=next(i for i in [.05,.1,.2,.25,.5,1,2,2.5,5,10,20,50]if i*3>=span)
 x=lambda v:516+v/step*88
 bits=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1220 694" width="1220" height="694" role="img" aria-labelledby="ttl txt">',
  '<title id="ttl">跨回合搜索与加宽搜索的配对战损差</title><desc id="txt">正值表示跨回合搜索平均节省的 HP。按原始自然开局联合重抽。</desc>',
  '<rect width="1220" height="694" fill="#fbfcfd"/><g font-family="Segoe UI, Microsoft YaHei, Noto Sans CJK SC, sans-serif" fill="#182e43">']
 def text(x,y,v,size=18,align='start',weight=400,color='#182e43'):
  bits.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{align}" font-weight="{weight}" fill="{color}">{v}</text>')
 def line(a,y,b,t,col='#d9e2eb',w=1):
  bits.append(f'<path d="M {a} {y} L {b} {t}" fill="none" stroke="{col}" stroke-width="{w}"/>')
 text(40,48,'跨回合搜索每场能节省多少 HP？',30,weight=650)
 text(40,82,'加宽搜索的净战损 − 跨回合搜索的净战损　　正值表示 Carry 损失更少',19,color='#496378')
 text(40,130,'整战入口',17,weight=600);text(210,130,'场次',17,'end',600)
 text(834,130,'节省 HP',17,weight=600);text(926,130,'配对区间',17,weight=600);text(1180,130,'CPU 比',17,'end',600)
 levels=[173,233,281,329,377,441,489,537,585]
 bits.append('<rect x="22" y="146" width="1176" height="54" fill="#e3eef8" rx="6"/>')
 for j in range(-3,4):
  xx=x(j*step);line(xx,142,xx,607,'#71879b'if j==0 else'#d6e0e9',1.5 if j==0 else 1)
  text(xx,130,f'{j*step:g}',16,'middle')
 line(30,408,1190,408)
 for i,(row,title,y) in enumerate(zip(r,labels,levels)):
  col='#125675'if i==0 else'#277d79'
  l,h=interval(i);mid=row['hp']
  text(40,y+6,title,18,weight=650 if i==0 else 400)
  text(210,y+6,str(row['episodes']),18,'end')
  line(x(l),y,x(h),y,col,3)
  for t in [l,h]:line(x(t),y-6,x(t),y+6,col,2)
  bits.append(f'<circle cx="{x(mid)}" cy="{y}" r="6.5" fill="{col}" stroke="#fff" stroke-width="1.5"/>')
  text(834,y+6,f'{mid:+.2f}',19,weight=650,color=col)
  text(926,y+6,f'[{l:+.2f}, {h:+.2f}]',17)
  text(1180,y+6,f"{row['ratio']:.2f}×",18,'end')
 text(40,642,'按自然开局整簇配对重抽 10,000 次。首行为主比较的 97.5% 区间，各房型为探索性 95% 区间。',16,color='#496378')
 text(40,670,'排除供体末次败战。CPU 比为 Carry 除以 Width 的平均策略 CPU，预设匹配范围为 0.90 至 1.10。',16,color='#496378')
 return ''.join(bits+['</g></svg>'])
if __name__=='__main__':
 p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'docs/combat-deep-1'
 assert render(json.loads((p/'estimates.json').read_bytes())).encode()==(p/'effects.svg').read_bytes()
 print('verified effects.svg')
