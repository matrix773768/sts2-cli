"""Post hoc illustrations. No changes to any scoring population."""
from review import *
from audit_answers import AA,BB
def fmt(k,n):
 i,j,op=shape(k,n)
 a='x'+str(i+1)if k=='A'else fmt('A'if k in ('Q','T')else 'T',i)
 b=fmt('A',j)if k in ('Q','L')else 'x'+str(j+1)
 return (f'({a} + {b})',f'({a} × {b})',f'min({a}, {b})',f'正差({a}, {b})',f'正差({b}, {a})')[op]
def example(c,nested,idx,pub,v,z,net,methods):
 names=BB if nested else AA;k='L'if nested else 'Q'
 row=dict(env=c,index=idx,key=str(v['id'][idx]),layer=int(v['kind'][idx]),tree=k,gold=int(v['gold'][idx]),formula=fmt(k,v['gold'][idx]))
 x=np.column_stack((pub['x'][idx].T,pub['y'][idx]));vx=np.column_stack((v['vx'][idx].T,v['vy'][idx]))
 row.update(rows=x.tolist(),held=vx.tolist(),methods={})
 for m in methods:
  j=names.index(m);rank=int(z['rank'][idx,j]);stop=min(32,rank or 32)
  submission=int(z['ids'][idx,j,rank-1])if rank else -1
  a=dict(rank=rank,choice=submission,checked=z['ids'][idx,j,:stop].tolist(),residual=z['feedback'][idx,j,:stop].tolist())
  if rank:
   a['formula']=fmt(k,submission)
   a['n_pass']=int((evaluate(vx[:,:8].T,k,submission)==vx[:,8]).sum())
  if nested:a['promoted']=int(np.isin(np.array(a['checked'])//250,net['real']).sum())
  else:
   lanes=z['lane'][idx,j,:stop];a['queues']=lanes.tolist()
   a['in_queue']=[int((lanes[:r+1]==val).sum())for r,val in enumerate(lanes)]
   a['shadow']=z['shadow'][idx,j,:stop].tolist()
  row['methods'][m]=a
 return row
def run():
 c=ids('deep')[0];v=load(path('private',c));p=load(path('public',c))
 net=load(path('models/strong',c));z=load(path('submission/strong',c))
 src=int(v['source'][108]);leaf=T[src][0]
 assert src==v['source'][23]and src in net['real']and leaf in net['lib']
 assert src not in v['teach']
 d=dict(env=c,source=src,formula=fmt('T',src),atom=leaf,binary=fmt('A',leaf),votes=net['frequency'][leaf],
  votes_big=net['votes'][src],contexts=net['contexts'][src],library=net['real'].tolist(),lessons=[],cases={})
 for mode,key,vv,g,prefix,tgt in [('T','l',v['teach'],'T','',leaf),('C','m',v['chainid'],'C','big_',src)]:
  for i,n in enumerate(vv):
   if shape(mode,n)[0]!=tgt:continue
   lo,hi=net[prefix+'offset'][i:i+2];keep=net[prefix+'verified'][lo:hi]
   num=np.column_stack((p[key+'x'][i].T,p[key+'y'][i]))
   d['lessons'].append(dict(tree=g,index=i,gold=n,formula=fmt(g,n),rows=num.tolist(),vote=net[prefix+'vote'][i],
    before=net[prefix+'fit'][i],survived=keep.tolist()))
 for label,i in zip(('new','change'),(108,23)):d['cases'][label]=example(c,True,i,p,v,z,net,BB)
 for c in ids('test'):
  z=load(path('submission/strong',c));v=load(path('private',c));p=load(path('public',c))
  u=load(path('proof/strong',c))['proof'];win=(u[:,:,0]<=32)&(u[:,:,2]==1)
  for lab,condition in [('gain',win[:,5]&~win[:,2]),('loss',win[:,2]&~win[:,5]),('false',(u[:,5,0]>0)&(u[:,5,0]<=32)&(u[:,5,2]==0)),('feedback',win[:,5]&~win[:,6]),('cost',win[:,6]&~win[:,5])]:
   if lab in d['cases']or not condition.any():continue
   d['cases'][lab]=example(c,False,int(np.flatnonzero(condition)[0]),p,v,z,None,['R','S0','A0','M0'])
  if len(d['cases'])==7:break
 assert len(d['cases'])==7
 put('examples.json',d)
 lines=['# 一条知识的两种结局','','以下为揭晓后选取的机制例证，不用于估计平均效应。完整数字、验证行、前 32 步内的实际轨迹与完整预算首次相容名次见 [examples.json](examples.json)。用 [check_examples.py](check_examples.py) 可单独重算教学、候选、残差与新题。列从 x1 数到 x8，正差(a, b) 取 max(a − b, 0)。原数组行号和公式编号从 0 起。','','## 在数字里找出片段','',
  f"环境 `{d['env']}` 的 200 道一级教学中，20 道共享二元式 #{leaf} `{d['binary']}`，其中 {d['votes']} 道支持唯一归属。下面五道四列教学共享的三列式 #{src} `{d['formula']}` 从未单独示范。归纳器只看到各题的 56 行输入输出。共得到 {d['votes_big']} 票、{d['contexts']} 种可确定的外层语境，达到两种语境的入库要求。",'',
  '|教学行号|出题式（复核时揭晓）|首行 x1…x8 → y|24 行后剩余|56 行后剩余|投票给三列式|','|---|---|---|---:|---:|---:|']
 for a in d['lessons']:
  if a['tree']=='C':
   row=a['rows'][0];nums=' '.join(map(str,row[:-1]))
   lines.append(f"|{a['index']}|{a['formula']}|{nums} → {row[-1]}|{a['before']}|{len(a['survived'])}|{a['vote']if a['vote']>=0 else '歧义'}|")
 lines+=['','## 同一片段换用途','','|环境内行号|新题|仅一级首次相容|真实二级首次相容|二级前 32 内取自库|','|---|---|---:|---:|---:|']
 for n in ('new','change'):
  a=d['cases'][n];m=a['methods']
  lines.append(f"|{a['index']}|{a['formula']}|{m['one']['rank']}|{m['true']['rank'] or '超过 512 仍无'}|{m['true']['promoted']}/{len(m['true']['checked'])}|")
 lines+=['','第 108 题的两个命中与第 23 题仅一级的命中都与出题式相同，均通过全部 128 行。第 23 题只保留三列式的底层二元式和第三列，变更了连接运算。两题的五列外层也不同，所以这对样本用于解释路径，分层统计才用于估计差异。','','## A 线的正反例','','固定第一个训练身份 9461。括号内为首次相容名次与验证通过行数，破折号表示至 512 都没有完全相容。32 次后的提交不计入 K32。队序逐次列到第 32 次或提前停止。','',
  '|情形|环境和行号|出题式|R|A|M|A 队序|','|---|---|---|---|---|---|---|']
 for n,title in [('gain','胜轮换'),('loss','输轮换'),('false','误认'),('feedback','反馈改对'),('cost','反馈改错')]:
  a=d['cases'][n];m=a['methods']
  def pair(k):return f"({m[k]['rank']}, {m[k]['n_pass']})"if m[k]['rank']else '—'
  order=''.join(map(str,m['A0']['queues']))
  lines.append(f"|{title}|`{a['env']}` / {a['index']}|{a['formula']}|{pair('R')}|{pair('A0')}|{pair('M0')}|`{order}`|")
 a=d['cases']['false']['methods']['A0']
 lines+=['',f"误认样本中，A 在第 {a['rank']} 次提交 `{a['formula']}`，对公开 24 行全对，独立行只过 {a['n_pass']}/128。按照合同在此停下，此后没有第二次提交。",'']
 put('CASES.md','\n'.join(lines))
if __name__=='__main__':
 with job('examples'):run()
