"""Export only recorded H2 development experience, without invoking a simulator."""
import gzip
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'experiments/m1-rep-12h-night'
ASSETS = REPO.parent / 'sts2-assets'
RAW = ASSETS / 'experiment-logs/rep12h-night-v1'


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def inline(data):
    return '`' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '`'


def index(arm):
    records = {}
    for path in sorted((RAW / 'battles/h2' / arm).glob('*.gz')):
        block = read(path)
        assert block['verified'] and block['arm'] == arm
        for i, row in enumerate(block['rows']):
            key = row['world'], row['offset']
            assert key not in records
            records[key] = row, f'{path.relative_to(RAW).as_posix()}#/rows/{i}'
    return records


def export():
    pin = json.loads((OUT / 'diagnosis-h2.json').read_bytes())['raw']
    path = ASSETS / pin['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin['sha256']
    diagnosis = read(path)
    arms = {arm: index(arm) for arm in ('A', 'R4096', 'V65536')}
    cases = []
    for arm, group, n in [('R4096', 'first_reveal/card/unknown_draw', 2),
                          ('R4096', 'first_reveal/card/unknown_rng', 2),
                          ('R4096', 'first_reveal/end_turn/unknown_rng', 1),
                          ('V65536', 'Boss', 3)]:
        for i, row in enumerate(diagnosis[arm][group][:n]):
            assert row['gain'] < 0
            cases.append((arm, (row['world'], row['offset']), group, f'diagnosis-h2.json.gz → {arm} → {group}[{i}]'))
    controls = sorted((a['hp'] - arms['A'][key][0]['hp'], key)
                      for key, (a, _) in arms['V65536'].items() if a['room'] == 'Boss')
    for gain, key in controls[-2:][::-1]:
        assert gain > 0
        cases.append(('V65536', key, 'Boss 改善对照', 'H2 逐场原始账本'))
    assert len({(a, k) for a, k, _, _ in cases}) == 10
    lines = ['# 12H 开发集首次实际动作分歧复盘', '',
             '指定七个现场的完整手牌、菜单、双路线及补充复现实验见[原生决策战斗记录](physical-decision-review.md)。','',
             '两臂均从同一入口和物理前缀开始。动作带中的数值是当步合法菜单索引，步号从 0 开始。'
             'R 按首次实际揭晓类别选例，V 的改善对照取同一开发集 Boss 结算 HP 增幅最大的两场。'
             '入口卡组保留顺序和重复实例。索引相对外置 experiment-logs/rep12h-night-v1。', '']
    lines += [f"[12H 诊断索引](diagnosis-h2.json) · [原始诊断分组](../../../sts2-assets/{pin['path']})",'']
    groups = {'first_reveal/card/unknown_draw':'随机抽牌损失',
              'first_reveal/card/unknown_rng':'其他随机效果损失',
              'first_reveal/end_turn/unknown_rng':'EndTurn 损失','Boss':'Boss 退化'}
    lines += ['| 模块 | 病例 | 世界 / 楼层 | 遭遇 | A32 → 模块结算 HP |',
              '| --- | --- | --- | --- | ---: |']
    for arm,key,group,_ in cases:
        base,other = arms['A'][key][0],arms[arm][key][0]
        lines.append(f"| {arm} | {groups.get(group,group)} | {key[0]} / {base['floor']} | "
                     f"{base['enc']} | {base['hp']} → {other['hp']} |")
    lines.append('')
    for arm, key, group, anchor in cases:
        a, ap = arms['A'][key]
        b, bp = arms[arm][key]
        world, offset = key
        assert a['prefix'] == b['prefix']
        i = next(i for i, (x, y) in enumerate(zip(a['actions'], b['actions'])) if x != y)
        origin = RAW / f'entry-sources/greedy/battle_dev/{world-world%8}.json.gz'
        ws = read(origin)
        wi, w = next((j, w) for j, w in enumerate(ws) if w['world'] == world)
        fi, f = next((j, f) for j, f in enumerate(w['settled']) if f['entry_step'] == offset)
        assert w['tape'][:offset] == a['prefix'] and f['entry'] == a['entry'] == b['entry']
        cards = w['cards']
        deck = [cards[c]['kind'] + ('+' + str(cards[c]['level']) if cards[c]['level'] else '') for c in f['deck']]
        lines += [f"## {arm} · {groups.get(group,group)} · {world} / {f['floor']} 层", '',
                  f"遭遇 {f['enc']}（{f['room']}），入口 HP {f['entry']}。入口卡组 {inline(deck)}。"
                  f"入口最大 HP、金币、遗物与药水 {inline(f['before'])}。"
                  f"卡牌字典索引 {inline(f['deck'])}。", '',
                  f"两臂在第 {i} 步首次分歧。A32 选 {a['actions'][i]}，{arm} 选 {b['actions'][i]}。"
                  f"共同战斗前缀 {inline(a['actions'][:i])}。", '']
        before = next((v for step, v in f['cs'] if step == offset+i-1), None)
        if before is not None and w['tape'][offset:offset+i] == a['actions'][:i]:
            lines += ['分歧前已归档的公开 C 投影（卡牌编号按入口来源文件的 cards 表解码） ' + inline(before) + '。完整原生公开帧缺失。', '']
        else:
            lines += ['分歧前完整公开状态缺失。该步没有与共同物理前缀匹配的已存公开 C 投影。', '']
        for witness in b['reveal_witnesses']:
            step = witness['step']
            plan = witness['deterministic']['actions']
            label = '该步确定性备选动作序列'
            if step==i and plan==a['actions'][i:i+len(plan)]:
                label = '同根确定性参考方案（已与 A32 实行动作逐步对齐）'
            lines += [f"第 {step} 步的原生揭晓 {inline(witness['action'])}。{label} "
                      f"{inline(plan)}，R 预测相对价值差 "
                      f"{witness['estimated_hp_gap']:+.6f} HP。", '']
        lines += ['两臂完整候选分数与平局表缺失。'
                  + ('A32 与 V 的分段方案边界及 V 预测差缺失。' if arm == 'V65536' else '')
                  + '原始账本没有逐步列出所有揭晓结果。', '']
        for name, row in [('A32', a), (arm, b)]:
            lines += [f"- {name} 从分歧步起的实行动作 {inline(row['actions'][i:])}，"
                      f"结算 HP {row['hp']}，{'胜' if row['win'] else '败'}，耗药 {row['potions']}。"]
        lines += ['', f"结算差 {b['hp']-a['hp']:+d} HP。原始索引 {inline(anchor)}，{inline(ap)}，{inline(bp)}，"
                  f"{inline(origin.relative_to(RAW).as_posix() + f'#/{wi}/settled/{fi}')}。", '']
        link='../../../sts2-assets/'+RAW.relative_to(ASSETS).as_posix()+'/'
        lines += [f"[A32 原始轨迹]({link}{ap.split('#')[0]}) · [模块原始轨迹]({link}{bp.split('#')[0]})"
                  f" · [入口物理带]({link}{origin.relative_to(RAW).as_posix()})",'']
    (OUT / 'failure-review.md').write_text('\n'.join(lines), encoding='utf8')


if __name__ == '__main__':
    export()
