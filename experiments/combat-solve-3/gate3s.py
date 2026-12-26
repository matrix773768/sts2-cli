from play3s import *
PILOT='17418 2425 4273 7418 9226 10641'.split()
BASIC={0,4,7,18,19,100,101,102,103,104}
def adapt(f,ir,extra=()):
    z,c,_=classify(f);z=set(z)
    if not z:return [],c,[]
    b=f['board'];k=Counter(t['kind']for t in f['deck']);r=set(dict(b['relics']))
    gen=set(k)&ir.keys()
    used=gen|set(extra)&k.keys()
    if not used:return sorted(z),c,[]
    for name in used:z.discard('joint.card.'+name)
    if 'Claw'in gen and 'Rampage'in k:z.add('growth-slot')
    if r&{'RazorTooth','GremlinHorn','Permafrost','MiniatureCannon'} or set(b['potions'])&{'SoldiersStew','Duplicator'}:z.add('watch')
    if set(k)&{'Havoc','OneTwoPunchCard','Armaments','Cascade'}:z.add('auto')
    i=math5.FOES.get(math5.ids(b))
    if 'Caltrops'in gen and i not in BASIC:z.add('return-hit')
    if any(ir[t]['family']=='random'for t in gen)and i not in BASIC|{106,112,124,125,126}:z.add('roll')
    if 'Stack'in gen and ('Dexterity'in dict(b['powers'])or set(b['potions'])&{'DexterityPotion','SpeedPotion'}):z.add('zero-block')
    for t in f['deck']:
        if t['kind']not in gen:continue
        v=ir[t['kind']]
        if t['level']not in (0,1)or (v['target'],v['type'],v['values'][t['level']])!=(t['target'],t['card_type'],[t['base_cost'],t['damage'],t['block']]):z.add('literal')
    if not z:assert c and used
    return sorted(z),c,sorted(used)
def root():
    baseline();rows=read(Zss/'map-ABC.gz');scan=read(Z3s/'scan.gz')['evidence']
    for r,e in zip(rows,scan,strict=True):
        assert r['rank']==e['rank']
        r['used']=e['used']
    return rows
def pilot():
    rows={r['rank']:r for r in root()}
    sub=[rows[t]for t in PILOT]
    assert len({r['donor']for r in sub})==len(sub)and all(not r['used']and r['part']=='build'for r in sub)
    put3s('pilot.json',sub)
    data=actual(sub);u=U3('dev');lab=Host()
    try:
        for r in sub:
            path=f"pilot/{r['rank']}.gz"
            if (Z3s/path).exists():continue
            x=data[r['entry']]
            z,ok,run=adapt(x['f'],u.ir)
            assert ok and not z,(z,r['rank'])
            rec=record(lab,u,r,x,1)
            show(rec);print(run,max(q['ns']for q in rec['quotes'])/1e6)
            put3s(path,rec)
    finally:u.close();lab.close()
if __name__=='__main__':pilot()
