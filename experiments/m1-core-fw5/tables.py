"""Build the result tables directly from verified endpoint and paired-root ledgers."""
import json
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
def load(name):return json.loads((D/name).read_text(encoding='utf8'))
def ratio(n,d):
    return f'{n}/{d} ({100*n/d:.2f}%)' if d else '0/0（无到达）'
def make():
    L=load('ledger.json');R=load('confirmation.json');C=load('combat.json')
    lines=['## 等墙钟独立确认','',
        '| 部署 | 完整通关 | 到二幕 | 到三幕 | 过三幕首 Boss | 到次 Boss | 平均楼层 | 未解决 / 截断 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for mode,title in [('greedy','贪心'),('stochastic','采样')]:
        for arm in ('initial','A','B'):
            m=R[f'{arm}-{mode}'];n=m['n'];s=m['status'];st=m['stages']
            lines.append('| '+' | '.join([f'{title} '+('起点' if arm=='initial' else arm),ratio(m['victories'],n),
                *[ratio(x,n) for x in m['reaches']],ratio(st[2][1],n),ratio(st[3][0],n),f"{m['mean_floor']:.2f}",
                f"{sum(x for k,x in s.items() if 'Unresolved' in k)}/{s.get('Truncated',0)+s.get('PolicyNavigationLoop',0)}"])+' |')
    lines+=['','**条件通过率（通过 / 到达）**','','| 部署 | 第一幕 | 第二幕 | 三幕首 Boss | 三幕次 Boss |','|---|---:|---:|---:|---:|']
    for mode,title in [('greedy','贪心'),('stochastic','采样')]:
        for a in ('initial','A','B'):
            lines.append('| '+title+' '+a+' | '+' | '.join(ratio(p,s) for s,p in R[f'{a}-{mode}']['stages'])+' |')
    lines+=['','区间使用同一批种子的配对重采样（3,000 次）。二元指标若无任何不一致，用种子间独立假设下 95% 单侧精确上界限制不一致概率。末端样本稀少时同时参照原始分母。[所有配对差与区间](../experiments/m1-core-fw5/confirmation.json)',
        '','## 训练经验与计算账本','','| 臂 | 秒 | 更新 | 有效决策 | 真实 / 简化尝试 | 真实决策占比 | 准入率 | 局外有效决策/秒 | 真实新开局弱强怪有效决策 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    totals={}
    for a in ('A','B'):
        l=L[a];s=Counter(l['tasks']['A']);s.update(l['tasks']['C']);totals[a]=s
        t=l['end']['actual_wall']
        lines.append(f"| {a} | {t:.2f} | {l['end']['update']} | {s['valid']:,} | {l['tasks']['A']['n']:,} / {l['tasks']['C'].get('n',0):,} | {l['tasks']['A']['valid']/s['valid']:.2%} | {s['valid']/s['attempted']:.2%} | {s['outside']/t:.1f} | {l['tasks']['A']['real_normal']:,} |")
    lines+=['','| 臂 | 第一幕 Boss 决策/min | 第二幕 | 三幕首 Boss | 三幕次 Boss | 楼层 / S1 / S2 / S3 / S4 奖励总和 |','|---|---:|---:|---:|---:|---|']
    for a,s in totals.items():
        mins=L[a]['end']['actual_wall']/60
        lines.append('| '+a+' | '+' | '.join(f"{s[f'boss_steps{i}']/mins:.1f}" for i in range(1,5))+' | '+' / '.join(f"{s[f'reward{i}']:.2f}" for i in range(5))+' |')
    lines+=['','| 臂 | Value MSE | 熵 | 近似 KL | 裁剪前梯度范数 | 开发最佳 update |','|---|---:|---:|---:|---:|---:|']
    for a in ('A','B'):
        p=L[a]['avg_ppo']
        lines.append(f"| {a} | {p['value_mse']:.5f} | {p['entropy']:.4f} | {p['approx_kl']:.5f} | {p['grad_norm']:.4f} | {load(a+'/dev-final.json')['selected']['update']} |")
    lines+=['','上述诊断为逐次 PPO 更新均值。逐批值、停止状态和完整恢复文件 SHA-256 均已封存。[计算账本](../experiments/m1-core-fw5/ledger.json) · [逐次 PPO](../experiments/m1-core-fw5/ppo.csv) · [开发曲线数据](../experiments/m1-core-fw5/development.csv)',
            '','![同一开发面板按墙钟和新增有效决策绘制](../experiments/m1-core-fw5/development.svg)',
            '','## 相同自然构筑的战斗能力','','以独立真实 A10 新局中的合法动作前缀还原同一战斗，三个模型均用贪心动作从同一开场接手。每格依次为胜/根数、平均净战损 HP、平均主动饮用药水数；战后回血计入净战损。','',
            '| 战斗根 | 起点 | A | B |','|---|---:|---:|---:|']
    for k in C['results']['initial']:
        cells=[]
        for a in ('initial','A','B'):
            m=C['results'][a][k];cells.append(f"{m['wins']}/{m['n']}，{m['mean_net_loss']:.1f}，{m['mean_potions']:.2f}")
        lines.append('| '+k+' | '+' | '.join(cells)+' |')
    lines+=['',f"供体面板共 {C['donor_worlds']:,} 个新开局，含稀有 Boss 的分层结果按实际根数解读。[配对战斗明细](../experiments/m1-core-fw5/combat-pairs.gz) · [供体与动作前缀](../experiments/m1-core-fw5/root-panel.gz)",
        '','## 自然跑局的构筑与路线','','以下为独立贪心面板；逐动作复放验证了路线与篝火的额外统计。精英偏好统计同时提供已标记精英与非精英、且节点类型可明确识别的合法地图菜单；篝火按实际选项计数，含打开后取消的锻造。',
        '','| 模型 | 终局平均卡数 | 平均遗物数 | 平均剩余金币 | 有替代路线时选精英 | 每局战斗喝药 | 篝火菜单动作 |','|---|---:|---:|---:|---:|---:|---|']
    for a in ('initial','A','B'):
        m=R[a+'-greedy'];route=load('route.json')[a+'-greedy'];rest='、'.join(f'{k} {v}' for k,v in sorted(route['rest'].items()))
        lines.append(f"| {a} | {m['end_deck_mean']:.2f} | {m['end_relic_mean']:.2f} | {m['end_gold_mean']:.1f} | {ratio(route['elite_chosen'],route['mixed_offers'])} | {m['potions']/m['n']:.2f} | {rest} |")
    return '\n'.join(lines)+'\n'
if __name__=='__main__':print(make())
