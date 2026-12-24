"""Development-only case directory. Keep raw suffixes out of learner-facing files."""
from pobase import *
import tgpanel as p,tgmetrics as m,tgprice
def rootptr(x):
 f=p.getfile(x['tag'],x['i'],x['j'],'P');z=read(f)
 a=z['record'];w=a['world'];pos=x['at'];r=w['tg'][pos];s=next(q for q in w['search_log']if q['step']==pos)
 assert sig([r['b'],r['ids'],r['menu'],r['mask']])==x['public']
 if x['tag']=='third':src=read(X/'third-builds.json')[x['i']]['receipt']
 else:
  q=PQ/'runs/AD';src=dict(archive='POR2:AD',record=bind(q/'rows'/f"{x['i']}.gz",PQ))
 fact=dict(seed=x['seed'],entry=x['j'],donor=x['i'],source=src,encounter=x['enc'],base=bind(f,Q),naturalPrefix=z['entry'],offset=z['offset'],
   public=x['public'],onTape=pos,precommit=sig(w['tape'][:pos]),deck=sig(w['ov_fights'][0]['entry']['deck']),
   round=x['turn'],menu=r['menu'],legal=[m.action(r,j)for j in range(len(r['menu'])) if j!=r['mask']],instance=r['ids'],phase=r['b']['phase'],
   sorted=s['order'],n=s['count'],memory=r['prior'],offer=s['prefixes'],choice=x['paid'],recovery=s.get('ending_recovery'),stage=m.code(s),eligible=s.get('co',{}).get('local'),
   costs=s['stats'],role='development_only')
 fact['provenance']={k:bind(p.getfile(x['tag'],x['i'],x['j'],k),Q)for k in x['selection']}
 return fact
def differences(tag,z,first,second):
 result=[]
 for a in (first,second):
  path=resolve(a['raw'],Q/'paired'/tag)
  u=read(path);w=u['record']['world'];t=w['tg'][z['at']:]
  order=[]
  for i,r in enumerate(t):
   q=m.action(r);b=r['b']
   if b['round']>z['turn']+1:break
   order.append(dict(step=r['step'],round=b['round'],side=r['ids'][2],hp=b['hp'],energy=b['energy'],event=r['event'],reveal=m.cut(r),action=q,
    enemies=[[uid,e['kind'],e['hp'],e['block'],e['intent']]for uid,e in zip(r['ids'][1],b['enemies'])],effects=r['effects'],phase=b['phase'],
    physicalCommit=i<len(a['plan']),replan=any(y['step']==r['step']for y in w['search_log'])))
  result.append(dict(steps=order,proof=a['proof'],raw=bind(path,Q),verifier='FULL + independent reader',roles=a['roles'],keys=a['key'],win=a['win'],hp=a['hp'],potion=a['drinks'],
    nextKills=a['any2'],actualLoss=a['loss0'],term=a['phase'],revivals=a['revivals'],order=a['order'],hpBeforeIO=t[0]['b']['hp']))
 d=next(i for i,(j,k)in enumerate(zip(first['plan'],second['plan']))if j!=k) if any(j!=k for j,k in zip(first['plan'],second['plan']))else min(len(first['plan']),len(second['plan']))
 return dict(start=z['at'],earliestPlan=z['at'],firstPlanIndexDifference=z['at']+d,realizations=result)
def reveal():
 for tag in ['pilot','extra','mechanisms']:
  for _,i,js,*_ in read(Q/'trials'/tag/'start.json')['desc']:
   for j in js:
    f=p.getfile(tag,i,j,'P');a=read(f);w=a['record']['world'];prev=boundary=None
    for r in w['tg']:
     z=m.action(r)
     if prev and r['b']['round']!=prev[1]:prev=boundary=None
     if z['kind']=='ordinary':
      if prev and boundary and z['target']!=prev[0]and prev[0]in z['legal']:
       v=[dict(step=q['step'],action=m.action(q),event=q['event'],prior=q['prior'],post=q['post'],queue=q['queue'])for q in w['tg']if q['b']['round']==prev[1]]
       return dict(tag=tag,i=i,j=j,enc=w['settled'][0]['enc'],seed=a['seed'],start=prev[-1],cut=boundary,after=r['step'],steps=v,proof=sig(a['record']['proof']),raw=bind(f,Q),role='development_only')
      prev=(z['target'],r['b']['round'],r['step']);boundary=None
     if r['event']in ('unknown_draw','mechanism_rng'):boundary=[r['step'],r['event']]
def describe(v):
 a=v['action'];c=a.get('card')or a['action'];s=str(c)
 if 'target'in a:s+='→'+a['target']
 if v['event']in ('unknown_draw','mechanism_rng'):s+='〔揭晓〕'
 return s
