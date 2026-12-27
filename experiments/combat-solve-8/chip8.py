from scope8 import *
def inspect8():
    preflight();bind8()
    ranks={v['rank']for v in read(Z/'census.gz')if not v['hold'] and 'GamblingChip'in dict(v['relics'])}
    rows=[]
    for r,f in frames():
        if r['rank']not in ranks:continue
        b=f['board']
        rows.append((r['rank'],b['phase'],b['energy'],b['max_energy'],b['choice']['kind']if b['choice']else None,b['powers'],r['rels']))
    print(len(rows));print(Counter(t[1:5]for t in rows))
    print([r[-1]for r in rows[:9]])
    save('chip8.gz',rows)
if __name__=='__main__':inspect8()
