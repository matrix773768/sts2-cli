"""Reader tables, charts and cross-totals from the sealed measurements. No model code."""
from local import *
import html
M=NN+SYM
NAMES=['接口','事实归约','属性组合','边际与最低力量','组合与顺序','抽牌']
TAG=['L2 末','L3 初','L3 末','L4 末','L5 末']
H=['普通','实体','属性新组合','联合','规模','护甲封顶']
@lru_cache(None)
def load(k):return readtab(k)
def pick(k,m=None,**fields):
 w={x:str(y)for x,y in fields.items()}
 return [r for r in load(k)if (not m or r['arm']==m)and all(r.get(a)==b for a,b in w.items())]
def one(k,m=None,**fields):
 a=pick(k,m,**fields)
 assert len(a)==1,(k,m,fields,len(a))
 return a[0]
def pct(r):return '—' if not int(r['n'])else ('%.2f'%(100*int(r['hit'])/int(r['n']))).rstrip('0').rstrip('.')
def fmt(x):return '—'if str(x)=='NA'else str(x)
def tab(h,xx):
 def row(z):
  z=list(z);assert len(z)==len(h)
  return '| '+' | '.join(map(str,z))+' |'
 return '\n'.join([row(h),row(['---']+['---:']*(len(h)-1))]+[row(t)for t in xx])+'\n'
def dose(m,l):return TRAIN[l]if m in SYM else STEPS[l]
def curve_fig():
 colors={'DH':'#18638d','DV':'#9250a1','B0':'#c84b26','BF':'#957133','BC':'#4f6084','BS':'#008066','T':'#4c5662'}
 def draw(section,methods,caption,labels,series,size):
  width=1200;height=126+size*len(methods)
  f=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{caption}"><title>{caption}</title><rect width="100%" height="100%" fill="#ffffff"/><g font-family="Segoe UI,Microsoft YaHei,sans-serif" fill="#142e41">']
  def label(x,y,t,n=15,anchor='start',fill='#21394c',weight=400):f.append(f'<text x="{x}" y="{y}" font-size="{n}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{html.escape(str(t))}</text>')
  label(23,32,caption,22,weight=700)
  m=len(labels);unit=1080/m
  for i,t in enumerate(labels):
   left=100+i*unit
   label(left+unit/2,67,t,17,'middle',weight=600)
  for j,mode in enumerate(methods):
   col=colors[mode];top=80+j*size;bottom=top+size-32
   label(22,top+size/2,mode,21,fill=col,weight=700)
   for i,t in enumerate(labels):
    x=106+i*unit
    f.append(f'<rect x="{x}" y="{top}" width="{unit-12}" height="{bottom-top}" fill="#f1f5f7"/>')
    f.append(f'<path stroke="#d8e1e6" d="M{x} {(top+bottom)/2}h{unit-12}"/>')
    values=series(mode,i)
    coords=[(round(x+9+k*(unit-30)/(len(values)-1),2),round(bottom-y*(bottom-top),2))for k,y in enumerate(values)]
    points=' '.join(f'{a},{b}'for a,b in coords)
    f.append(f'<polyline stroke="{col}" stroke-width="2.7" fill="none" points="{points}"/>')
    for (a,b),v in zip(coords,values):f.append(f'<circle cx="{a}" cy="{b}" r="2.65" fill="{col}"><title>{v:.3%}</title></circle>')
    if m==6:
     label(x+unit/2,bottom+20,f'{values[0]:.1%} → {values[-1]:.1%}',14,'middle',col)
    else:
     scale=TAG if i==0 else BUDGET
     for (a,b),name,v in zip(coords,scale,values):
      label(a,bottom+19,name,12,'middle')
      label(a,b+16 if v>=.5 else b-6,f'{v:.1%}',12,'middle',col,600)
  end={'neural':'神经网络每 256 步一点。L0 至 L4 为 0–1024 步，L5 为 0–8192 步。','symbol':'本课完整示范数依次为 0、1、4、16、32、96、256、1024、全量。横轴按观测点等距。','primary':'每格纵轴为 0–100%，中线为 50%。L3 初为 256 条或 256 步。所有折线绑定同一批祖先。'}[section]
  label(22,height-13,end,15)
  f.append('</g></svg>')
  put('figures/'+section+'.svg','\n'.join(f)+'\n')
 def lesson(m,l):return [float(r['rate'])for r in pick('learning',m,level=l)]
 names=['L'+str(i)+' '+s for i,s in enumerate(NAMES)]
 draw('neural',NN,'开发准确率   /   冻结神经控制器 · 0–100%',names,lesson,120)
 draw('symbol',SYM,'开发准确率   /   五种离散归纳 · 0–100%',names,lesson,120)
 draw('primary',M,'新世界四答全对率   /   固定 2,048 组 × 7 个身份',['A    跨课保留 · K64','B    课末读取预算 K'],lambda m,i:[float(r['rate'])for r in pick('curves' if i==0 else 'budgets',m) if r.get('budget')!='twin'],112)
