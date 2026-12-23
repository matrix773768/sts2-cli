"""Make the A readout from externally frozen scores only."""
from refbase import *
def fmt(x):return format(float(x),'.2%')
def interval(r,k):return f"{float(r[k+('_low' if k=='delta' else '_lo')])*100:+.2f} 至 {float(r[k+('_high' if k=='delta' else '_hi')])*100:+.2f}"
def report():
 def get(name):return getcsv(X/f'tables/A8192-{name}.csv')
 def by(name):return {v['model']:v for v in get(name)if v['group']=='all'}
 old='B-XL.229345.seed1117.step32000.h1'
 all0=by('whole');first=by('common1');both=by('common2')
 natural={r['model']:r for r in get('natural')}
 readout=[];cross=[];extra=[];arm=['XS-Ref-parent','Sd-parent','Sd-MC','Sd-TD50','Sd-TD80','Sd-TD95']
 for name,lab in zip(['old']+arm,['B-XL','XS-Ref','SΔ 初训','MC','TD50','TD80','TD95']):
  for h in ([1]if name=='old'else [1,2]):
   key=old if name=='old'else name+f'.8192.mean.best.h{h}'
   r=first[key];t=both[key];w=natural[key]
   cross.append(f"| {lab} | {h} | {fmt(r['rank_all'])} | {int(float(r['win']))} | {float(r['net']):+.0f} | {fmt(t['rank_all'])} | {int(float(t['win']))} | {float(t['net']):+.0f} |")
   if h==1:
    row=natural.get(name+'.8192.mean.best.h2')
    cell=f"{float(row['BCE']):.5f}" if row else '不适用'
    extra.append(f"| {lab} | {float(w['BCE']):.5f} | {interval(w,'delta')} | {float(w['Brier']):.5f} | {float(w['bias']):+.4f} | {cell} |")
  r=all0[key]
  readout.append(f"| {lab} | {fmt(r['rank_all'])} | {fmt(r['rank_card'])} | {fmt(r['rank_skip'])} | {r['change']} | {r['saved']}/{r['lost']} | {r['skip']} | {r['ties']} | {float(r['win']):.0f} | {interval(r,'net')} |")
 panel=read(X/'A8192-roots.gz');roots=panel['rows']
 probs=panel['models'][old]
 assert len(roots)==592 and all(r['L']==r['old']==np.argmax(s)for r,s in zip(roots,probs))
 assert sum(x['REP5']!=x['L']for x in roots)==265
 assert not any(x['after']or (x['old_boss']is None)!=(x['act']==2)for x in roots)
 assert all(r['eligible']==(r['act']==1)for r in roots)
 f=read(Z/'A8192/predictions.json');xl=load(f['files'][2]);maxd=max(x['max_error']for x in xl.values())
 table(X/'tables/A8192-weight-index.csv',[dict(model=name,init=x['init'],arm=x['arm'],target=x['task'],index=x['seed'],checkpoint=x['version'],step=x['step'],weights=x['weights']['hash'],saved=x['cold']['hash'],max_abs=x['max_error'])for name,x in xl.items()])
 table(X/'tables/A8192-binding.csv',[dict(**{k:v for k,v in r.items()if k not in ['cards','y1','y2']},p0=p[0],p1=p[1],p2=p[2],p3=p[3],ties=p.count(max(p))-1,projected=4,rep5_fallback=0)for r,p in zip(roots,probs)])
 put(X/'A.md',f"""# A　原版评价器在当前菜单上的表现

**相同物理候选上，原网仍有排序能力。** 在 592 根上按两幕结局计，实际 L 赢 228 根，原网冷载首选逐一相同。第一幕的同一批 388 根改按第一幕过关计，原网赢 327 根，异果排序为 64.08%。分数采用单个原权重。网络训练目标只有第一幕，它的读数不能直接当作两幕概率。

本次为见过 XL 阶段结果后的开发分析。固定的自然曲线开发样本、菜单、选点、头部和三种子概率均值均沿用原登记。A 只覆盖原项目暂停时已经冻结的 8,192 档。16,384 和 32,768 档尚无同类学生，未增加 XL 训练。每个物理选项只有一次原生后缀。首选兑现只替换本步，后续仍执行 L。

## 路由和完整性

正式 P2 入口的选牌回退直指 B-XL@32000。沿用原词表、本地化、第一幕楼层缩放、永久实例顺序和原生 AfterCardChoice。物理槽 0、1、2 为卡牌，3 为跳过。按输入顺序取最大概率，排序同分记半分。**592/592** 与 L 相同，原网首选并列 0，未投影 0，REP-5 回退 0。REP-5 在原菜单的提案与 L 有 265 次差异。不能把提案分数解释为 REP-5 全程部署效果。第二幕 204 根里原网 Boss 均为空，沿用原始空值的身份编码与词袋。新模型采用原 XL 公开视图。两者输入差异保留。详见[逐根路由](tables/A8192-binding.csv)。

固定 BV8 336 根、BRIDGE 256 根。2,368 条现有后缀逐条核对归属、前缀、物理动作、永久投影、后续选项、终止、FULL 与 B/C 回执。先封存无结果的分数清单 `{fh(Z/'A8192/predictions.json')}`，再独立接入结局。36 份新权重与已存候选冷载概率的最大绝对差为 {maxd:.3g}。[身份](tables/A8192-weight-index.csv)列出各模型各种子的既定最低开发 BCE 点与固定末步。旧权重只计一个模型。

## 表一　两幕结局，全部 592 根

异果根 259，异果对 859。先在每根的对应异果对中平均，再跨有支持的根等权。三牌和卡对跳过各用有对应异果对的根。下表新模型均取既定入选点和两幕头。区间单位为相对 L 的百分点。

| 模型 | 排序 | 三牌 | 卡对跳过 | 改选 | 救回/丢胜 | 跳过 | 并列 | 胜局 | 95% 区间 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(readout)}

L 只记录动作，其完整排序由核对一致的原网提供。恒跳过 205 胜，均匀四选一期望 203.25 胜，均匀三牌期望 202 又 2/3 胜，单步采用 REP-5 提案 218 胜。零差值基线 RMSE 为 {float(all0[old]['rmse0']):.6f}。原网与两幕结果、任一非同目标头的差值误差都是**异目标**诊断。[基线分表](tables/A8192-controls.csv)和全表含分幕、来源、L 拿牌或跳过、单种子与末步。原网第一幕根 60.29%，第二幕根 53.67%，分组世界构成也不同。

## 表二　同一批第一幕菜单交叉评价

388 根都在 Boss1 吸收之前，四条后缀都能独立判定第一幕击破，缺失或提前吸收 0 根。第二幕 204 根第一幕目标均已吸收，全部排除。第一幕结局有 116 个异果根、377 对，两幕结局有 166 根、549 对。头 1 为第一幕过关，头 2 为两幕通过，按同一权重的两个读出区分。净胜分别相对 327 和 139。两个目标的异果支持集合不同。

| 模型 | 头 | 一幕排序 | 一幕胜 | 净胜 | 两幕排序 | 两幕胜 | 净胜 |
|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(cross)}

## 选择结构和校准

- XS-Ref 两幕头跳过 588 根，固定 L 取舍后只换三牌排序少赢 2 根。反过来保留 XS 取舍、使用原网的三牌排序，少赢 24 根。XS 第一头在 388 根上却从不跳过。
- TD95 候选头跳过 0 根，按 L 取舍只排三牌多赢 3 根，保留模型取舍用旧网三牌少赢 7 根。实际整体少赢 9 根。两种替换作用在不同的子集，不能直接相加。状态头跳过 105 根、赢 218 根，候选头赢 219 根。两个读出都在实际所选投影上收到相同目标的监督，未选投影无监督，普通节点仅训练状态头。更接近 L 的跳过次数并不保证更多胜局。
- TD95 在第一幕第 7 层的 RuptureCard、Tremble、BurningPact 菜单上给出最优牌减去跳过为 0.03096802，原网差为 −0.000567，L 跳过。第一层 Havoc、Headbutt、Anger 菜单的差为 0.03096810，原网差为 +0.117426，L 拿 Anger。[同分差近邻](tables/A8192-gaps.csv)按同幕和不同 L 决定配对。没有用精度舍入制造相等。
- [偏移](tables/A8192-offset.csv)在冻结网格上仅加到跳过概率，报告跳过次数和取舍一致数，无最优点、无收益宣称。[结构](tables/A8192-structure.csv)包含各幕各种子的分位数、超过跳过的卡牌数和并列。存在并列时按物理次序决定跳过名次。

### 兼容自然状态

第一幕固定 512 个世界 1,216 行，过滤吸收后在每世界内重新归一原权重。两幕使用原 512 世界 2,048 行。两列只在各自列内比较。同一世界中的重复行保留原权重。下表差值区间为 **100 × 第一幕 BCE 差**，参照原网。偏差为预测均值减实际。

| 模型 | 第一幕 BCE | 差值区间 ×100 | Brier | 偏差 | 两幕 BCE |
|---|---:|---:|---:|---:|---:|
{chr(10).join(extra)}

这批新模型在自然状态上校准和区分大局的能力可以明显改善，同时同菜单排序仍弱。自然世界分布、生产者、样本量、模型结构、更新预算均有差别。跨架构差异不能直接归因于任何单一因素。[自然分表](tables/A8192-natural.csv)和[概率分箱](tables/A8192-calibration.csv)可复查。菜单和自然面板均按原始祖先配对重抽 10,000 次，95% 百分位区间仅条件于冻结的模型和面板。没有用开发观察作晋级或确认。
""")
if __name__=='__main__':report()
