"""Structural tests using the real 1,024-row metadata and fictitious local bindings."""
from expand_panel import *
from tempfile import TemporaryDirectory

def fixtures():
    rows=[['deep1','d'+b['ancestor'],b['j'],b['act'],b['room'],b['enc'],'old'+b['i'],'dep',b['i']] for b in read(BASE)]
    for i in range(4100):
        for j,(a,r) in enumerate(CELLS+[CELLS[0]]):
            rows.append(['od1-fresh',f'w{i}',str(j),a,r,'toy',f'e{i}-{j}','local',''])
    return rows

def put(rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)
    return plan(path)

def reject(rows,reason):
    try:
        put(rows)
    except ValueError as e:
        assert reason in str(e),str(e)
    else:
        raise AssertionError(reason)

with TemporaryDirectory() as d:
    path=Path(d)/'in.csv'
    rows=fixtures()
    a=put(rows)
    assert a==put(reversed(rows)) and len(a)==32768
    assert a[:4096]==plan(path,4096)
    out=Path(d)/'out'
    write(out,a)
    full=list(read(out/'bound-32768.csv'))
    for n in TIERS:
        assert list(read(out/f'bound-{n}.csv'))==full[:n]
    assert [r['deep_i'] for r in full[:1024]]==[r['i'] for r in read(BASE)]
    replay=list(read(out/'replay-order.csv'))
    assert replay==sorted(full,key=lambda r:(r['world_key'],int(r['j'])))
    assert max(Counter(r['world_key'] for r in replay if r['origin']=='od1-fresh').values())==9
    reject(rows+[rows[-1]],'duplicate fight')
    reject(rows[:1500],'shortfall')
    reject(rows[1:],'map every')
    reject(rows+[['od1-fresh',rows[0][1],'900','1','Weak','test','bad','local','']],'world overlap')
    print('PASS - synthetic expansion only')
