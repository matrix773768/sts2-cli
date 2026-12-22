"""Vector figures from sealed table rows. No chart dependencies."""
from common import *
from html import escape
def figure(name,title,sub,panes,foot):
 rows=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="524" viewBox="0 0 1120 524" role="img"><title>{escape(title)}</title>',
 '<rect width="1120" height="524" rx="12" fill="#f6f7f9"/><g font-family="Microsoft YaHei, PingFang SC, sans-serif">']
 def txt(x,y,s,n=15,col='#1e3046',anchor='start',weight=400):
  rows.append(f'<text x="{x}" y="{y}" fill="{col}" font-size="{n}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')
 def line(a,b,c,d,color,width,dash=''):
  rows.append(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash or "none"}"/>')
 txt(36,43,title,25,weight=700);txt(36,73,sub,16,'#4d6176')
 for j,(heading,labels,curves,ticks)in enumerate(panes):
  start=24+546*j;x0=start+69;x1=start+484
  rows.append(f'<rect x="{start}" y="96" width="526" height="356" rx="10" fill="white"/>')
  txt(start+20,128,heading,18,weight=700)
  xx=lambda i:round(x0+(x1-x0)*i/(len(labels)-1),2)
  yy=lambda z:round(403-(z-ticks[0])/(ticks[-1]-ticks[0])*206,2)
  for a in ticks:
   txt(x0-11,yy(a)+5,f'{a:g}%',14,'#516376','end');line(x0,yy(a),x1,yy(a),'#dfe7ef',1)
  for i,s in enumerate(labels):txt(xx(i),431,s,14,'#516376','middle')
  cursor=start+21
  for ix,(label,col,points)in enumerate(curves):
   dash=['','8 4','3 3'][ix]
   line(cursor,160,cursor+23,160,col,3,dash);txt(cursor+31,165,label,14,col,weight=600)
   cursor+=max(126,46+len(label)*14)
   for i,v in enumerate(points):
    assert ticks[0]<=v<=ticks[-1]
    if i:line(xx(i-1),yy(points[i-1]),xx(i),yy(v),col,3,dash)
    rows.append(f'<circle cx="{xx(i)}" cy="{yy(v)}" r="4.5" fill="{col}" stroke="white" stroke-width="1.1"/>')
 txt(35,492,foot,15,'#455b71');rows.append('</g></svg>')
 put(X/'figures'/(name+'.svg'),'\n'.join(rows)+'\n')
def draw():
 blue='#1556a0';orange='#b84220';green='#006d5c';k=['K8','K32','K128','K512']
 def r(p,m,l='all'):
  return [float(z['rate'])*100 for z in readtab('rates')if z['panel']==p and z['arm']==m and z['layer']==l]
 def training(m):return [float(x['rate'])*100 for x in readtab('learning')if x['arm']==m]
 figure('allocation','逐题分配把收益集中在预算最紧的区间','左图为开发集，纵轴局部放大。右图为独立标准验收，三类新题等权。',[
  ('开发 K32 解题率',['24 棵','48 棵','72 棵'],[('有反馈 A',blue,training('A')),('预排 S',orange,training('S'))],[56.5,57,57.5,58,58.5]),
  ('标准验收解题率',k,[('有反馈 A',blue,r('standard','A')),('轮换 R',orange,r('standard','R')),('网络 N',green,r('standard','N'))],[0,25,50,75,100])],
  '横轴为离散测点。A 对 R 的优势从 K8 的 20.25 个百分点缩小至 K512 的 2.05 个百分点。区间见配对表。')
 figure('transfer','二级片段换了用途，也可能挤掉新解','32 个独立环境，每个环境 96 道保留三列式的题、32 道局部变化题。图中各线均为解题率。',[
  ('固定 3 比 1 混合',k,[('真实二级',blue,r('B','true')),('仅一级',orange,r('B','one')),('随机二级',green,r('B','random'))],[0,20,40,60,80]),
  ('同一真实二级库，分层观察',k,[('保留内部运算',blue,r('B','true','1')),('改变内部运算',orange,r('B','true','0'))],[0,20,40,60,80])],
  '左图两条主曲线在 K512 反转，差值的 95% 区间跨零。右图中改变内部运算的题到 K512 仍只解出 3.42%。')
if __name__=='__main__':draw()
