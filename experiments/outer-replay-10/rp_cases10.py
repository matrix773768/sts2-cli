"""Deterministic human-readable casebook. No access to engine or labels outside the case file."""
from collections import Counter
from statistics import fmean
import json

def short(path):
    return ''.join(map(str,path))
def card(d):
    if d is None:return '跳过'
    ench=d['enchantments']
    marker='+'*d['level']
    text=d['kind']+marker
    if ench:text+=' '+json.dumps(ench,ensure_ascii=False,separators=(',',':'))
    return text.replace('|','／')
def describe(c):
    s=c['start']
    def name(i,j):return card(c['menus'][i]['options'][j]['stored'])
    def action(p):return ' → '.join(name(i,j) for i,j in enumerate(p))
    flags=[]
    if c['extreme_question']:flags.append('节省最多的题' if c['case']=='gain' else '多损最多的题')
    if c['extreme_world']:flags.append('节省最多的世界' if c['case']=='gain' else '多损最多的世界')
    yield f"## {c['seed']} · {c['enemy']} · {'，'.join(flags)}"
    yield ''
    yield f"第 {c['act']} 幕 {c['region']}。本题平均节省 **{c['mean']:+.3f} HP**。同世界逐敌平均 {c['world_delta']:+.3f} HP。"
    yield ''
    counts=Counter(map(card,s['deck']))
    yield f"- 起始 {len(s['deck'])} 张。"+'、'.join(k+(f' × {v}' if v>1 else '') for k,v in counts.items())+'。'
    yield "- 遗物及原生计数为 "+'、'.join(k+(f' ({v})' if v is not None else '') for k,v,_ in s['native_counters'])+"。"
    yield f"- 原始生命 {s['hp']}/{s['max']}，金币 {s['gold']}，原始药水 {s['potions']}。实测起始生命 {s['max']}，禁用主动药水。"
    yield f"- 原路径 {short(c['history'])}，即 {action(c['history'])}。"
    yield ''
    yield '| 楼层 | 0 | 1 | 2 | 3 |'
    yield '| ---: | --- | --- | --- | --- |'
    for m in c['menus']:
        def option(o):
            shown,got=map(card,(o['display'],o['stored']))
            return shown if shown==got else shown+' → '+got
        yield '| '+str(m['floor'])+' | '+' | '.join(option(o) for o in m['options'][:3])+' | 跳过 |'
    yield ''
    yield '| 训练种子 | 方法 | 路径 | 第一步分 | 第二步分 | 终点分 | A 损失 | A 死亡 | B 损失 | B 死亡 |'
    yield '| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |'
    ledgers={}
    for row in c['runs']:
        for v in row['methods']:
            p=short(v['path'])
            score=' | '.join(f'{x:.4f}' for x in v['prefixes'])
            res=' | '.join(f"{v[k]['hp']:.3f} | {v[k]['death']}/8" for k in ('A','B'))
            yield f"| {row['run']} | {v['method']} | {p} | {score} | {res} |"
            for k in ('A','B'):
                assert len(v[k]['net'])==8 and v[k]['hp']==fmean(v[k]['net'])
                assert v[k]['death']==v[k]['net'].count(s['max'])
            previous=ledgers.setdefault(p,v)
            assert all(previous[g]==v[g] for g in ('A','B'))
    yield ''
    for row in c['runs']:
        j=row['first_change']
        d=row['methods']
        if j:
            old,new=(name(j-1,x['path'][j-1]) for x in (d[0],d[-1]))
            why=f'第 {j} 步开始分歧，D1 选 {old}，D3 选 {new}'
        else:why='D1 与 D3 同路径'
        yield f"- {row['run']} 在 A 省 {row['A']:+.3f}，在 B 省 {row['B']:+.3f}，平均 {row['gain']:+.3f} HP。{why}。"
    yield ''
    yield '| 路径 | 实际入库或跳过 | A 逐键损失 | B 逐键损失 |'
    yield '| --- | --- | --- | --- |'
    for p,v in sorted(ledgers.items()):
        keydata=' | '.join(', '.join(map(str,v[k]['net'])) for k in ('A','B'))
        yield f"| {p} | {action(v['path'])} | {keydata} |"
    yield ''

def book(items):
    out=['# M999-N 三步与一步的极端案例','',
        '按两折、三训练种子的平均节省选取。另列极端世界中的所有题。编号遵照展示顺序，+ 表示升级。模型的前缀分与终点分用 H 尺度，数值越低越好。前缀分用于说明选中路径，D3 只优化终点。两折实测均为 N 净损失，同列按条件编号 0 至 7 排列。死亡损失等于起始上限。','',
        '这些题在揭晓战果后选取。这里描述整条路径的差异，无法把效果全部归因于第一处分歧。各次实际比较的候选数、同分数、冠军间隔和分数见 [完整记录](cases.json.gz)。','']
    for c in items:out.extend(describe(c))
    return '\n'.join(out).encode('utf8')

if __name__=='__main__':
    from domain10 import HERE,gate,read,sha
    dest=HERE/'results/cases.md'
    v=book(read(dest.with_name('cases.json.gz')))
    if dest.exists():assert v==dest.read_bytes()
    else:
        gate(50000000,False)
        tmp=dest.with_suffix('.stage')
        with tmp.open('xb') as f:f.write(v)
        tmp.rename(dest)
    print(len(v),sha(dest))
