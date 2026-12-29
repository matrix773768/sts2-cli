"""Read the first point of disagreement again on every T/P survival reversal."""
from collections import Counter
from itertools import takewhile
import gzip
import orjson
from night8 import DOC, OUT, get, sha, table, info
from post8 import check_light, report


def record(side, item, totals):
    raw = (OUT/f"fixed/{side}/{item['id']}.gz").read_bytes()
    assert totals[item['slot']][side] == ['FULL', sha(raw)]
    v = orjson.loads(gzip.decompress(raw))
    assert v['donor'] == item['donor'] and v['arm'] == side
    return v['result']


def inspect(x,y):
    s = x['tape']
    t = y['tape']
    i = sum(1 for _ in takewhile(lambda p: p[0] == p[1], zip(s,t)))
    assert i < min(len(s),len(t)) and s[i] != t[i]
    assert x['projection'][:i+1] == y['projection'][:i+1] and x['fees'][:i] == y['fees'][:i]
    assert 'math' not in x
    start = max(j for j in range(i+1) if 'winner' in x['rows'][j]['s'])
    root = x['rows'][start]
    q = root['s']
    seg = q['menus'][q['winner']]
    assert seg == s[start:start+len(seg)] and start+len(seg) > i
    assert all(r['s'].get('committed') for r in x['rows'][start+1:i+1])
    prefix = t[start:i+1]
    matches = [j for j,route in enumerate(q['menus']) if route[:len(prefix)] == prefix]
    same = [j for j in matches if q['menus'][j] == t[start:start+len(q['menus'][j])]]
    if same:
        label = 'offered_segment'
    elif matches:
        label = 'offered_move'
    elif start < i:
        label = 'inside_commit'
    else:
        label = 'missing_index'
    quoted = [row[3] for row in q['q']]
    price = quoted[q['winner']]
    assert price == min(quoted)
    other = min((quoted[j] for j in same), default=None)
    primary = x['proof']['binding']['actions'][i]
    reference = y['proof']['settlement']['actions'][i]
    after = next(((step,op) for step,op in enumerate(x['proof']['binding']['actions']) if step>i and op == reference), None)
    potion = reference.startswith('DrinkPotion')
    firsts = x['entry']['first']['board']['potions']
    kind = ''
    if i == 0 and potion:
        slot = int(reference.split('potion_slot: ')[1].split(',')[0])
        kind = firsts[slot]
    return dict(step=i,decision=start,turn=root['t'],hp_before=root['hp'],category=label,
        actual=primary,control=reference,opening_potion=kind,same_drink_op_later=int(after is not None) if potion else '',
        root_trials=q['count'][0],at_cap=int(q['count'][0]>=160),shortlisted_from=q['shortlist'][0],
        menu=len(q['menus']),prefixes=len(matches),segments=len(same),price=round(price,6),
        gap=round(other-price,6) if other is not None else '')


def main():
    audit=get('review/disk.gz')['rows']
    controls={r['slot']:r for r in get('work/paths2.gz')['diff'] if r['test']=='T' and r['baseline']=='P'}
    out=[]
    for item,row in zip(get('allocation.json')['items'],table(DOC/'FIXED.csv'),strict=True):
        if row['T_won']==row['P_won']:
            continue
        check_light()
        assert row['slot']==item['id']
        x=record('T',item,audit)
        y=record('P',item,audit)
        assert x['won'] != y['won']
        v=inspect(x,y)
        z=controls[row['slot']]
        assert v['step']==z['step'] and v['category']==z['difference'] and v['control']==z['y'] and v['actual']==z['x']
        assert v['decision']==z['decision'] and v['hp_before']==z['before']
        out.append(dict(slot=row['slot'],cell=row['cell'],enc=row['enc'],donor=row['donor'],
            result='rescue' if x['won'] else 'loss',hp_T=x['settled'],hp_P=y['settled'],drink_T=x['drink'],drink_P=y['drink'],**v))
    assert Counter(r['result'] for r in out)=={'loss':77,'rescue':47}
    for key in ('rescue','loss'):
        a=[r for r in out if r['result']==key]
        info(key,len(a),Counter(x['category'] for x in a),sum(x['at_cap']for x in a),
             sum(x['menu']==12 for x in a),sum(x['shortlisted_from']>x['menu']for x in a))
    report('REVERSALS.csv',out)


if __name__=='__main__':
    main()
