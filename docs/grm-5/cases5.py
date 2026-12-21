from trace5 import *
from rates import CAT,paired
def build():
 rows=test('primary');y=np.array([number(r[2])for r in rows]);keys=read(T/'keys.gz')
 ev=[]
 s=['# 逐题调用记录','','下标从 0 开始。固定顺序先看 DV、再看其他臂，种子按计划排序。只按下述条件选择首例，案例不用于估计发生率。每个数组按当前局面的随机槽排序。表里只列工具和数值。','']
 def example(title,arm,i,j):
  s.extend(['## '+title,'',f'{arm}，种子 {IDS[j]}，组 {i}，类别 {CAT[i%4]}。'])
  records=[]
  for k in range(i*4,i*4+4):
   z=story(arm,k,j);ev.append(z);records.append(z)
   label='必变'if k%4<2 else '不变'
   s.append(f"- {label}侧 {k%2} 的第 {k} 题。真值 {z['truth']}，提交 {z['submission']}，失败码 {z['error']}。")

  for z in records[:2]:
   s.extend(['',f"第 {z['index']} 题，{z['question'][0]}，归约 {z['question'][1]}。接口被干预的槽为 {keys[i][0]}。",'','|版本|指令|引用的记录下标|知识调用次数|执行后栈顶|错误码|','|---:|---|---|---:|---|---:|'])
   for r in z['trace']:
    s.append(f"|{r['version']}|`{r['op']}`|{r['refs']}|{r['paid']}|{r['top']}|{r['error']}|")
  s.append('')
 m={}
 for a in ARMS[:4]:
  z=fetch(a,'main/b64');hit=paired(z,y)
  m[a]=hit
 for cat,section in [(1,'ACT 隐藏技能数改变了攻击段数'),(2,'RESPOND 变化改变了格挡'),(3,'数值与两项行为同时改变')]:
  found=False
  for a in ARMS[:4]:
   hit=m[a];stop=fetch(a,'ablate/'+('noact'if cat==1 else 'noresp'))
   mask=hit[:,:,2]&~paired(stop,y)[:,:,2]&(np.arange(2048)%4==cat)
   if mask.any():
    j,i=np.argwhere(mask)[0].tolist();example(section,a,i,j);found=True;break
  if not found:
   example(section+'，未找到成功的依赖例','DV',cat,0)
 fail=~m['DV'][:,:,2]
 if fail.any():
  j,i=np.argwhere(fail)[0].tolist();example('首个 DV 四答失败','DV',i,j)
 else:s.extend(['DV 的 K64 主域没有四答失败。',''])
 # Report a concrete out-of-relation failure even if L2 saturated.
 for key in ['reverse','joint','relation','ordinary']:
  raw=test(key);z=fetch('DV','transfer/'+key+'64')
  idx=np.argwhere(~matches(np.array([number(q[2])for q in raw]),z['answer'],z['status']))
  if not idx.size:continue
  j,i=idx[0].tolist();goal=GOAL[raw[i][0][0]];v=z['status'][j,i]
  steps=replay_record(raw[i],z['ops'][j,i],64)
  ans=unpack(z['answer'][j,i])if not v else '失败'
  ev.append(dict(transfer=key,index=i,seed=IDS[j],answer=ans,truth=raw[i][2],trace=steps))
  s.extend(['## 迁移失败','',f"DV，种子 {IDS[j]}，{key} 第 {i} 题，目标 {goal}，真值 {raw[i][2]}，提交 {ans}，失败码 {v}。",'',' · '.join(f"`{r['op']}` {r['top']}"for r in steps)])
  break
 put('CASES.md','\n'.join(s).strip()+'\n')
 put('sample.json',ev)
if __name__=='__main__':
 with job('cases'):build()