def course():
 doc=['# 逐级读数与剂量','[回到报告](REPORT.md) · [完整读数](tables/points.csv) · [分层](tables/slices.csv) · [每种子](tables/by-seed.csv)',
 '下表百分数以当行全部题次为分母。每级开发 8,192 个独立根乘 7，回溯使用另一份独立 retro 库的前 128 行乘 7，两者分开统计。空格以破折号表示无题。课前、课末及末课后的分数均按该时点的真实提交计算。']
 append=doc.append
 append('## 课程图')
 append('![冻结神经控制器](figures/neural.svg)')
 append('![离散归纳](figures/symbol.svg)')
 append('每格下方给出课前与课末，纵轴 0–100%，中线 50%。末点完整示范量从 L0 至 L5 依次为 16,384、24,576、32,768、24,576、16,384、16,384。横轴是测量次序，臂间不作等成本解释。')
 append('### 原开发门槛')
 append('每格依次列首达、首次连续两点命中时的第二点、从此保持到课末的起点。末点才达线仅代表单点。神经臂用每 256 步原日志加本轮入口，符号臂用固定剂量。每个点须同时过总准确率和最弱目标词门槛。')
 append(tab(['门槛']+list(M),([f'L{l} ≥ {GATE[l]:.1%}']+[' / '.join(fmt(r[t])for t in ('first','two','through_end'))for m in M for r in [one('gates',m,level=l)]]for l in range(5))))
 append('逐目标线比总线低 2 个百分点。L5 无门槛。见 [开发曲线](tables/learning.csv) 和 [门槛](tables/gates.csv)。原神经控制器实际停止在前五级每级 1,024 步、L5 共 8,192 步。')
 append('### 首条有效示范后的新目标')
 append('按种子各自第一次遇到该目标的精确前缀测整项开发分数，含对同一个目标词尚未示范的归约。剂量列为七个前缀长度，先出现的其他目标也在前缀内。单语境高分可以来自直接复述。')
 lines=[]
 for g in list(range(15))+[18]:
  d=pick('first',g=g);assert len(d)==7
  def line(m):
   z=pick('first-demo',m,g=g);assert len(z)==7
   return pct({k:sum(int(v[k])for v in z)for k in ('n','hit')})
  lines.append([f'L{d[0]["level"]} g{g}',', '.join(v['n']for v in d)]+[line(m)for m in SYM])
 append(tab(['新词','首次出现位置']+list(SYM),lines))
 append('神经网络只保存离散快照。从未把神经 256 步当作一条完整示范。[示范位置与原行号](tables/first.csv) · [逐种子读数](tables/first-demo.csv)')
 append('## 首次接触的组成')
 def piece(panel,part,m,l,n):
  return one('slices',m,panel=panel,part=part,level=l,dose=n,budget=64,input='clean')
 for group,name in [('dev','开发'),('retro','回溯')]:
  v=[]
  for l in range(6):
   for part,tag in [('all','全级'),('old','旧签名'),('recombined','旧词新组合'),('new','新词')]:
    rr=[piece(group+str(l),part,m,l,0) if part!='all'else one('points',m,panel=group+str(l),level=l,dose=0)for m in M]
    v.append([f'L{l} {tag}',rr[0]['n']]+list(map(pct,rr)))
  append('### '+name)
  append(tab(['课前','题次']+list(M),v))
 append('## 分项能力')
 append('每格为课前 / 课末准确率，回溯表另加学完 L5 后的准确率。g0–4 依次为 amount、ACT、RESPOND、cost、level。r0–6 为单体、最大、最小、和、达标计数、存在、均值。g9 的 o0 为逐项差再最大，o1 为两次最大之差。')
 for l in range(6):
  append(f'### L{l} {NAMES[l]}')
  for zone in ['dev','retro']:
   panel=zone+str(l)
   parts=[r['part']for r in pick('slices','DV',panel=panel,level=l,dose=0) if r['part']not in ('old','recombined','new')and (not r['part'].startswith('g')or l in (1,2,3))]
   v=[]
   for part in parts:
    def row(m):
     z=[piece(panel,part,m,l,u)for u in (0,dose(m,l))]
     if zone=='retro':z.append(piece(panel,part,m,5,dose(m,5)))
     return ' / '.join(map(pct,z))
    title=part
    if part.startswith('sig_'):
     _,g,r,o,d,f=part.split('_')
     title=f'g{g} r{r}'+(f' o{o}'if g=='9'else '')
    title=title.replace('order_matters','g12 顺序改变值').replace('exact_numeric','三个精确字段').replace('_fraction',' 非整数').replace('_infeasible',' 无解').replace('_other_int',' 其他整数').replace('_one',' 恰为 1').replace('_zero',' 恰为 0')
    v.append([title,piece(panel,part,'DH',l,0)['n']]+[row(m)for m in M])
   append(tab(['开发' if zone=='dev'else '回溯','题次']+list(M),v))
 append('### L2 未练极值')
 append('独立主面板。单题准确率，分母包含应变与不变两侧。各系统的五点四答率另见[主报告](REPORT.md)。')
 v=[]
 for r in pick('slices','DH',panel='primary',level=5,budget=64,input='clean'):
  if r['part'].startswith('sig'):
   _,a,b,*_=r['part'].split('_')
   v.append([f'g{a} r{b}',r['n']]+[' / '.join(pct(piece('primary',r['part'],m,l,dose(m,l)))for l in [2,5])for m in M])
 append(tab(['L2 末 / L5 末','题次']+list(M),v))
 put('COURSE.md','\n\n'.join(doc)+'\n')
