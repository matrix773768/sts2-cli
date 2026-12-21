"""Predetermined first examples. No training or model forward."""
from core import *
from analysis import group
def first(mask):
 pos=np.argwhere(mask.T)
 if not len(pos):return None
 i,j=pos[0]
 return int(i),int(j)
def readable(m,x):
 if x==m.MISSING:return '—'
 if x==m.INF:return '不可行'
 return str(int(x))if x==int(x)else str(m.unpack(x))
def story(m,row,z,k,j):
 q,w,y=row;ds=m.Batch([row]);v=m.VM(ds.q,ds.n,ds.hidden,64)
 ans=z['answer'][j,k];status=z['status'][j,k]
 facts=[];ops=z['ops'][j,k]
 for tt,step in enumerate(ops):
  if step<0:break
  assert not v.done[0]
  key=m.OPS[step];v.step(np.array([step],int),np.array([ans]),np.array([0.]))
  if tt>=16:v.error(np.flatnonzero((v.last==m.OP['think'])&(v.prev==v.last)&~v.done),10)
  top=v.st[0,v.sp[0]];values=[readable(m,t)for t in top if t!=m.MISSING]
  facts.append(dict(op=key,stack=values,cost=int(v.cost[0,0])))
 v.finish();assert v.fail[0]==status and v.ans[0]==ans
 return dict(id=k,seed=SEEDS[j],goal=q[0],red=RED[q[1]-1],threshold=q[4],truth=y,column=reference(q,w)[0],status=int(status),answer=readable(m,ans),operations=facts)
def run():
 m=machine(source,P)
 evidence=[];lines=['# 固定案例与可重放操作','',
 '所有例子均为 DV，编号从 0 开始。按索引优先、种子其次，取满足条件的第一项。组例记录四侧提交和其中第一条符合变化方向的轨迹。表内箭头指各操作执行后的栈顶，方括号内为逐槽数值。失败码 0 为合法提交。另附 samples.json 保存每步付费累计数。','']
 def write(stage,key,rows,z,k,j,forced=0):
  v=story(m,rows[k],z,k,j);evidence.append(dict(stage=stage,panel=key,forced=forced,**v))
  def view(x):
   if len(x)>8:return '['+', '.join(x[:8])+', …]'
   return '['+', '.join(x)+']'if len(x)!=1 else x[0]
  q=[f"`{r['op']}` → {view(r['stack'])}"for r in v['operations']]
  note=f'强制前 {forced} 步。'if forced else ''
  lines.extend([f"- {stage} 的 {key} 行 {k}，{note}提交 {v['answer']}，失败码 {v['status']}，付费 {v['operations'][-1]['cost']}。"+' · '.join(q),''])
 def title(k,j,rows):
  q,w,y=rows[k]
  lines.append(f"种子 {SEEDS[j]}，行 {k}，目标 g{q[0]}，{RED[q[1]-1]}，阈值 {q[4]}。正确属性列 {reference(q,w)[0]}，真值 {y}。")
  lines.append('')
 rows=frozen('new');b,c=[arr('DV',i,'new')for i in range(2)];old=group(b);new=group(c)
 for text,h in [('保留',old&new),('丢失',old&~new),('新增',~old&new)]:
  loc=first(h)
  if loc is None:lines.extend(['## '+text,'','无符合条件的组。','']);continue
  u,j=loc
  lines.extend([f'## {text}　新组 {u}','', '|侧序|真值|L2 末|L3 首块|','|---|---:|---:|---:|'])
  def result(z,k):return '失败 '+str(z['status'][j,k])if z['status'][j,k]else readable(m,z['answer'][j,k])
  for k in range(u*4,u*4+4):lines.append(f"|{['应变左','应变右','稳定左','稳定右'][k%4]}|{rows[k][2]}|{result(b,k)}|{result(c,k)}|")
  lines.append('')
  k=next(k for k in range(u*4,u*4+4)if text=='保留'or b['hit'][j,k]!=c['hit'][j,k])
  title(k,j,rows)
  for stage,z in zip(STAGES,(b,c)):write(stage,'new',rows,z,k,j)
 rows=frozen('grid');b=arr('DV',1,'grid');v=arr('DV',1,'pre')
 for text,mask in [('前缀挽回',~b['hit']&v['hit']),('前缀未挽回',~b['hit']&~v['hit'])]:
  lines.extend(['## '+text,''])
  if first(mask) is None:lines.extend(['无符合条件的行。','']);continue
  k,j=first(mask);title(k,j,rows)
  write(STAGES[1],'grid',rows,b,k,j)
  write(STAGES[1],'pre',rows,v,k,j,len(prefix(rows[k][0][0])))
 lines.extend(['## 父版组 1 的两侧',''])
 rows=frozen('old')
 for k in [4,5]:
  title(k,0,rows)
  for i,s in enumerate(STAGES):write(s,'old',rows,arr('DV',i,'old'),k,0)
 put('CASES.md','\n'.join(lines).strip()+'\n');put('samples.json',evidence)
if __name__=='__main__':
 check()
 if len(sys.argv)==1:
  with job('cases'):run()
 else:
  m=machine(source,P);a,i,k,u,j=sys.argv[1:];assert k in ('old','new','grid','pre','rev','submit')
  print(json.dumps(story(m,frozen('grid'if k in ('pre','rev','submit')else k)[int(u)],arr(a,int(i),k),int(u),int(j)),ensure_ascii=False))
