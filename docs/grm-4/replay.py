"""Replay and compare against stored decisions and reference. Only reads existing data."""
from predict import *
from truth import score
TOP='攻击 产甲 消耗 得甲 自伤 脉冲 回声 开始 结束 追加伤害'.split()
def replay(k,i,j):
 assert 0<=k<104 and 0<=i<256 and 0<=j<7
 pair=panel(*groups()[k])[0][i]
 model=Frozen();model.prepare(pair)
 root=path(k)
 rows=row(read(root/'pred.gz')[i],j);truth=read(root/'truth.gz')[i]
 for on,s in enumerate(pair):
  z=rollout(s,model.apis[j]);assert z==rows[on]and score(z,truth[on])
 return pair,rows
def document():
 t=['# GRM-4 逐事件复盘','','组号、根号、事件和种子下标从 0 起算。这四例用第一个冻结种子 7739，已核对开关两侧。','',
 '投递列把本次窗口的所有候选槽逐个列出。无标记表示预测无响应，+1 表示修正，+2 产甲，+3 伤害，+4 转发回声，有限次数响应另加 4。敌我编号为 1 和 0，消耗的对象列用卡牌槽。父事件为 −1 表示起点。表中显示开启侧，复盘命令同时输出关闭侧。','',
 '槽 1 是使用的卡，2 至 4 是手里其他实例，10 和 11 是玩家与敌方。22 是无惧疼痛，23 是卡戎之灰，24 是 Juggernaut，25 是无关的 Rupture，26 是敌方无惧疼痛。合成的 31、32 是中继与下游，33 是并行护甲，34 至 36 为干扰项。','']
 for k,i,heading,explain in [(39,17,'真实二级链','恶魔之火先消耗两张手牌。每次先加 3 甲再打 5，之后两段各 10。卡牌自身在结束时消耗，第三次响应击杀剩 1 血的敌人。'),(39,25,'在第一次响应中击杀','敌人只剩 5 血。第一张其他手牌消耗后触发 5 伤害，另外两张不再消耗，卡牌本体没有打出自己的多段攻击。'),(32,3,'并行扇出','无惧疼痛和卡戎之灰的父事件均为消耗。即便先产甲再造成伤害，伤害也不依赖产甲。'),(103,37,'合成敌方与状态更新','第一次脉冲触发敌方回声，玩家在获得并行护甲前受到 4 点伤害。两项一次性响应都耗尽，第二次只增加 10 甲。开关两侧敌方净伤害和玩家净格挡都相同，玩家 HP 和过程不同。')]:
  pair,rows=replay(k,i,0);off,on=rows
  t.extend([f'## {heading} · {k} / {i}','',explain,'',f'关闭与开启的（敌方掉血，自己新增格挡）分别为 {tuple(off["net"])} 和 {tuple(on["net"])}。','',
  '|事件|父|类型|源 → 对象|量|能量|己方血 / 甲|敌方血 / 甲|已消耗位图 / 用尽位图|投递与输出|','|---:|---:|---|---|---:|---:|---|---|---|---|'])
  for j,(topic,src,owner,target,n,parent,mod,e,b,h,m,ph,burn,ch)in enumerate(on['events']):
   output='<br>'.join(TOP[w]+('后 'if phase else '前 ')+' '.join(str(a)+('+'+str(r)if r else '')for a,r in votes)for ix,w,phase,votes in on['casts']if ix==j)
   t.append(f'|{j}|{parent}|{TOP[topic]}|{src} → {target}|{n}|{e}|{ph} / {b}|{h} / {m}|{burn} / {ch}|{output}|')
  t.append('')
 t+=['## 负例和证据边界','','正式集合没有硬解码失败。工程先导的短训练曾在 6,048 个单侧推演内出现 618 次用尽后再次响应和 96 次递归超限，见 pilot.json。它们仅用于测试失败状态。same-net.json 的关闭与开启侧都没有终值收益，开启侧额外产生两次回声。去掉回声的伪轨迹在完整计分中失败。']
 put('CASES.md','\n'.join(t)+'\n')
if __name__=='__main__':
 if sys.argv[1]=='docs':
  with job('cases'):document()
 else:
  p,z=replay(*map(int,sys.argv[1:4]))
  print(json.dumps([[s.packed(),v]for s,v in zip(p,z)],ensure_ascii=False,indent=1))