def cost():
 doc=['# 计算账本与路径','[报告](REPORT.md) · [工具](tables/tool-work.csv) · [多轴路径](tables/routes.csv) · [训练](tables/training.csv) · [全量账本](tables/functions.csv)',
 '完整程序与单步抽取的成本单位不同。以下训练行是前缀加权复扫的等价体积。实际读取原行后按频数处理。推理对应逻辑题次，完全相同的符号操作表会共享物理执行，台账不把共享当作免查询。']
 a=doc.append
 a('## 拟合和调用')
 a(tab(['方法','常规前缀数','等价根次','等价操作次','拟合秒','L5 末状态字节','模板冲突','整签名存储','训练重建数'],([m,r['models'],r['prefix_volume'],r['ops_volume'],'%.3f'%float(r['seconds']),s['stored'],s['conflicts'],s['exceptions']if m!='T'else s['signatures'],s['reconstructed']]for m in SYM for r in [one('training-cost',m,group='standard')]for s in [pick('training',m,topic=5,dose=16384)[0]])))
 a('分母每个末模型 131,072 个训练根。冲突数为一个上下文有多个压缩模板的格数，BS 按该方法自己的目标与归约格统计。整签名存储在 BC、BS、T 分别对应例外、单语境、整表。B0、BF 也可能在词典或字面模板存入整段。字节按可恢复 JSON。另有首次读出及高阶、开发补齐开销，详见[分项账本](tables/training-cost.csv)。')
 a('### 各级课末开发集的平均付费读取 / 平均程序步数')
 def ratios(m,l):
  z=one('points',m,panel='dev'+str(l),level=l,dose=dose(m,l))
  return ' / '.join('%.2f'%(int(z[k])/int(z['n']))for k in ['reads','steps'])
 a(tab(['级别']+list(M),([f'L{l}']+[ratios(m,l)for m in M]for l in range(6))))
 a('### 课末开发集上工具实际完成的工作')
 a('调用为全部 7 × 8,192 行合计。计划数按工具逐次累加，每次重复访问都计入。矩阵单位为原栈机对 sumSubset、precede、组内最大化各自追加的元素量，另加通用操作触碰的栈顶元素才是完整 elements。')
 lines=[]
 for m in M:
  for g in (11,12,13,14):
   z=[r for r in pick('tool-work',m,g=g,completed=1) if r['panel'].startswith('dev')]
   def total(k,op=None):return sum(int(r[k])for r in z if not op or r['op']==op)
   lines.append([m+' g'+str(g),*[total('calls',op)for op in ('sumSubset','precede','maxGroup')],total('plans'),total('matrix_units')])
 a(tab(['方法与词','sumSubset','precede','maxGroup','计划次','矩阵单位'],lines))
 a('## 课末主问题的成本与失败')
 a('单题分母 57,344。非法含错误焦点，超支已剔除无焦点的同码事件。漏读表示正确公式所需的某个实体字段至少漏一个。重复计算为同一条轨迹重复构造非叶表达式的次数。错归约看末端操作，错属性看末端归约的输入，限正常返回。各列可重叠，互斥标签见 [outcomes](tables/outcomes.csv)。')
 v=[]
 for m in M:
  r=one('errors',m,stage=4,budget=64,input='clean')
  v.append([m,*['%.2f'%(int(r[k])/57344)for k in ('paid','steps')],*[r[k]for k in ('again','repeat_steps','illegal','over','abstain','timeout','missing','wrong_attribute','wrong_reduction')]])
 a(tab(['方法','读取','步数','重复读取','重复计算','非法','超支','空提交','超时','漏读','属性','归约'],v))
 a('### 主问题实际提交与来源')
 a('签名和规范程序见过分别记 1。神经臂把抽过的签名和单步监督来源程序记为可见来源，未向它们提供完整操作串。程序相同只检查相邻两个读数的交换，未作完全代数等价判断。')
 a(tab(['方法','路径','签名','程序','题次','答对'],([m,z['path'],z['sig'],z['program'],z['n'],z['hit']]for m in M for z in pick('routes',m,panel='primary',level=5,budget=64,input='clean'))))
 a('### 学完 L5 的回溯样本中整题复用占比')
 z=[]
 for m in SYM:
  for l in range(6):
   t=pick('routes',m,panel='retro'+str(l),level=5,dose=16384)
   assert sum(int(x['n'])for x in t)==896
   z.append([m+' L'+str(l),*[sum(int(x['n']) for x in t if x['path']==p)for p in ('single-context','residual','table','factor','bound')],sum(int(x['n']) for x in t if x['program']=='1')])
 a(tab(['方法','单语境','例外','查表','分解','绑定','规范程序见过'],z))
 a('## 交换相同题面下的事实')
 a(tab(['方法','对子','题次','原答对','换后答对','数值或状态改变','丢失','新增'],([x['arm'],x['pair'],x['n'],x['score'],x['replaced'],x['flip'],x['lost'],x['gained']] for x in load('twins'))))
 a('换后仍按原世界计分。操作和费用也与原表中配对另一题的输出相同。应变对的最优数值本应跟着事实改变，不变对只要求最终答案稳定。')
 put('COST.md','\n\n'.join(doc)+'\n')
if __name__=='__main__':
 with job('reader'):
  curve_fig();course();cost()
