from extend_ss import *
import re
def combo(r):return (r['enc'],tuple(r['cards']),tuple(r['rels']),tuple(r['pots']))
def unique(rows):
    assert len({r['donor']for r in rows})==len(set(combo(r)for r in rows))==len(rows)
def choose(stage):
    auth()
    allrows=read(Zss/f'map-{stage}.gz')
    index={r['rank']:r for r in allrows}
    out=[index[k]for k in PILOTSS] if stage=='A'else [index[r['rank']] for r in read(Zss/f'set-{stage[:-1]}.gz')]
    def take(label,pattern='',room=None,probe=False):
        pool=[r for r in allrows if not r['remaining']and ''.join(r['added'])==label and
            r['part']==('probe'if probe else'build') and (not room or r['room']==room) and
            r['donor']not in {y['donor']for y in out} and combo(r)not in {combo(y)for y in out}]
        def term(r):return ' '.join([*r['cards'],*r['pots'],*r['rels'],r['enc']])
        hits=[r for r in pool if all(re.search(k,term(r))for k in pattern.split('&'))]
        if not hits:print('sparse',label,room,pattern)
        sub=hits or pool
        v=min(sub,key=lambda r:(sum(q['enc']==r['enc']for q in out),sha(('s2/'+r['entry']).encode())))
        out.append(v)
    if stage=='A':
        for j,k in enumerate(['RageCard&NeowsFury','RageCard&ShrugItOff','Headbutt','Bloodletting','PommelStrike&ShrugItOff','TwinStrike','InfernoCard','Anger','Tremble','BattleTrance']):
            take('',k,'Normal'if j in (0,2,4,5,6,7)else'Weak')
        for j,k in enumerate(['TOADPOLES','SLIMES','CORPSE_SLUGS','Anger','BattleTrance','Stomp','Headbutt','Unrelenting']):
            take('A',k,'Normal'if j>=5 else'Weak')
    if stage=='AB':
        for j in range(8):take('B','WeakPotion'if j%2 else'VulnerablePotion','Normal'if j in (2,5,6)else'Weak')
    if stage=='ABC':
        for j,k in enumerate(['BagOfPreparation','RedMask','SmallCapsule','RedMask','SmallCapsule','BagOfPreparation','SmallCapsule','BagOfPreparation']):
            take('C',k,'Normal'if j in (2,4,5)else'Weak')
        for j,k in enumerate(['AB','AC','A','A','A','A','B','B','B','C','C','C','','','','']):
            take(k,'','Normal'if j in (2,3,12,13,14,15)else None,True)
    unique(out)
    putss(f'set-{stage}.gz',out)
    print('picked',stage,len(out),Counter((r['part'],r['room'],''.join(r['added']))for r in out))
    return out
def develop(stage):
    add_codes();rows=choose(stage)
    rows=rows[dict(A=6,AB=24,ABC=32)[stage]:40]
    data=actual(rows);lab=Host();tag='start'if stage=='A'else'b'
    try:
        for r in rows:
            path=f"try/{r['rank']}.gz"
            if (Zss/path).exists():continue
            u=Dual(tag)
            try:
                assert release(r,stage)
                z=record(lab,u,r,data[r['entry']],2,Extended)
                putss(path,z);show(z)
            finally:
                if u.p.poll()==None:u.close()
    finally:lab.close()
if __name__=='__main__':develop(sys.argv[1])
