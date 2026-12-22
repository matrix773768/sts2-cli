"""Deterministic SVG plots with common scales within each panel and data-bearing tooltips."""
from base import *
from html import escape
COL={'F':'#267a72','G':'#244db8','D':'#c2472d','E':'#706177','R':'#2847af','I':'#077560','M':'#bd5420'}
def average(s,field,**filter0):
 yy=[float(r[field])for r in s if all(r[key]==str(v)for key,v in filter0.items())]
 assert yy,filter0
 return sum(yy)/len(yy)
def panel(name,title,note,labels,lines,foot,per=False,low0=False):
 rows=[f'<svg xmlns="http://www.w3.org/2000/svg" role="img" width="1140" height="534" viewBox="0 0 1140 534"><title>{escape(title)}</title>',
 '<rect width="1140" height="534" fill="#f4f7fa" rx="14"/><g font-family="Microsoft YaHei UI, Microsoft YaHei, Noto Sans CJK SC, sans-serif">']
 def txt(x,y,s,sz=15,color='#1c2d44',anchor='start',weight='400'):
  rows.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{sz}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
 def bar(a,b,c,d,color,width=1,style='none'):
  rows.append(f'<line x1="{a}" x2="{c}" y1="{b}" y2="{d}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{style}"/>')
 txt(32,41,title,25,weight=700);txt(33,74,note,16,'#47596c')
 for j,(heading,curves)in enumerate(lines):
  start=24+555*j;left=start+75;right=start+502
  rows.append(f'<rect x="{start}" y="99" rx="10" width="536" height="370" fill="white"/>')
  txt(start+20,132,heading,18,weight=700)
  values=np.ravel([v for _,_,v in curves]);lo=min(values);hi=max(values)
  lo0=0 if low0 else max(0.,lo-.13*(hi-lo))
  scale=hi+.13*max(hi-lo,.02)
  inc=min(x for x in [.002,.005,.01,.02,.025,.04,.05,.1,.125,.15,.2,.25,.4,.5,1,2,3,4,5,10,15,20,25]if x>=(scale-lo0)/5)
  lower=math.floor(lo0/inc)*inc;upper=math.ceil(scale/inc)*inc
  xx=lambda i:round(left+i*(right-left)/(len(labels)-1),2)
  yy=lambda v:round(412-(v-lower)/(upper-lower)*206,2)
  for t in np.arange(lower,upper+.1*inc,inc):
   txt(left-12,yy(t)+5,f'{t:.3f}'.rstrip('0').rstrip('.')+('%'if per else ''),14,'#51647a','end')
   bar(left,yy(t),right,yy(t),'#d8e1e8')
  for i,s in enumerate(labels):txt(xx(i),442,s,14,'#51647a','middle')
  for k,(label,color,points)in enumerate(curves):
   origin=start+22+(495//len(curves))*k;dash=['none','6 4','3 3','10 3 3 3'][k]
   bar(origin,168,origin+22,168,color,3,dash);txt(origin+29,173,label,14,color,weight=600)
   for i,v in enumerate(points):
    assert lower<=v<=upper and 0<yy(v)<450
    if i:bar(xx(i-1),yy(points[i-1]),xx(i),yy(v),color,2.8,dash)
    tip=escape(f'{label} · {labels[i]} · {v:.4f}')
    rows.append(f'<circle cx="{xx(i)}" cy="{yy(v)}" r="4.4" stroke="white" stroke-width="1" fill="{color}"><title>{tip}</title></circle>')
 txt(34,505,foot,15,'#425874');rows.append('</g></svg>')
 put(X/'figures'/(name+'.svg'),'\n'.join(rows)+'\n')
def training():
 s=readtab('pretraining-curve')
 def pre(kind):
  return [(m+' '+('固定混合'if m=='F'else '渐进混合'),COL[m],[average(s,kind,arm=m,split='dev',phase=h,family='all')for h in range(9)])for m in 'FG']
 panel('learning','计算量相同，两种课程如何学习新问题','横轴为预训练进度，三身份平均。独立开发面板的每族题量相同，两个指标均越低越好。',[str(i*12.5).removesuffix('.0')+'%'for i in range(9)],
  [('单列干预方向 · Brier',pre('brier')),('联合交互 · 带符号对数绝对误差',pre('interaction_log_mae'))],
 '每段后只用课程监测集调整 G 的下一段比例。图中开发集单独保留，两臂均在固定终点迁移。')
 def course(j):
  y=[]
  for i,kind in enumerate(['基础','组合','条件']):
   v=[average(s,'mix'+str(i),arm='G',phase=k,split='monitor',family='all',**j)for k in range(9)]
   totals=average(s,'tasks',arm='G',phase=1,family='all',split='monitor')
   y.append((kind,['#224aa6','#07836e','#b84225'][i],list(100*np.diff(v)/totals)))
  return y
 panel('course','渐进课程的实际采样比例','横轴为连续的八个训练阶段，按实际任务数量计算。固定课程每段三族约各占三分之一。',list(range(1,9)),
  [('三身份平均',course({})),('首个身份 9461',course({'seed':9461}))],
  '左图先在身份内计算每段占比，再等权平均。课程差异同时包含题型总比例与呈现次序。',True,True)
 dev=readtab('development');plan=codecheck('plan')
 def line(s,g,x,col,key):
  return [(a,COL[a],[100*average(s,'rate',arm=a,layer=g,**{key:k})for k in x])for a in col]
 panel('target','从零新增经验到 1,024 道目标题','横轴为新增目标训练题数，按离散剂量展示开发集 K32 解题率。两图量程不同。',plan['doses'],
  [('M 与 V 等权',line(dev,'MV',plan['doses'],'GFDE','dose')),('四层等权',line(dev,'IMVU',plan['doses'],'GFDE','dose'))],
  'E 沿用父版权重。其余方法共享一个开发选定的残差强度，零剂量也包含父版与本环境教学。',True)
 s=readtab('rates')
 panel('transfer','独立五列验收 · 验证预算与解题率','每题同一候选序列，首个公开相容式立即提交，复验 128 行全对记一。横轴为完整验证上限。',['K8','K32','K128'],
  [('M 与 V 等权',line(s,'MV',K,'GFDE','k')),('U 陌生探索',line(s,'U',K,'GFDE','k'))],
  '三训练身份共享题面。K32 左图 G−D 是唯一主比较，其余为保护与解释性读数。',True)
def analysis():
 v=readtab('analysis')
 def behavior(g):
  return [(m,COL[m],[average(v,'brier',arm=m,mode='R',prefix=k,group=g)for k in PREFIX])for m in 'GF']
 panel('observations','观测数量与陌生函数的干预预测','横轴为同一随机观测序列的可见行数。模型全程冻结。纵轴为单列方向 Brier，越低越好。',list(PREFIX),
  [('全部独立分析题',behavior('all')),('留出结构 · 族 3',behavior('3'))],
  '每题八个独立背景，每个背景考两次单变量变化。留出结构的重合与退化另表报告。')
 def modes(arm):
  return [(m+' '+n,COL[m],[average(v,'brier',arm=arm,mode=m,prefix=k,group='all')for k in PREFIX])for m,n in zip('RIM',['随机','控制','混合'])]
 panel('modes','同样多的观测，如何组织实验','每道题使用同一函数、同一组查询。I 和 M 允许观测内的父关系，未标记对照另见数据表。',list(PREFIX),
  [('F 固定混合',modes('F')),('G 渐进混合',modes('G'))],
  '纵轴为方向 Brier，越低越好。横轴仅统计已见记录，生成后未使用的观测额外计费。')
if __name__=='__main__':training();analysis()