def run(*tags):
 locked=read(X/'protocol.json');evidence={};count=Counter();samples=defaultdict(list)
 base=dict(parent=HEAD,program=locked['build'],conditional=locked['verifier'],policy=locked['model'],protocol=fh(X/'protocol.json'),
      role='development_only',reader=fh(HERE/'tgcase.py'),recovery='P at next legal boundary',keys='ZIPHASH, tagged domain, seed, entrance, step, public hash, replicate. No suffix in ranking.')
 data=read(X/'tables/local-diffs.gz');index=[];chapter=[];rawlinks=[]
 for tag in tags:
  roots,d=tgprice.arenas(tag)
  for n,x in roots.items():
   ptr=rootptr(x)
   ls=[(l,v)for (i,l),v in d.items()if i==n]
   cues={str(l):{str(v['r']):[v['roles'],v['raw'],v.get('proof'),v['status'],v['key']]for v in acts.values()}for l,acts in ls}
   rawlinks.append(dict(tag=tag,n=n,root=ptr,proposals=x['proposed'],target=x['goal'],observations=cues))
   index.append([tag,n,x['seed'],x['i'],x['j'],x['at'],x['enc'],x['public'],ptr['base']['hash'],len(ls),len(ls[0][1])])
  if tag not in ('actual','third'):continue
  for r in data:
   if r['tag']!=tag or r['lane']!=-1:continue
   n=r['n'];x=roots[n];z=d[n,-1];a=z[r['k']];b=z[r['l']]
   def add(k):
    count[k]+=1
    if k not in evidence:
     evidence[k]=dict(panel=tag,n=n,why=k,diff=r,root=rootptr(x),offers=[x['proposed'].get(o)for o in [r['k'],r['l']]],**differences(tag,x,a,b))
   pure=r['pure'];hp=r['hp'];cd=r['cDelta']
   if r['kind']=='split'and pure:
    if hp<0:add('集火减少战损')
    if hp>0:add('主动分火有益')
    if not r['found']and a['any2']!=b['any2']:add('本轮未找到击杀且下轮结果不同')
   if cd!=None and r['kind']in ('delay','priority','split','back'):
    if abs(cd)<=.25 and (a['any2']!=b['any2']or a['nextLoss']!=b['nextLoss']):add('C 近分而下轮不同')
    if cd*hp<0 and abs(cd)>.25:add('C 排序与续战相反')
   if r['kind']=='back':add('普通攻击离开后返回')
   if r['kind']=='back' and hp>0:add('临时偏离后返回有益')
   if r['kind']=='delay':
    if hp>0:add('合理延迟')
    if hp<0:add('等待反而受损')
    if r['loss0']>0:add('立即击杀减少当轮战损')
    if x['enc'].startswith('DECIM'):
     add('千足虫可击倒窗口')
     if a['beforeRise'] and a['phase']=='sameTurn':add('压血后同步清场')
     if a['hp']>b['hp']:add('千足虫延后受益')
     if a['hp']<b['hp']:add('千足虫立即受益')
    if x['enc']=='QUEEN_BOSS':add('女王与火炬头')
   if x['enc']=='KAISER_CRAB_BOSS'and a['rotations']!=b['rotations'] and pure:add('帝皇蟹转向')
   if x['enc']=='PHROG_PARASITE_ELITE'and a['hp']==0 and b['hp']>0:add('异蛙失败例')
   if r['kind']=='priority' and x['enc']=='KNIGHTS_ELITE':add('三骑士初选')
 put(Q/'catalog.gz',dict(base=base,rows=rawlinks))
 put(X/'case-index.gz',dict(base=base,registry=bind(Q/'catalog.gz',Q),columns='panel number seed donor entry step encounter publicHash parentRecord keys roleCount'.split(),rows=index))
 example=reveal()
 put(X/'examples.gz',dict(base=base,count=count,cases=evidence,reveal=example))
 out=['# 开发案例与复演指引','', '下表和各例都只描述开发集。差值按左侧减右侧计算。相同场景可能符合多个类别。样例取各类别按锁定清单出现的首例，独立验收没有参与选例。','','完整本回合及下回合的动作、实例、承诺、原生伤害和证明指针保存在 `examples.gz`。`case-index.gz` 连接外置 `catalog.gz` 的全部候选和实战。每条路径执行到承诺边界后都恢复 P。箭头后为敌人实例号，方括号表示实际揭晓。','',
 '|类别|原始带符合的对照数|','|---|---:|']
 names=['集火减少战损','主动分火有益','本轮未找到击杀且下轮结果不同','C 近分而下轮不同','C 排序与续战相反','普通攻击离开后返回','临时偏离后返回有益','合理延迟','等待反而受损','立即击杀减少当轮战损','千足虫可击倒窗口','压血后同步清场','千足虫延后受益','千足虫立即受益','女王与火炬头','帝皇蟹转向','异蛙失败例','三骑士初选']
 out.extend('|'+k+'|'+str(count[k])+'|'for k in names)
 if example:
  w=example;out.extend(['','## 信息揭晓后重新选目标','',f"{w['enc']}，世界 {w['seed']}，入口 {w['i']}.{w['j']}。在第 {w['cut'][0]} 步发生 {w['cut'][1]}，原目标仍可选。下一个普通攻击重新选择，计入新段。",'',' → '.join(describe(h)for h in w['steps'])])
 else:out+=['','未定位到可确认的同回合揭晓后转向。']
 for k,c in evidence.items():
  r=c['diff'];g=c['root']
  out+=['','## '+k,'',f"{r['enc']}，世界 {r['seed']}，{c['panel']} #{c['n']}，入口 {r['i']}.{r['j']}，玩家回合 {r['turn']} 的第 {r['at']} 步。首次计划差异在第 {c['firstPlanIndexDifference']} 步。"+('同出牌实例与次序，仅改指向。'if r['pure']else'属于联合决策。')+(' 可比 C 分差为 %.3f。'%r['cDelta']if r['cDelta']!=None else''),'']
  for h,t in zip([r['k'],r['l']],c['realizations']):
   out+=[f"- **{h}** 终局 {t['hp']} HP，当轮实际损血 {t['actualLoss']}，整战耗药 {t['potion']}。"]
   for turn in (r['turn'],r['turn']+1):
    z=[q for q in t['steps']if q['round']==turn]
    if z:out+=[f"  - 第 {turn} 回合 "+' → '.join(describe(q)+('＊'if q['physicalCommit']else'')for q in z)]
 out+=['','＊ 标记本次强制承诺。未标记动作由共同续策按各自当时的公开信息决定。各例只显示从分歧点开始的动作，之前完全相同的行动可由根指针恢复。']
 put(X/'CASES.md','\n'.join(out)+'\n')
 print(now(),count,len(index))
