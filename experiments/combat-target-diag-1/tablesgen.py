"""Publish legible, independently recomputable tables from the sealed panel definitions."""
from pobase import *
def pct(f):return f'{100*f:.3f}%'
def ci(v,scale=1,d=4):
 x,l,u=v
 return ('{:+.'+str(d)+'f} [{:+.'+str(d)+'f}, {:+.'+str(d)+'f}]').format(x*scale,l*scale,u*scale)
def ratio(v):
 return f'{v[0]:.5f} [{v[1]:.5f}, {v[2]:.5f}]'
def rows(file):
 with (X/file).open('r',encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def tab(header,body):
 return '\n'.join(['| '+' | '.join(header)+' |','|---'+'|---:'*(len(header)-1)+'|']+['| '+' | '.join(map(str,r))+' |'for r in body])
def text():
 d=read(X/'primary.json');tr=d['pairs'];ex=read(X/'recount/exposure.json');a=read(X/'allocation.json')
 perf={z['arm']:z for z in rows('search-cost.csv')if z['tag']=='confirm'};change=rows('acceptance-stage.csv');coverage=rows('coverage.csv')
 body=['# TARGET-DIAG-1 关键统计表','', '所有区间按同一 1,024 个供体配对重抽。完整检验身份、原始小数和计量口径见 [主统计](primary.json)、[独立复算](independent.json) 与 [方法](METHOD.md)。',
  '', '## 独立整战','',
  tab(['策略','祖先等权 HP','胜率','场次胜数','耗药 / 战','CPU 秒 / 战','实际主动转火场数'],[
   [k,f"{v['means']['hp']:.5f}",pct(v['means']['win']),v['wins'],f"{v['means']['drinks']:.4f}",f"{v['means']['cpu']:.5f}",v['playedShift']] for k,v in d['arms'].items()]),'',
  tab(['差值','终局 HP 与 95% 区间','胜率差，百分点','CPU 比','耗药差'],[
   [k,ci(v['hp'],d=5),ci(v['win'],100,4),ratio(v['cpuRatio']),ci(v['drinks'])] for k,v in tr.items()]),'',
  tab(['对照','改动作带','改 HP','更好 / 更差','救回 / 丢胜','共同失败'],[
   [k,v['tapeDifferent'],v['hpDifferent'],str(v['better'])+' / '+str(v['worse']),str(v['rescued'])+' / '+str(v['lost']),v['bothFail']]for k,v in tr.items()]),'',
  '胜场分母是 4,878 个入口。胜率先在各供体内平均。HP 收益、耗药与 CPU 的主估计采用相同权重。胜率差为百分点，CPU 比小于 1 表示分子组较省。','','## 搜索成本和去向','',
  '以下按入口直接平均，个别轻量边可在多次排名时重复出现。搜索工作、实际价格请求、其他原生结算的耗时不能由边数直接替代。','']
 for header,fields in [
  (['每战','根','进攻绑定','删除','实际尝试进攻','原生转移','独立首动计数','C 候选','达到满预算的根'],['roots','att','blocked','triedAtt','actions','optionHeads','cLeaves','fullBudget']),
  (['每战','展开分支 Actor 调用','分支排序次数','战斗状态重复','随机阻断','首动揭晓','C 头行数','条件证明','父规则兜底占根 %'],['branches','uniqueDepth','combatDup','barriers','firstReveals','head','submitted','fallback_pct']),
  (['每战','B 报价','B 覆盖','C 首报','C 覆盖','追加请求','追加替换','参考队列执行','重规划'],['bQuotes','bApplied','cQuotes','cApplied','additional','override','executed','replans']),
  (['秒 / 战','CPU P50','CPU P95','执行 P50','执行 P95','含验证 P50','含验证 P95'],['cpu50','cpu95','wall50','wall95','service50','service95'])]:
  body.extend([tab(header,[[k,*[f'{float(perf[k][m]):.4f}'for m in fields]]for k in ['P','F','F1']]),''])
 body+=['父规则兜底指该根既未采用确定路径也未采用首动或额外价格覆盖，直接使用父排序的合法动作。它不涉及战斗 Actor，也不表示程序故障。详细口径见 [全成本](search-cost.csv)，其中 `rootsTried` 为尝试的根选项数，`optionHeads` 为入围路径的不同首动数在各根上的和，`combatDup` 为原生战斗状态去重次数。','',
  '## 独立面板首次分歧','',
  tab(['硬限制','首处分歧','场数','首个动作仅改指向','改 HP','救回','丢胜'],[[r[k]for k in ['arm','stage','n','onlyFirstTarget','differentHP','saved','lost']]for r in change]),'',
  '所列为同前缀上父版所选路径在对照臂最先可见的差异。缺完整候选可同时受配额、路径限制和排序影响。结果仅作验收分解，不供策略调参。','','## 旧记录的行为分母','',
  tab(['样本','多存活步','可自由指向','普通指向','同时 ≥2 张普通','确定段','多次普通机会段','实际 ≥2 次普通','主动分火段','两次以上改线段','离开再返回段'],[[v[k]for k in 'tag n free ordinary two segments ordinaryTwice played2 split multiShift returnOnce'.split()]for v in ex]),'',
  tab(['样本','攻击动作','普通','豁免','其他指向','宽口径 ≥2 次','宽口径分火','强制转火次数','阶段敏感性分火','可直接赢但段内未攻击'],[[v[k]for k in 'tag attack hit exception other wide2 wideSplit forced phaseSplit noAttackWithWin'.split()]for v in ex]),'',
  'AF 是 POR-2 全部固定入口中的真实行为，AN 是旧的 256 个自然世界。步数包括已承诺队列中的物理动作，不等于新开的搜索根数。可直接赢表示父搜索找到了整战确定胜路，不攻击可能是正常的赢法。机制、能量、手牌、房型和揭晓分层见 [strata](recount/strata.csv)。','',
  '## 开发共同候选','',
  tab(['范围','候选路径','有胜路时仍可赢','同最高胜利 HP','可比 C 根','缺 C 候选','0.001 内','0.25 内','1 内','3 内','最高分分火且 0.25 内可替代'],[
   [r['policy'],r['size'],r['won']+'/'+r['wins'],r['bestHP'],r['C'],r['noC'],r['near0.001'],r['near0.25'],r['near1'],r['near3'],r['replace0.25']+'/'+r['topSplit']] for r in coverage if r['tag']=='all']),'',
  'fit0 与 fit1 是按整段记忆对最好已知并集过滤。return 额外允许一次离开后折返。实际列 P、F、F1 的候选不足还可能来自路径扩展及同预算排序。开发根包含机制加密，在其他分层不能直接沿用这些比例。','',
  '## 初选和分别规划','',
  f"在 {a['n']} 个开发入口，S 改动首层排序 {a['S_order']} 次，改变首批承诺 {a['S_commit']} 次，整战动作带变化 {a['S_tape']} 次。相对 F1 合计变化 {a['S_hp']:+} HP，净胜 {a['S_net']:+} 场。", '',
  f"有 {a['multi']} 个开局可指定至少两个普通攻击对象。固定槽位对照共 {a['fixed']} 条，其中 {a['bound']} 条在该承诺中按指定对象出手，{a['unbound']} 条未提交普通攻击，{a['forcedOrAlternate']} 条出现不可选或其他偏离。各目标比较有 {a['varied']} 个入口终局 HP 不同，极差均值 {a['spread']/a['multi']:.3f}。{a['better']} 个入口的某一指定目标结果高于 F1，{a['worse']} 个有低于 F1 的结果，二者可重叠。",
  '', f"在这些入口中，F1 / S 的首层已尝试目标累计为 {a['F1gen']} / {a['Sgen']}，有完整候选的首个普通攻击目标累计为 {a['F1listed']} / {a['Slisted']}。逐项见 [allocation](allocation.csv)。"]
 return '\n'.join(body)+'\n'
if __name__=='__main__':put(X/'TABLES.md',text())
