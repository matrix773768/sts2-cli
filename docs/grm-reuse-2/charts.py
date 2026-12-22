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
   txt(x0-11,yy(a)+5,f'{a:g}'+(' pp'if name=='growth'else '%'),14,'#516376','end');line(x0,yy(a),x1,yy(a),'#dfe7ef',1)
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
 blue='#1357aa';red='#b34021';green='#087566'
 ks=['K8','K32','K128']
 def rate(a,b):return [float(t['rate'])*100 for t in readtab('rates')if t['arm']==a and t['stratum']==b]
 def lines(g):
  return [('三路 E',blue,rate('E',g)),('轮换 R',green,rate('R',g)),('关闭改写 D',red,rate('D',g))]
 figure('budgets','同样验证次数下，局部改写帮助了两类变化','独立验收 96 个环境。两层各 6,144 题，七个训练身份等权。纵轴为独立解题率。',[
  ('M   改一个内部运算',ks,lines('M'),[0,15,30,45,60]),('V   更换变量绑定',ks,lines('V'),[0,15,30,45,60])],
  '同一轨迹截取三个前缀。R 沿用 E 的队内次序。E 与 D 比较衡量开启改写通道的整体效果。')
 figure('limits','保住原式收益，陌生题的优势止于小预算','两个面板的纵轴量程不同。主验收只在 K32 设保护阈值。',[
  ('I   原三列式换用途',ks,[('三路 E',blue,rate('E','I')),('关闭改写 D',green,rate('D','I')),('旧加分 H',red,rate('H','I'))],[0,20,40,60,80]),
  ('U   无直接可用片段',ks,[('三路 E',blue,rate('E','U')),('一级 B',red,rate('B','U'))],[0,5,10,15,20])],
  '在 K128，U 层 E 比 B 少解 3.03 个百分点。这里的代价需要在增加预算时单独核对。')
 def dev(a):return [100*float(r['rate'])for r in readtab('learning')if r['arm']==a]
 def active(a):return [100*float(r['rate'])for r in readtab('active')if r['stratum']=='IMVU'and r['method']==a]
 figure('learning','训练阶段与主动观测分别改变了什么','左图为开发集 K32，右图为独立的 512 道四行起步题。横轴均为离散测点。',[
  ('开发集解题率',['32 棵','64 棵','96 棵'],[('三路 E',blue,dev('E')),('关闭改写 D',red,dev('D'))],[20,25,30,35,40,45]),
  ('主动观测解题率，按新增标签数',['0','1','2','4','8','12'],[('分歧选择',blue,active('disagreement')),('均匀随机',red,active('random'))],[5,5.5,6,6.5,7])],
  '右图放大纵轴。34 道含可用解的题中，分歧法用一次新观测全部解出。其它 478 题受限于最初的候选集合。')
 def gain(g,flag):return [float(x['pp']) for x in readtab('stream')if x['stage']!='later'and x['layer']==g and x['latent']==flag and x['k']=='32']
 steps=list(map(str,range(13)))
 figure('growth','新增证据有助于新知识迁移，也挤占了旧知识','按已追加的教学块数，观察更新相对冻结的 K32 解题率差。每一阶段重新抽题，单位为百分点。',[
  ('四类新题的总差',steps,[('全部题',blue,gain('IMVU','all'))],[-5,0,5,10]),
  ('修改与换绑，按来源划分',steps,[('潜在来源',green,gain('MV','1')),('初始来源',red,gain('MV','0'))],[-15,-5,5,15,25,35])],
  '每个环境每块 16 道教学。两系统共享同一冻结网络和调度器。各阶段曲线只描述样本变化。')
if __name__=='__main__':draw()
