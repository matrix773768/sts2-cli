"""Reproducible small multiples from published measurements, no rendering library."""
from pathlib import Path
from xml.sax.saxutils import escape
import csv,json
HERE=Path(__file__).resolve().parent
D=HERE.parents[1]/'docs'/HERE.name if HERE.parent.name=='experiments'else HERE
def svg(dev,ref):
 raw=['<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="718" viewBox="0 0 1260 718" role="img" aria-labelledby="title">',
   '<title id="title">开发面板，分列原生转移、历史候选并集近优召回、CPU 和终局 HP 差值</title>']
 def rect(x,y,w,h,c,r=0):
  assert w>=0
  raw.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h}" rx="{r}" fill="{c}"/>')
 def text(x,y,t,c='#19324b',size=18,bold=False,end=False):
  anchor='end'if end else 'start';weight=650 if bold else 400
  raw.append(f'<text font-family="Segoe UI, Microsoft YaHei, sans-serif" font-weight="{weight}" font-size="{size}" x="{x}" y="{y}" text-anchor="{anchor}" fill="{c}">{escape(t)}</text>')
 rect(0,0,1260,718,'#fafcfe')
 text(32,45,'开发面板    |    原生转移、近优召回和整战表现',size=28,bold=True)
 text(32,79,'开战首个决策点    402 个入口',size=18,bold=True)
 text(666,79,'固定入口整战    128 个供体，1,600 场 / 组',size=18,bold=True)
 rect(32,96,603,2,'#587696');rect(666,96,560,2,'#587696')
 starts=[145,395,666,945];widths=[146,150,160,176]
 for x,h in zip([32]+starts,['策略','原生步 / 根 ↓','近优召回率 ↑','CPU 毫秒 / 场 ↓','相对 P 的 HP 差 ↑']):
  text(x,128,h,'#486481',16,True)
 r={v['arm']:v for v in ref if v['ref']=='AP-union'}
 d={v['arm']:v for v in dev};y=170
 for j,k in enumerate(['P','W96','A96','W48','A48','W24','A24','W12','A12']):
  code=k[0]+'-'+k[1:]if k!='P'else 'P @192'
  color={'P':'#334d67','W':'#007973','A':'#ab4c15'}[k[0]]
  if j in (1,3,5,7):rect(20,y-29,1210,1,'#d5dfe7')
  if k=='A48':rect(20,y-21,1210,34,'#faebdd',4)
  text(32,y+3,code,color,19,True)
  x=d[k];v=r[k];metrics=[float(v['native'])/402,float(v['nearAll']),float(x['meanCPU'])*1000,float(x['hpD'])]
  for m,(a,b,value,cap)in enumerate(zip(starts,widths,metrics,[180,1,400,1.5])):
   rect(a,y-10,b,10,'#e4edf3',4)
   w=b*min(1,abs(value)/cap);rect(a+(b-w if m==3 and value<0 else 0),y-10,w,10,color,4)
   label=[f'{value:.1f}',f'{value:.1%}',f'{value:.1f}',f'{value:+.3f}'][m]
   text(a+b+80,y+1,label,color,17,True,True)
  y+=47
 rect(32,592,1195,1,'#b0c4d2')
 text(32,628,'W 直接缩预算     A 轻量筛选     数字为名义步数。保护升级计入实测开销。',size=17)
 text(32,660,'近优按历史并集最高 C 减本臂最高 C ≤ 0.5 HP。并集含 P@384，288 个有参考分的入口，缺分计未召回。',size=16)
 text(32,690,'右侧对每个供体先按战斗平均，再按供体等权。A-48 是未获提名后的固定诊断组。',size=16)
 raw.append('</svg>');return '\n'.join(raw)+'\n'
def main():
 v=svg(json.loads((D/'nominations.json').read_bytes()),list(csv.DictReader((D/'reference.csv').read_text('utf-8-sig').splitlines())))
 import xml.etree.ElementTree as ET
 ET.fromstring(v)
 f=D/'development.svg'
 if not f.exists()and D==HERE:
  with f.open('xb')as h:h.write(v.encode())
 assert f.read_bytes()==v.encode()
 print('verified',f.name)
if __name__=='__main__':main()
