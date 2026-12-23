"""Portable case reader. Index 0..127 identifies a paired condition inside each separate panel."""
from recount2 import *
from html import escape
import xml.etree.ElementTree as ET
def verify_cases(cases,position=None):
 alt=readtable('stack-actions')
 roots=readtable('case-worlds')
 keys=set()
 for case in cases:
  seed=case['seed'];state=case['public']
  print(seed,case['step'],state['floor'],state['boss'],state['hp'],case['menu'],case['formal'])
  print('Deck',' '.join(c['kind']+'+'*c['level']for c in state['deck']))
  print('Relics',state['relics'],'Potions',state['potions'])
  for panel,d in case['panels'].items():
   assert len(d['keys'])==128
   for k,b in d['keys']:
    assert k not in keys and 0<=int(b)<2**64
    keys.add(k)
   win=d['win']
   if panel=='stack':
    assert win=={v['action']:v['signs']for v in alt if v['seed']==seed}
   else:
    r,=[x for x in roots if x['seed']==seed and x['seq']=='928']
    assert r['raw_signs']==''.join('d-+w'[int(a)*2+int(b)]for a,b in zip(win['t'],win['a'],strict=True))
   if position is not None:
    print(panel,position,d['keys'][position],d['fights']['path'])
    for name,z in win.items():
     print(name,'won',z[position],'HP',d['final_hp'][name][position],'row',d['position'][name][position])
   for k in (['0','t','u']if panel=='stack'else ['']):
    a,b=win[k+'t'],win[k+'a']
    print(panel,k,'T / skip',a.count('1'),b.count('1'),'gain_pp',round((a.count('1')-b.count('1'))*100/128,2))
 assert len(keys)==512
def draw(cases):
 title='同一副牌预先加一张，战栗还值得拿吗？'
 lines=['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="724" viewBox="0 0 1160 724" role="img" aria-label="'+title+'">',
 '<title>'+title+'</title><desc>每行 128 个随机条件，固定世界、Boss、血量及药水。两世界分别用新键。</desc>',
 '<rect width="1160" height="724" rx="16" fill="#f6f8fa"/>',
 '<style>text{font-family:"Segoe UI","Microsoft YaHei","Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}</style>']
 def label(x,y,s,size=16,col='#173149',weight=450,anchor='start'):
  lines.append(f'<text x="{x}" y="{y}" fill="{col}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
 colors=['#dce4e9','#c54c19','#00816b','#59738d']
 desc=['两边都败','仅跳过赢','仅战栗赢','两边都赢']
 label(32,44,title,26,weight=700)
 label(33,78,'固定奖励序列  /  直接打本幕公开 Boss  /  每行 128 键',16,'#486178')
 for x,i in zip((640,767,897,1023),(2,1,3,0)):
  lines.append(f'<rect x="{x}" y="64" width="14" height="14" rx="3" fill="{colors[i]}"/>')
  label(x+21,77,desc[i],15)
 for x,t,anchor in [(34,'上一步','start'),(210,'战栗和跳过在同一条件下的胜负','start'),(863,'胜数对比','end'),(1003,'胜率差','end'),(1125,'B-XL 分差','end')]:
  label(x,123,t,15,'#445e72',600,anchor)
 for j,case in enumerate(cases):
  y=140+256*j;p=case['public'];w=case['panels']['stack']['win']
  lines.append(f'<rect x="21" y="{y}" width="1118" height="40" rx="4" fill="#e1ecf2"/>')
  label(34,y+26,('甲','乙')[j]+'   '+case['seed']+'    /    '+p['boss']+'    /    '+str(p['hp'])+' HP    /    原有战栗 '+str(j)+' 张',17,weight=650)
  for i,k in enumerate('0tu'):
   yy=y+76+66*i
   label(34,yy+6,['跳过','拿战栗','拿 '+case['U']][i],16,weight=650 if i==1 else 450)
   a=w[k+'t'];b=w[k+'a'];good=a.count('1');other=b.count('1')
   label(863,yy+6,f'{good} / {other}',18,anchor='end')
   pct=100*(good-other)/128
   label(1003,yy+6,format(pct,'+.2f').replace('-','−')+' pp',17,colors[2 if pct>0 else 1],700,'end')
   label(1125,yy+6,format(case['scores'][k],'+.4f').replace('-','−'),17,anchor='end')
   for n,(u,v)in enumerate(zip(a,b,strict=True)):
    c=int(u)*2+int(v);l=n%32;xx=210+l*17+6*(l//8);top=yy-22+11*(n//32)
    lines.append(f'<rect x="{xx}" y="{top}" width="15" height="9" rx="1.5" fill="{colors[c]}"><title>#{n} {desc[c]}</title></rect>')
 label(33,672,'每行从左上按行编号 0 至 127。每个世界内三行的相同位置共用随机条件。两个世界的条件不同。',15,'#445e72')
 label(33,699,'胜数顺序为战栗 / 跳过。pp 表示百分点。B-XL 为正式 logit 差，正值偏好战栗。图中未模拟途中的成长与消耗。',15,'#445e72')
 data='\n'.join([*lines,'</svg>']);ET.fromstring(data)
 return data.encode('utf8')
if __name__=='__main__':
 assert __debug__
 if arch:verify(False)
 cases=read(docs/'case928.json')
 n=int(sys.argv[1])if len(sys.argv)>1 else None
 assert n is None or 0<=n<128
 verify_cases(cases,n)
 p=docs/'case928.svg';v=draw(cases)
 if not arch and not p.exists():
  from base2 import put
  put(p,v)
 assert p.read_bytes()==v
